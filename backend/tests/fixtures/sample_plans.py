from datetime import date, timedelta

from app.schemas.planning import (
    DevilsAdvocateReview,
    EventBriefRequest,
    MastermindPlan,
    MastermindTask,
    ResponsibilityAssignment,
    ReviewIssue,
    WorkhorseBudgetCategory,
    WorkhorseChecklistItem,
    WorkhorseDraft,
    WorkhorseScheduleItem,
)


def default_future_event_date() -> date:
    return date.today() + timedelta(days=21)


def make_sample_brief(**overrides: object) -> EventBriefRequest:
    base: dict[str, object] = {
        "event_type": "Annual Product Summit",
        "event_date": default_future_event_date(),
        "total_budget_inr": 500000.0,
        "guest_count": 150,
        "duration_hours": 6.0,
        "start_time": "09:00",
        "timezone": "Asia/Kolkata",
        "venue_context": "Indoor auditorium in Bengaluru",
    }
    base.update(overrides)
    return EventBriefRequest.model_validate(base)


def make_mastermind_plan() -> MastermindPlan:
    return MastermindPlan(
        planning_objectives=[
            "Deliver a seamless 6-hour product summit for 150 attendees.",
            "Stay strictly within INR 5,00,000 including a contingency buffer.",
        ],
        task_breakdown=[
            MastermindTask(
                task_id="T1",
                title="Confirm auditorium & AV vendor",
                owner_role="Venue Lead",
                depends_on=[],
                resources=["Main hall", "PA system", "Projector"],
                stage="before_event",
            ),
            MastermindTask(
                task_id="T2",
                title="Finalize catering menu & dietary counts",
                owner_role="Hospitality Lead",
                depends_on=["T1"],
                resources=["Buffet counter", "Beverage station"],
                stage="before_event",
            ),
            MastermindTask(
                task_id="T3",
                title="Execute stage setup and registration",
                owner_role="Operations Lead",
                depends_on=["T1"],
                resources=["Badges", "Check-in desks"],
                stage="event_day",
            ),
        ],
        responsibility_assignments=[
            ResponsibilityAssignment(
                role="Operations Lead",
                responsibilities=["Schedule pacing", "Registration flow", "Teardown"],
            ),
            ResponsibilityAssignment(
                role="Venue Lead",
                responsibilities=["Auditorium readiness", "AV mic check", "Power backup"],
            ),
            ResponsibilityAssignment(
                role="Hospitality Lead",
                responsibilities=["Lunch service", "Coffee breaks"],
            ),
        ],
        dependencies=["AV check completes before guest registration opens."],
        required_resources=["Auditorium", "2 wireless mics", "Check-in tablets", "Catering team"],
        constraints=["Hard venue exit by 17:00 IST", "Total spend capped at INR 5,00,000"],
        initial_risk_considerations=[
            "Badge queue congestion between 09:30 and 10:00",
            "AV HDMI adapter mismatch during keynote",
        ],
    )


