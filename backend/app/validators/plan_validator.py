from app.domain.budget import compute_budget_summary
from app.domain.checklist import build_checklist_items, validate_checklist
from app.domain.schedule import build_schedule_items, validate_schedule
from app.schemas.planning import (
    BudgetSummary,
    ChecklistItem,
    EventBriefRequest,
    ScheduleItem,
    ValidationIssue,
    ValidationReport,
    WorkhorseDraft,
)


def validate_budget_summary(summary: BudgetSummary) -> list[ValidationIssue]:
    """Verify mathematical invariants on deterministic budget allocation."""
    issues: list[ValidationIssue] = []

    if summary.total_allocated_paise != summary.total_budget_paise:
        issues.append(
            ValidationIssue(
                code="BUDGET_SUM_MISMATCH",
                severity="critical",
                area="budget",
                affected_item="Total budget",
                message=(
                    f"Allocated {summary.total_allocated_paise} paise differs from "
                    f"total budget {summary.total_budget_paise} paise."
                ),
            )
        )

    if summary.contingency_paise <= 0:
        issues.append(
            ValidationIssue(
                code="MISSING_CONTINGENCY_RESERVE",
                severity="warning",
                area="budget",
                affected_item="Contingency reserve",
                message="Budget does not include a contingency reserve category.",
            )
        )

    return issues


def enrich_and_validate_draft(
    brief: EventBriefRequest,
    draft: WorkhorseDraft,
) -> tuple[list[ScheduleItem], BudgetSummary, list[ChecklistItem], ValidationReport]:
    """Compute exact deterministic artifacts from Workhorse draft and return validation report."""
    schedule = build_schedule_items(brief.event_date, brief.timezone, draft.schedule)
    budget = compute_budget_summary(
        brief.total_budget_inr,
        brief.guest_count,
        draft.budget_categories,
    )
    checklist = build_checklist_items(draft.checklist)

    issues: list[ValidationIssue] = [
        *validate_schedule(schedule),
        *validate_budget_summary(budget),
        *validate_checklist(checklist, brief.event_date),
    ]
    critical_count = sum(1 for issue in issues if issue.severity == "critical")
    warning_count = sum(1 for issue in issues if issue.severity == "warning")

    report = ValidationReport(
        passed=(critical_count == 0),
        critical_count=critical_count,
        warning_count=warning_count,
        issues=issues,
    )
    return schedule, budget, checklist, report
