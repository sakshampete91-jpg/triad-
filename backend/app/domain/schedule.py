from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from app.schemas.planning import (
    ScheduleItem,
    ValidationIssue,
    WorkhorseScheduleItem,
)


def _parse_hhmm(value: str) -> time:
    hour_str, minute_str = value.split(":", maxsplit=1)
    return time(hour=int(hour_str), minute=int(minute_str))


def build_schedule_items(
    event_date: date,
    timezone_name: str,
    draft_items: list[WorkhorseScheduleItem],
) -> list[ScheduleItem]:
    """Enrich Workhorse schedule entries with deterministic timezone timestamps and durations."""
    tz = ZoneInfo(timezone_name)
    enriched: list[ScheduleItem] = []

    for item in draft_items:
        start_dt = datetime.combine(event_date, _parse_hhmm(item.start_time), tzinfo=tz)
        end_dt = datetime.combine(event_date, _parse_hhmm(item.end_time), tzinfo=tz)
        duration_minutes = int((end_dt - start_dt).total_seconds() // 60)

        enriched.append(
            ScheduleItem(
                item_id=item.item_id,
                activity=item.activity,
                start_time=item.start_time,
                end_time=item.end_time,
                start_iso=start_dt.isoformat(),
                end_iso=end_dt.isoformat(),
                duration_minutes=duration_minutes,
                assigned_role=item.assigned_role,
                dependencies=item.dependencies,
                resources=item.resources,
                kind=item.kind,
            )
        )

    return sorted(enriched, key=lambda s: (s.start_time, s.end_time, s.item_id))


def _has_cycle(items: list[ScheduleItem]) -> bool:
    adj = {item.item_id: item.dependencies for item in items}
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

    return any(dfs(item.item_id) for item in items)


def validate_schedule(items: list[ScheduleItem]) -> list[ValidationIssue]:
    """Deterministically validate timing, overlaps, dependencies, setup/cleanup, and buffers."""
    issues: list[ValidationIssue] = []
    by_id = {item.item_id: item for item in items}

    if len(by_id) != len(items):
        issues.append(
            ValidationIssue(
                code="DUPLICATE_SCHEDULE_ID",
                severity="critical",
                area="schedule",
                affected_item="Schedule",
                message="Duplicate schedule item identifiers detected.",
            )
        )

    for item in items:
        if item.duration_minutes <= 0:
            issues.append(
                ValidationIssue(
                    code="INVALID_SCHEDULE_DURATION",
                    severity="critical",
                    area="schedule",
                    affected_item=f"{item.item_id} ({item.activity})",
                    message=(
                        f"End time ({item.end_time}) must be strictly after "
                        f"start time ({item.start_time})."
                    ),
                )
            )

        for dep_id in item.dependencies:
            dep = by_id.get(dep_id)
            if dep is None:
                issues.append(
                    ValidationIssue(
                        code="MISSING_SCHEDULE_DEPENDENCY",
                        severity="critical",
                        area="schedule",
                        affected_item=f"{item.item_id} ({item.activity})",
                        message=f"Depends on missing schedule item '{dep_id}'.",
                    )
                )
            elif dep.end_time > item.start_time:
                issues.append(
                    ValidationIssue(
                        code="SCHEDULE_DEPENDENCY_ORDER",
                        severity="critical",
                        area="schedule",
                        affected_item=f"{item.item_id} ({item.activity})",
                        message=(
                            f"Starts at {item.start_time} before dependency '{dep_id}' "
                            f"finishes at {dep.end_time}."
                        ),
                    )
                )

    if _has_cycle(items):
        issues.append(
            ValidationIssue(
                code="CIRCULAR_SCHEDULE_DEPENDENCY",
                severity="critical",
                area="schedule",
                affected_item="Schedule dependencies",
                message="Circular dependency detected in schedule items.",
            )
        )

    # Check overlaps among chronological items
    ordered = sorted(items, key=lambda s: (s.start_time, s.end_time))
    for i in range(len(ordered) - 1):
        curr = ordered[i]
        nxt = ordered[i + 1]
        if (
            curr.duration_minutes > 0
            and nxt.duration_minutes > 0
            and nxt.start_time < curr.end_time
        ):
            issues.append(
                ValidationIssue(
                    code="SCHEDULE_OVERLAP",
                    severity="critical",
                    area="schedule",
                    affected_item=f"{curr.item_id} & {nxt.item_id}",
                    message=(
                        f"'{curr.activity}' ({curr.start_time}-{curr.end_time}) overlaps with "
                        f"'{nxt.activity}' ({nxt.start_time}-{nxt.end_time})."
                    ),
                )
            )

    kinds = {item.kind for item in items}
    if "setup" not in kinds:
        issues.append(
            ValidationIssue(
                code="MISSING_SETUP_BLOCK",
                severity="warning",
                area="schedule",
                affected_item="Setup phase",
                message=(
                    "Schedule does not explicitly include a dedicated 'setup' block "
                    "before main sessions."
                ),
            )
        )
    if "cleanup" not in kinds:
        issues.append(
            ValidationIssue(
                code="MISSING_CLEANUP_BLOCK",
                severity="warning",
                area="schedule",
                affected_item="Cleanup phase",
                message=(
                    "Schedule does not explicitly include a dedicated 'cleanup' block "
                    "after the event."
                ),
            )
        )
    if "buffer" not in kinds:
        # Also detect natural gaps >= 10 minutes between consecutive blocks
        has_gap_buffer = False
        for i in range(len(ordered) - 1):
            curr_end = _parse_hhmm(ordered[i].end_time)
            nxt_start = _parse_hhmm(ordered[i + 1].start_time)
            gap_mins = (nxt_start.hour * 60 + nxt_start.minute) - (
                curr_end.hour * 60 + curr_end.minute
            )
            if gap_mins >= 10:
                has_gap_buffer = True
                break
        if not has_gap_buffer:
            issues.append(
                ValidationIssue(
                    code="MISSING_BUFFER_PERIOD",
                    severity="warning",
                    area="schedule",
                    affected_item="Schedule transitions",
                    message=(
                        "Schedule has no dedicated buffer block or transition gap "
                        "(>=10 min) between activities."
                    ),
                )
            )

    return issues