def make_valid_workhorse_draft(event_date: date | None = None) -> WorkhorseDraft:
    target_date = event_date or default_future_event_date()
    return WorkhorseDraft(
        schedule=[
            WorkhorseScheduleItem(
                item_id="SCH-1",
                activity="Venue & AV Rigging Setup",
                start_time="08:00",
                end_time="09:00",
                assigned_role="Venue Lead",
                dependencies=[],
                resources=["Stage mics", "LED wall"],
                kind="setup",
            ),
            WorkhorseScheduleItem(
                item_id="SCH-2",
                activity="Guest Check-in & Morning Tea",
                start_time="09:00",
                end_time="09:45",
                assigned_role="Operations Lead",
                dependencies=["SCH-1"],
                resources=["Badges", "Tea counter"],
                kind="core",
            ),
            WorkhorseScheduleItem(
                item_id="SCH-3",
                activity="Transition Buffer & Speaker Soundcheck",
                start_time="09:45",
                end_time="10:00",
                assigned_role="Venue Lead",
                dependencies=["SCH-2"],
                resources=["Clickers"],
                kind="buffer",
            ),
            WorkhorseScheduleItem(
                item_id="SCH-4",
                activity="Keynote & Product Roadmap",
                start_time="10:00",
                end_time="12:00",
                assigned_role="Operations Lead",
                dependencies=["SCH-3"],
                resources=["Auditorium"],
                kind="core",
            ),
            WorkhorseScheduleItem(
                item_id="SCH-5",
                activity="Networking Lunch",
                start_time="12:00",
                end_time="13:00",
                assigned_role="Hospitality Lead",
                dependencies=["SCH-4"],
                resources=["Buffet"],
                kind="core",
            ),
            WorkhorseScheduleItem(
                item_id="SCH-6",
                activity="Equipment Strike & Venue Handover",
                start_time="13:00",
                end_time="13:45",
                assigned_role="Venue Lead",
                dependencies=["SCH-5"],
                resources=["Loading bay"],
                kind="cleanup",
            ),
        ],
        budget_categories=[
            WorkhorseBudgetCategory(
                category="Venue & AV Production",
                allocation_weight=40,
                reason="Auditorium rental, stage lighting, and dual wireless sound system.",
                essential=True,
                is_contingency=False,
            ),
            WorkhorseBudgetCategory(
                category="Catering & Refreshments",
                allocation_weight=35,
                reason="Welcome tea and seated buffet lunch for 150 attendees.",
                essential=True,
                is_contingency=False,
            ),
            WorkhorseBudgetCategory(
                category="Badges, Signage & Print",
                allocation_weight=10,
                reason="Event wayfinding signage and recycled lanyards.",
                essential=False,
                is_contingency=False,
            ),
            WorkhorseBudgetCategory(
                category="Contingency Reserve",
                allocation_weight=15,
                reason="Buffer for last-minute AV spares or extra headcount.",
                essential=True,
                is_contingency=True,
            ),
        ],
        checklist=[
            WorkhorseChecklistItem(
                task_id="CHK-1",
                task="Sign auditorium and AV contract",
                description="Lock hall access from 07:30 to 14:30 IST with deposit receipt.",
                priority="high",
                assigned_role="Venue Lead",
                due_date=target_date - timedelta(days=14),
                stage="before_event",
                dependencies=[],
            ),
            WorkhorseChecklistItem(
                task_id="CHK-2",
                task="Confirm final catering count",
                description="Send confirmed vegetarian/vegan meal split for 150 guests.",
                priority="high",
                assigned_role="Hospitality Lead",
                due_date=target_date - timedelta(days=5),
                stage="before_event",
                dependencies=["CHK-1"],
            ),
            WorkhorseChecklistItem(
                task_id="CHK-3",
                task="Verify registration tablet Wi-Fi",
                description="Test offline check-in fallback before doors open at 09:00.",
                priority="high",
                assigned_role="Operations Lead",
                due_date=target_date,
                stage="event_day",
                dependencies=["CHK-1"],
            ),
            WorkhorseChecklistItem(
                task_id="CHK-4",
                task="Reconcile vendor invoices & collect feedback",
                description="Match final receipts against budget ledger and export wrap-up notes.",
                priority="medium",
                assigned_role="Operations Lead",
                due_date=target_date + timedelta(days=2),
                stage="after_event",
                dependencies=["CHK-3"],
            ),
        ],
    )


def make_flawed_workhorse_draft(event_date: date | None = None) -> WorkhorseDraft:
    """Draft with an intentional overlap so deterministic validator + Devil's Advocate reject it."""
    valid = make_valid_workhorse_draft(event_date)
    flawed_schedule = list(valid.schedule)
    flawed_schedule[1] = WorkhorseScheduleItem(
        item_id="SCH-2",
        activity="Guest Check-in & Morning Tea",
        start_time="08:30",
        end_time="09:45",
        assigned_role="Operations Lead",
        dependencies=["SCH-1"],
        resources=["Badges"],
        kind="core",
    )
    return WorkhorseDraft(
        schedule=flawed_schedule,
        budget_categories=valid.budget_categories,
        checklist=valid.checklist,
    )


def make_approved_review() -> DevilsAdvocateReview:
    return DevilsAdvocateReview(
        review_status="approved",
        issues=[],
        correction_instructions=[],
        final_recommendation=(
            "Schedule has clean setup/buffer/cleanup windows, budget reserves "
            "15% contingency, and checklist covers all stages."
        ),
    )


def make_rejection_review() -> DevilsAdvocateReview:
    return DevilsAdvocateReview(
        review_status="revision_required",
        issues=[
            ReviewIssue(
                issue_id="REV-1",
                area="schedule",
                severity="critical",
                affected_item="SCH-2 (Guest Check-in & Morning Tea)",
                evidence=(
                    "Check-in starts at 08:30 while setup runs 08:00-09:00, "
                    "creating a 30-minute overlap."
                ),
                recommended_correction="Move SCH-2 start_time to 09:00 after SCH-1 completes.",
            )
        ],
        correction_instructions=[
            "Shift SCH-2 start_time from 08:30 to 09:00 so it follows SCH-1 without overlap."
        ],
        final_recommendation="Revision required before approval due to setup/check-in overlap.",
    )
