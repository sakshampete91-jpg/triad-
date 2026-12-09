import asyncio
import time
import uuid
from collections.abc import Awaitable, Callable

from app.agents.devils_advocate import DevilsAdvocateAgent, DevilsAdvocateInput
from app.agents.mastermind import MastermindAgent, MastermindInput
from app.agents.workhorse import WorkhorseAgent, WorkhorseInput
from app.core.logging import get_logger
from app.domain.state_machine import OrchestrationStateMachine
from app.schemas.planning import (
    AgentTraceEntry,
    BudgetSummary,
    ChecklistItem,
    DevilsAdvocateReview,
    EventBriefRequest,
    EventPlanResponse,
    ExecutionState,
    MastermindPlan,
    ReviewIssue,
    ScheduleItem,
    StreamEventPayload,
    ValidationReport,
    WorkhorseDraft,
)
from app.validators.plan_validator import enrich_and_validate_draft

logger = get_logger(__name__)

EventCallback = Callable[[StreamEventPayload], Awaitable[None]]

TERMINAL_STATES = frozenset(
    {
        ExecutionState.APPROVED,
        ExecutionState.NEEDS_ATTENTION,
        ExecutionState.FAILED,
        ExecutionState.CANCELLED,
    }
)


async def _noop_emit(_event: StreamEventPayload) -> None:
    return None


def _needs_revision(review: DevilsAdvocateReview, validation: ValidationReport) -> bool:
    if not validation.passed:
        return True
    if review.review_status == "revision_required":
        return True
    return any(issue.severity in ("critical", "high") for issue in review.issues)


def _merge_validation_into_review(
    review: DevilsAdvocateReview,
    validation: ValidationReport,
) -> DevilsAdvocateReview:
    """Ensure critical deterministic validation failures always surface in the review verdict."""
    if validation.passed:
        return review

    existing_ids = {issue.issue_id for issue in review.issues}
    extra_issues: list[ReviewIssue] = []
    extra_instructions: list[str] = list(review.correction_instructions)

    for idx, val_issue in enumerate(validation.issues):
        if val_issue.severity != "critical":
            continue
        issue_id = f"DET-{idx + 1}"
        if issue_id not in existing_ids:
            extra_issues.append(
                ReviewIssue(
                    issue_id=issue_id,
                    area=val_issue.area,
                    severity="critical",
                    affected_item=val_issue.affected_item,
                    evidence=val_issue.message,
                    recommended_correction=f"Resolve deterministic {val_issue.code} violation.",
                )
            )
            extra_instructions.append(f"Fix {val_issue.affected_item}: {val_issue.message}")

    return DevilsAdvocateReview(
        review_status="revision_required",
        issues=[*review.issues, *extra_issues][:16],
        correction_instructions=extra_instructions[:12],
        final_recommendation=(
            "Plan cannot be approved because critical deterministic validation errors remain."
        ),
    )


