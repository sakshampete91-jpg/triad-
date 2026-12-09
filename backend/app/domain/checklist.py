from datetime import date

from app.schemas.planning import (
    ChecklistItem,
    ValidationIssue,
    WorkhorseChecklistItem,
)


def build_checklist_items(draft_items: list[WorkhorseChecklistItem]) -> list[ChecklistItem]:
    """Convert Workhorse checklist items into deterministic domain items."""
    stage_order = {"before_event": 0, "event_day": 1, "after_event": 2}
    items = [
        ChecklistItem(
            task_id=item.task_id,
            task=item.task,
            description=item.description,
            priority=item.priority,
            assigned_role=item.assigned_role,
            due_date=item.due_date,
            stage=item.stage,
            dependencies=item.dependencies,
            completed=False,
        )
        for item in draft_items
    ]
    return sorted(items, key=lambda c: (stage_order[c.stage], c.due_date, c.task_id))


def _has_checklist_cycle(items: list[ChecklistItem]) -> bool:
    adj = {item.task_id: item.dependencies for item in items}
    visiting: set[str] = set()
    visited: set[str] = set()

    def dfs(node: str) -> bool:
        if node in visiting:
            return True
        if node in visited:
            return False
        visiting.add(node)
        for dep in adj.get(node, []):
            if dep in adj and dfs(dep):
                return True
        visiting.remove(node)
        visited.add(node)
        return False

    return any(dfs(item.task_id) for item in items)


def validate_checklist(items: list[ChecklistItem], event_date: date) -> list[ValidationIssue]:
    """Validate checklist stages, due dates, responsibilities, and dependencies."""
    issues: list[ValidationIssue] = []
    by_id = {item.task_id: item for item in items}

    if len(by_id) != len(items):
        issues.append(
            ValidationIssue(
                code="DUPLICATE_CHECKLIST_ID",
                severity="critical",
                area="checklist",
                affected_item="Checklist",
                message="Duplicate checklist task identifiers detected.",
            )
        )

    for item in items:
        if item.stage == "before_event" and item.due_date > event_date:
            issues.append(
                ValidationIssue(
                    code="CHECKLIST_DUE_AFTER_EVENT",
                    severity="critical",
                    area="checklist",
                    affected_item=f"{item.task_id} ({item.task})",
                    message=(
                        f"'before_event' task due date {item.due_date} is after {event_date}."
                    ),
                )
            )
        elif item.stage == "event_day" and item.due_date != event_date:
            issues.append(
                ValidationIssue(
                    code="CHECKLIST_EVENT_DAY_DATE_MISMATCH",
                    severity="critical",
                    area="checklist",
                    affected_item=f"{item.task_id} ({item.task})",
                    message=(f"'event_day' task due date {item.due_date} must equal {event_date}."),
                )
            )
        elif item.stage == "after_event" and item.due_date < event_date:
            issues.append(
                ValidationIssue(
                    code="CHECKLIST_AFTER_EVENT_DATE_MISMATCH",
                    severity="critical",
                    area="checklist",
                    affected_item=f"{item.task_id} ({item.task})",
                    message=(
                        f"'after_event' due date {item.due_date} cannot precede {event_date}."
                    ),
                )
            )

        for dep_id in item.dependencies:
            dep = by_id.get(dep_id)
            if dep is None:
                issues.append(
                    ValidationIssue(
                        code="MISSING_CHECKLIST_DEPENDENCY",
                        severity="critical",
                        area="checklist",
                        affected_item=f"{item.task_id} ({item.task})",
                        message=f"Depends on missing checklist task '{dep_id}'.",
                    )
                )
            elif dep.due_date > item.due_date:
                issues.append(
                    ValidationIssue(
                        code="CHECKLIST_DEPENDENCY_DUE_ORDER",
                        severity="critical",
                        area="checklist",
                        affected_item=f"{item.task_id} ({item.task})",
                        message=(
                            f"Due date {item.due_date} precedes dependency "
                            f"'{dep_id}' due date {dep.due_date}."
                        ),
                    )
                )

    if _has_checklist_cycle(items):
        issues.append(
            ValidationIssue(
                code="CIRCULAR_CHECKLIST_DEPENDENCY",
                severity="critical",
                area="checklist",
                affected_item="Checklist dependencies",
                message="Circular dependency detected in checklist tasks.",
            )
        )

    stages = {item.stage for item in items}
    for required_stage in ("before_event", "event_day", "after_event"):
        if required_stage not in stages:
            issues.append(
                ValidationIssue(
                    code=f"MISSING_STAGE_{required_stage.upper()}",
                    severity="warning",
                    area="checklist",
                    affected_item=f"Stage: {required_stage}",
                    message=f"Checklist should include at least one '{required_stage}' task.",
                )
            )

    return issues
