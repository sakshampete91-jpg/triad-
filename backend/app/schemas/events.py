from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.schemas.agents import DevilsAdvocateReview, MastermindPlan
from app.schemas.plan import BudgetSummary, ChecklistItem, ScheduleItem, ValidationReport
from app.schemas.requests import EventBriefRequest, ExecutionState


class AgentTraceEntry(BaseModel):
    """Audit record describing one step executed during planning."""

    model_config = ConfigDict(extra="forbid")

    agent: Literal["mastermind", "workhorse", "devils_advocate", "deterministic_validator"]
    cycle: int
    status: Literal["started", "completed", "failed"]
    summary: str
    duration_ms: int | None = None


class EventPlanResponse(BaseModel):
    """Final event planning response returned synchronously or via plan.completed SSE."""

    model_config = ConfigDict(extra="forbid")

    run_id: str
    state: ExecutionState
    revision_count: int
    brief: EventBriefRequest
    mastermind: MastermindPlan
    schedule: list[ScheduleItem]
    budget: BudgetSummary
    checklist: list[ChecklistItem]
    validation: ValidationReport
    review: DevilsAdvocateReview
    agent_traces: list[AgentTraceEntry]
    privacy_notice: str = (
        "Event brief parameters were processed by TRIAD's backend orchestration service "
        "and sent to the configured Google Gemini API to generate this plan. "
        "No guest personal details were collected or stored."
    )


class StreamEventPayload(BaseModel):
    """Typed Server-Sent Event payload emitted during multi-agent execution."""

    model_config = ConfigDict(extra="forbid")

    event: Literal[
        "run.started",
        "agent.started",
        "agent.completed",
        "validation.completed",
        "review.completed",
        "revision.started",
        "plan.completed",
        "run.failed",
    ]
    run_id: str
    state: ExecutionState
    cycle: int = 0
    agent: Literal["mastermind", "workhorse", "devils_advocate"] | None = None
    summary: str
    data: dict[str, object] | None = None
