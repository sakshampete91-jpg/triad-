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
    DevilsAdvocateReview,
    EventBriefRequest,
    EventPlanResponse,
    ExecutionState,
    ReviewIssue,
    StreamEventPayload,
    ValidationReport,
)
from app.validators.plan_validator import enrich_and_validate_draft

logger = get_logger(__name__)

EventCallback = Callable[[StreamEventPayload], Awaitable[None]]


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

    async def execute(
        self,
        brief: EventBriefRequest,
        *,
        emit: EventCallback | None = None,
        run_id: str | None = None,
    ) -> EventPlanResponse:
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

            # 1. Mastermind strategic planning
            sm.transition(ExecutionState.PLANNING)
            await emit_event(
                StreamEventPayload(
                    event="agent.started",
                    run_id=active_run_id,
                    state=sm.state,
                    agent="mastermind",
                    summary="Mastermind is breaking down tasks, roles, dependencies, and risks.",
                )
            )
            t0 = time.monotonic()
            mastermind_plan = await self._mastermind.run(MastermindInput(brief=brief))
            ms = int((time.monotonic() - t0) * 1000)
            traces.append(
                AgentTraceEntry(
                    agent="mastermind",
                    cycle=0,
                    status="completed",
                    summary=(
                        f"Identified {len(mastermind_plan.task_breakdown)} tasks across "
                        f"{len(mastermind_plan.responsibility_assignments)} roles."
                    ),
                    duration_ms=ms,
                )
            )
            await emit_event(
                StreamEventPayload(
                    event="agent.completed",
                    run_id=active_run_id,
                    state=sm.state,
                    agent="mastermind",
                    summary="Mastermind completed strategic breakdown.",
                )
            )

            # 2. Initial Workhorse execution
            sm.transition(ExecutionState.EXECUTING)
            await emit_event(
                StreamEventPayload(
                    event="agent.started",
                    run_id=active_run_id,
                    state=sm.state,
                    agent="workhorse",
                    summary="Workhorse is drafting the schedule, budget weights, and checklist.",
                )
            )
            t1 = time.monotonic()
            draft = await self._workhorse.run(
                WorkhorseInput(brief=brief, mastermind=mastermind_plan)
            )
            ms = int((time.monotonic() - t1) * 1000)
            traces.append(
                AgentTraceEntry(
                    agent="workhorse",
                    cycle=0,
                    status="completed",
                    summary=(
                        f"Drafted {len(draft.schedule)} schedule blocks, "
                        f"{len(draft.budget_categories)} budget categories, and "
                        f"{len(draft.checklist)} checklist tasks."
                    ),
                    duration_ms=ms,
                )
            )
            await emit_event(
                StreamEventPayload(
                    event="agent.completed",
                    run_id=active_run_id,
                    state=sm.state,
                    agent="workhorse",
                    summary="Workhorse completed initial event draft.",
                )
            )

            # 3. Deterministic validation + Devil's Advocate bounded revision loop
            revision_count = 0
            while True:
                sm.transition(ExecutionState.VALIDATING)
                schedule, budget, checklist, validation = enrich_and_validate_draft(brief, draft)
                traces.append(
                    AgentTraceEntry(
                        agent="deterministic_validator",
                        cycle=revision_count,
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
                        run_id=active_run_id,
                        state=sm.state,
                        cycle=revision_count,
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
                        run_id=active_run_id,
                        state=sm.state,
                        cycle=revision_count,
                        agent="devils_advocate",
                        summary="Devil's Advocate is auditing timings, budget weights, and risks.",
                    )
                )
                t_rev = time.monotonic()
                raw_review = await self._devils_advocate.run(
                    DevilsAdvocateInput(
                        brief=brief,
                        mastermind=mastermind_plan,
                        draft=draft,
                        validation_report=validation,
                        cycle=revision_count,
                    )
                )
                review = _merge_validation_into_review(raw_review, validation)
                ms = int((time.monotonic() - t_rev) * 1000)
                traces.append(
                    AgentTraceEntry(
                        agent="devils_advocate",
                        cycle=revision_count,
                        status="completed",
                        summary=(
                            f"Audit verdict: {review.review_status} "
                            f"({len(review.issues)} issue(s) noted)."
                        ),
                        duration_ms=ms,
                    )
                )
                await emit_event(
                    StreamEventPayload(
                        event="review.completed",
                        run_id=active_run_id,
                        state=sm.state,
                        cycle=revision_count,
                        agent="devils_advocate",
                        summary=f"Devil's Advocate verdict: {review.review_status}.",
                    )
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

                sm.transition(ExecutionState.REWORKING)
                await emit_event(
                    StreamEventPayload(
                        event="agent.started",
                        run_id=active_run_id,
                        state=sm.state,
                        cycle=revision_count,
                        agent="workhorse",
                        summary=f"Workhorse revising plan (cycle {revision_count}).",
                    )
                )
                t_rework = time.monotonic()
                draft = await self._workhorse.run(
                    WorkhorseInput(
                        brief=brief,
                        mastermind=mastermind_plan,
                        prior_draft=draft,
                        review_feedback=review,
                        validation_report=validation,
                    )
                )
                ms = int((time.monotonic() - t_rework) * 1000)
                traces.append(
                    AgentTraceEntry(
                        agent="workhorse",
                        cycle=revision_count,
                        status="completed",
                        summary=f"Completed revision cycle {revision_count}.",
                        duration_ms=ms,
                    )
                )
                await emit_event(
                    StreamEventPayload(
                        event="agent.completed",
                        run_id=active_run_id,
                        state=sm.state,
                        cycle=revision_count,
                        agent="workhorse",
                        summary=f"Workhorse completed revision cycle {revision_count}.",
                    )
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
            if sm.state not in (
                ExecutionState.APPROVED,
                ExecutionState.NEEDS_ATTENTION,
                ExecutionState.FAILED,
                ExecutionState.CANCELLED,
            ):
                sm.transition(ExecutionState.CANCELLED)
            logger.info("Orchestration run %s cancelled by client.", active_run_id)
            raise
        except Exception as exc:
            if sm.state not in (
                ExecutionState.APPROVED,
                ExecutionState.NEEDS_ATTENTION,
                ExecutionState.FAILED,
                ExecutionState.CANCELLED,
            ):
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
