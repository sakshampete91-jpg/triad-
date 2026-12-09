from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from app.domain.graph import has_dependency_cycle
from app.schemas.planning import ScheduleItem, ValidationIssue, WorkhorseScheduleItem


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


def _validate_item_timings_and_deps(
    items: list[ScheduleItem],
    by_id: dict[str, ScheduleItem],
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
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
    return issues


def _validate_overlaps(ordered: list[ScheduleItem]) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    for i in range(len(ordered) - 1):
        curr, nxt = ordered[i], ordered[i + 1]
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
    return issues


def _has_buffer_or_gap(ordered: list[ScheduleItem]) -> bool:
    if any(item.kind == "buffer" for item in ordered):
        return True
    for i in range(len(ordered) - 1):
        curr_end = _parse_hhmm(ordered[i].end_time)
        nxt_start = _parse_hhmm(ordered[i + 1].start_time)
        gap_mins = (nxt_start.hour * 60 + nxt_start.minute) - (curr_end.hour * 60 + curr_end.minute)
        if gap_mins >= 10:
            return True
    return False


def _validate_phase_coverage(ordered: list[ScheduleItem]) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    kinds = {item.kind for item in ordered}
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
    if not _has_buffer_or_gap(ordered):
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

    issues.extend(_validate_item_timings_and_deps(items, by_id))
    if has_dependency_cycle({item.item_id: item.dependencies for item in items}):
        issues.append(
            ValidationIssue(
                code="CIRCULAR_SCHEDULE_DEPENDENCY",
                severity="critical",
                area="schedule",
                affected_item="Schedule dependencies",
                message="Circular dependency detected in schedule items.",
            )
        )

    ordered = sorted(items, key=lambda s: (s.start_time, s.end_time))
    issues.extend(_validate_overlaps(ordered))
    issues.extend(_validate_phase_coverage(ordered))
    return issues
