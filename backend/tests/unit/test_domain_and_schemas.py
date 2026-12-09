from datetime import date

import pytest
from app.domain.budget import allocate_largest_remainder, compute_budget_summary, inr_to_paise
from app.domain.checklist import build_checklist_items, validate_checklist
from app.domain.schedule import build_schedule_items, validate_schedule
from app.domain.state_machine import InvalidStateTransitionError, OrchestrationStateMachine
from app.schemas.planning import (
    EventBriefRequest,
    ExecutionState,
    WorkhorseBudgetCategory,
    WorkhorseChecklistItem,
    WorkhorseScheduleItem,
)
from pydantic import ValidationError

from tests.fixtures.sample_plans import make_sample_brief


def test_brief_validation_and_injection_sanitization() -> None:
    brief = make_sample_brief(
        event_type="  Tech   Conference \x00  ",
        venue_context="Main Hall",
    )
    assert brief.event_type == "Tech Conference"
    assert brief.timezone == "Asia/Kolkata"

    with pytest.raises(ValidationError):
        make_sample_brief(total_budget_inr=100.0)

    with pytest.raises(ValidationError):
        make_sample_brief(guest_count=0)

    with pytest.raises(ValidationError):
        make_sample_brief(timezone="Mars/Olympus")

    with pytest.raises(ValidationError):
        make_sample_brief(event_date=date(2020, 1, 1))

    with pytest.raises(ValidationError):
        EventBriefRequest.model_validate(
            {
                "event_type": "Summit",
                "event_date": make_sample_brief().event_date.isoformat(),
                "total_budget_inr": 50000,
                "guest_count": 20,
                "unexpected_extra": "blocked",
            }
        )


def test_budget_largest_remainder_exact_paise_invariant() -> None:
    with pytest.raises(ValueError):
        allocate_largest_remainder(-1, [1.0])
    with pytest.raises(ValueError):
        allocate_largest_remainder(100, [])
    with pytest.raises(ValueError):
        allocate_largest_remainder(100, [0.0])

    # 1000.01 INR = 100001 paise split equally 3 ways -> 33334 + 33334 + 33333 = 100001
    paise = inr_to_paise(1000.01)
    assert paise == 100001
    allocs = allocate_largest_remainder(paise, [1.0, 1.0, 1.0])
    assert allocs == [33334, 33334, 33333]
    assert sum(allocs) == paise

    summary = compute_budget_summary(
        1000.01,
        7,
        [
            WorkhorseBudgetCategory(category="Venue", allocation_weight=1, reason="Space rental"),
            WorkhorseBudgetCategory(
                category="Food", allocation_weight=1, reason="Meals for guests"
            ),
            WorkhorseBudgetCategory(
                category="Contingency",
                allocation_weight=1,
                reason="Reserve buffer",
                is_contingency=True,
            ),
        ],
    )
    assert summary.total_allocated_paise == summary.total_budget_paise == 100001
    assert summary.remaining_paise == 0
    assert summary.contingency_paise == 33333
    assert summary.cost_per_guest_paise == 100001 // 7


def test_schedule_validation_catches_overlap_bad_duration_and_dependency_order() -> None:
    items = build_schedule_items(
        date(2026, 11, 20),
        "Asia/Kolkata",
        [
            WorkhorseScheduleItem(
                item_id="S1",
                activity="Setup",
                start_time="09:00",
                end_time="10:00",
                assigned_role="Crew",
                kind="setup",
            ),
            WorkhorseScheduleItem(
                item_id="S2",
                activity="Keynote",
                start_time="09:30",
                end_time="10:30",
                assigned_role="Host",
                dependencies=["S1"],
                kind="core",
            ),
            WorkhorseScheduleItem(
                item_id="S3",
                activity="Broken Duration",
                start_time="11:00",
                end_time="10:45",
                assigned_role="Host",
                dependencies=["S_MISSING"],
                kind="core",
            ),
        ],
    )
    assert items[0].start_iso.endswith("+05:30")
    issues = validate_schedule(items)
    codes = {i.code for i in issues}
    assert "SCHEDULE_OVERLAP" in codes
    assert "SCHEDULE_DEPENDENCY_ORDER" in codes
    assert "INVALID_SCHEDULE_DURATION" in codes
    assert "MISSING_SCHEDULE_DEPENDENCY" in codes
    assert "MISSING_CLEANUP_BLOCK" in codes


def test_checklist_validation_catches_date_stage_and_cycle_errors() -> None:
    event_day = date(2026, 11, 20)
    items = build_checklist_items(
        [
            WorkhorseChecklistItem(
                task_id="C1",
                task="Pre-event signoff",
                description="Sign contract",
                priority="high",
                assigned_role="Lead",
                due_date=date(2026, 11, 22),
                stage="before_event",
                dependencies=["C2"],
            ),
            WorkhorseChecklistItem(
                task_id="C2",
                task="Day check",
                description="Check stage",
                priority="high",
                assigned_role="Lead",
                due_date=date(2026, 11, 19),
                stage="event_day",
                dependencies=["C1"],
            ),
        ]
    )
    issues = validate_checklist(items, event_day)
    codes = {i.code for i in issues}
    assert "CHECKLIST_DUE_AFTER_EVENT" in codes
    assert "CHECKLIST_EVENT_DAY_DATE_MISMATCH" in codes
    assert "CIRCULAR_CHECKLIST_DEPENDENCY" in codes
    assert "MISSING_STAGE_AFTER_EVENT" in codes


def test_state_machine_enforces_permitted_transitions() -> None:
    sm = OrchestrationStateMachine()
    assert sm.state == ExecutionState.IDLE
    sm.transition(ExecutionState.VALIDATING_INPUT)
    sm.transition(ExecutionState.PLANNING)
    with pytest.raises(InvalidStateTransitionError):
        sm.transition(ExecutionState.APPROVED)