class EventPlanningOrchestrator:
    """Coordinates Mastermind, Workhorse, deterministic validators, and Devil's Advocate."""

    def __init__(
        self,
        *,
        mastermind: MastermindAgent,
        workhorse: WorkhorseAgent,
        devils_advocate: DevilsAdvocateAgent,
        max_revision_cycles: int = 2,
    ) -> None:
        self._mastermind = mastermind
        self._workhorse = workhorse
        self._devils_advocate = devils_advocate
        self._max_revision_cycles = max_revision_cycles

    async def _run_mastermind(
        self,
        *,
        run_id: str,
        sm: OrchestrationStateMachine,
        brief: EventBriefRequest,
        traces: list[AgentTraceEntry],
        emit_event: EventCallback,
    ) -> MastermindPlan:
        sm.transition(ExecutionState.PLANNING)
        await emit_event(
            StreamEventPayload(
                event="agent.started",
                run_id=run_id,
                state=sm.state,
                agent="mastermind",
                summary="Mastermind is breaking down tasks, roles, dependencies, and risks.",
            )
        )
        t0 = time.monotonic()
        plan = await self._mastermind.run(MastermindInput(brief=brief))
        elapsed_ms = int((time.monotonic() - t0) * 1000)
        traces.append(
            AgentTraceEntry(
                agent="mastermind",
                cycle=0,
                status="completed",
                summary=(
                    f"Identified {len(plan.task_breakdown)} tasks across "
                    f"{len(plan.responsibility_assignments)} roles."
                ),
                duration_ms=elapsed_ms,
            )
        )
        await emit_event(
            StreamEventPayload(
                event="agent.completed",
                run_id=run_id,
                state=sm.state,
                agent="mastermind",
                summary="Mastermind completed strategic breakdown.",
            )
        )
        return plan

    async def _run_workhorse(
        self,
        *,
        run_id: str,
        sm: OrchestrationStateMachine,
        brief: EventBriefRequest,
        mastermind_plan: MastermindPlan,
        traces: list[AgentTraceEntry],
        emit_event: EventCallback,
        cycle: int,
        prior_draft: WorkhorseDraft | None = None,
        review_feedback: DevilsAdvocateReview | None = None,
        validation_report: ValidationReport | None = None,
    ) -> WorkhorseDraft:
        target_state = ExecutionState.EXECUTING if cycle == 0 else ExecutionState.REWORKING
        sm.transition(target_state)
        start_summary = (
            "Workhorse is drafting the schedule, budget weights, and checklist."
            if cycle == 0
            else f"Workhorse revising plan (cycle {cycle})."
        )
        await emit_event(
            StreamEventPayload(
                event="agent.started",
                run_id=run_id,
                state=sm.state,
                cycle=cycle,
                agent="workhorse",
                summary=start_summary,
            )
        )
        t0 = time.monotonic()
        draft = await self._workhorse.run(
            WorkhorseInput(
                brief=brief,
                mastermind=mastermind_plan,
                prior_draft=prior_draft,
                review_feedback=review_feedback,
                validation_report=validation_report,
            )
        )
        elapsed_ms = int((time.monotonic() - t0) * 1000)
        done_summary = (
            f"Drafted {len(draft.schedule)} schedule blocks, "
            f"{len(draft.budget_categories)} budget categories, and "
            f"{len(draft.checklist)} checklist tasks."
            if cycle == 0
            else f"Completed revision cycle {cycle}."
        )
        traces.append(
            AgentTraceEntry(
                agent="workhorse",
                cycle=cycle,
                status="completed",
                summary=done_summary,
                duration_ms=elapsed_ms,
            )
        )
        await emit_event(
            StreamEventPayload(
                event="agent.completed",
                run_id=run_id,
                state=sm.state,
                cycle=cycle,
                agent="workhorse",
                summary=(
                    "Workhorse completed initial event draft."
                    if cycle == 0
                    else f"Workhorse completed revision cycle {cycle}."
                ),
            )
        )
        return draft

    async def _run_validation_and_review(
        self,
        *,
        run_id: str,
        sm: OrchestrationStateMachine,
        brief: EventBriefRequest,
        mastermind_plan: MastermindPlan,
        draft: WorkhorseDraft,
        traces: list[AgentTraceEntry],
        emit_event: EventCallback,
        cycle: int,
    ) -> tuple[
        list[ScheduleItem],
        BudgetSummary,
        list[ChecklistItem],
        ValidationReport,
        DevilsAdvocateReview,
    ]:
        sm.transition(ExecutionState.VALIDATING)
        schedule, budget, checklist, validation = enrich_and_validate_draft(brief, draft)
        traces.append(
            AgentTraceEntry(
                agent="deterministic_validator",
                cycle=cycle,
                status="completed",
                summary=(
                    f"Validation {'passed' if validation.passed else 'flagged issues'} "
                    f"({validation.critical_count} critical, "
                    f"{validation.warning_count} warnings)."
                ),
            )
        )
        await emit_event(
            StreamEventPayload(
                event="validation.completed",
                run_id=run_id,
                state=sm.state,
                cycle=cycle,
                summary=(
                    f"Deterministic validation finished: {validation.critical_count} "
                    f"critical, {validation.warning_count} warning(s)."
                ),
            )
        )

        sm.transition(ExecutionState.REVIEWING)
        await emit_event(
            StreamEventPayload(
                event="agent.started",
                run_id=run_id,
                state=sm.state,
                cycle=cycle,
                agent="devils_advocate",
                summary="Devil's Advocate is auditing timings, budget weights, and risks.",
            )
        )
        t0 = time.monotonic()
        raw_review = await self._devils_advocate.run(
            DevilsAdvocateInput(
                brief=brief,
                mastermind=mastermind_plan,
                draft=draft,
                validation_report=validation,
                cycle=cycle,
            )
        )
        review = _merge_validation_into_review(raw_review, validation)
        elapsed_ms = int((time.monotonic() - t0) * 1000)
        traces.append(
            AgentTraceEntry(
                agent="devils_advocate",
                cycle=cycle,
                status="completed",
                summary=(
                    f"Audit verdict: {review.review_status} ({len(review.issues)} issue(s) noted)."
                ),
                duration_ms=elapsed_ms,
            )
        )
        await emit_event(
            StreamEventPayload(
                event="review.completed",
                run_id=run_id,
                state=sm.state,
                cycle=cycle,
                agent="devils_advocate",
                summary=f"Devil's Advocate verdict: {review.review_status}.",
            )
        )
        return schedule, budget, checklist, validation, review

    async def execute(
        self,
        brief: EventBriefRequest,
        *,
        emit: EventCallback | None = None,
        run_id: str | None = None,
    ) -> EventPlanResponse:
        """Execute the full three-agent planning, validation, and bounded review workflow."""
        emit_event = emit or _noop_emit
        active_run_id = run_id or f"run-{uuid.uuid4().hex[:12]}"
        sm = OrchestrationStateMachine()
        traces: list[AgentTraceEntry] = []

        try:
            sm.transition(ExecutionState.VALIDATING_INPUT)
            await emit_event(
                StreamEventPayload(
                    event="run.started",
                    run_id=active_run_id,
                    state=sm.state,
                    summary="Validated brief; starting three-agent planning workflow.",
                )
            )

            mastermind_plan = await self._run_mastermind(
                run_id=active_run_id,
                sm=sm,
                brief=brief,
                traces=traces,
                emit_event=emit_event,
            )
            draft = await self._run_workhorse(
                run_id=active_run_id,
                sm=sm,
                brief=brief,
                mastermind_plan=mastermind_plan,
                traces=traces,
                emit_event=emit_event,
                cycle=0,
            )

            revision_count = 0
            while True:
                (
                    schedule,
                    budget,
                    checklist,
                    validation,
                    review,
                ) = await self._run_validation_and_review(
                    run_id=active_run_id,
                    sm=sm,
                    brief=brief,
                    mastermind_plan=mastermind_plan,
                    draft=draft,
                    traces=traces,
                    emit_event=emit_event,
                    cycle=revision_count,
                )

                if not _needs_revision(review, validation):
                    sm.transition(ExecutionState.APPROVED)
                    break

                if revision_count >= self._max_revision_cycles:
                    sm.transition(ExecutionState.NEEDS_ATTENTION)
                    break

                sm.transition(ExecutionState.REVISION_REQUIRED)
                revision_count += 1
                await emit_event(
                    StreamEventPayload(
                        event="revision.started",
                        run_id=active_run_id,
                        state=sm.state,
                        cycle=revision_count,
                        agent="workhorse",
                        summary=(
                            f"Revision cycle {revision_count}/{self._max_revision_cycles}: "
                            "Workhorse is applying Devil's Advocate corrections."
                        ),
                    )
                )
                draft = await self._run_workhorse(
                    run_id=active_run_id,
                    sm=sm,
                    brief=brief,
                    mastermind_plan=mastermind_plan,
                    traces=traces,
                    emit_event=emit_event,
                    cycle=revision_count,
                    prior_draft=draft,
                    review_feedback=review,
                    validation_report=validation,
                )

            result = EventPlanResponse(
                run_id=active_run_id,
                state=sm.state,
                revision_count=revision_count,
                brief=brief,
                mastermind=mastermind_plan,
                schedule=schedule,
                budget=budget,
                checklist=checklist,
                validation=validation,
                review=review,
                agent_traces=traces,
            )
            await emit_event(
                StreamEventPayload(
                    event="plan.completed",
                    run_id=active_run_id,
                    state=sm.state,
                    cycle=revision_count,
                    summary=f"Workflow finished with status {sm.state.value}.",
                    data=result.model_dump(mode="json"),
                )
            )
            return result
        except asyncio.CancelledError:
            if sm.state not in TERMINAL_STATES:
                sm.transition(ExecutionState.CANCELLED)
            logger.info("Orchestration run %s cancelled by client.", active_run_id)
            raise
        except Exception as exc:
            if sm.state not in TERMINAL_STATES:
                sm.transition(ExecutionState.FAILED)
            logger.warning("Orchestration run %s failed: %s", active_run_id, type(exc).__name__)
            await emit_event(
                StreamEventPayload(
                    event="run.failed",
                    run_id=active_run_id,
                    state=sm.state,
                    summary=str(exc) or "Planning workflow failed.",
                )
            )
            raise
