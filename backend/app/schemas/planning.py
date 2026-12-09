from datetime import date
from enum import StrEnum
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.security import sanitize_untrusted_text


class ExecutionState(StrEnum):
    IDLE = "IDLE"
    VALIDATING_INPUT = "VALIDATING_INPUT"
    PLANNING = "PLANNING"
    EXECUTING = "EXECUTING"
    VALIDATING = "VALIDATING"
    REVIEWING = "REVIEWING"
    REVISION_REQUIRED = "REVISION_REQUIRED"
    REWORKING = "REWORKING"
    APPROVED = "APPROVED"
    NEEDS_ATTENTION = "NEEDS_ATTENTION"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class EventBriefRequest(BaseModel):
    """Strict validated event planning input supplied by the user."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    event_type: str = Field(min_length=2, max_length=120)
    event_date: date
    total_budget_inr: float = Field(ge=1000.0, le=100_000_000.0)
    guest_count: int = Field(ge=1, le=100_000)
    duration_hours: float = Field(default=5.0, ge=1.0, le=24.0)
    start_time: str = Field(default="10:00", pattern=r"^(?:[01]\d|2[0-3]):[0-5]\d$")
    timezone: str = Field(default="Asia/Kolkata", min_length=3, max_length=64)
    venue_context: str | None = Field(default=None, max_length=240)

    @field_validator("event_type")
    @classmethod
    def clean_event_type(cls, value: str) -> str:
        cleaned = sanitize_untrusted_text(value, 120)
        if len(cleaned) < 2:
            raise ValueError("Event type must contain at least 2 printable characters.")
        return cleaned

    @field_validator("venue_context")
    @classmethod
    def clean_venue_context(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = sanitize_untrusted_text(value, 240)
        return cleaned or None

    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError as exc:
            raise ValueError(f"Unsupported IANA timezone: {value}") from exc
        return value


# ---------------- Agent 1: Mastermind ----------------


class MastermindTask(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task_id: str = Field(min_length=2, max_length=24)
    title: str = Field(min_length=2, max_length=120)
    owner_role: str = Field(min_length=2, max_length=60)
    depends_on: list[str] = Field(default_factory=list, max_length=10)
    resources: list[str] = Field(default_factory=list, max_length=10)
    stage: Literal["before_event", "event_day", "after_event"] = "before_event"


class ResponsibilityAssignment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: str = Field(min_length=2, max_length=60)
    responsibilities: list[str] = Field(min_length=1, max_length=8)


class MastermindPlan(BaseModel):
    """Structured strategic plan returned by Mastermind agent."""

    model_config = ConfigDict(extra="forbid")

    planning_objectives: list[str] = Field(min_length=2, max_length=8)
    task_breakdown: list[MastermindTask] = Field(min_length=3, max_length=16)
    responsibility_assignments: list[ResponsibilityAssignment] = Field(min_length=2, max_length=10)
    dependencies: list[str] = Field(default_factory=list, max_length=12)
    required_resources: list[str] = Field(min_length=2, max_length=16)
    constraints: list[str] = Field(min_length=1, max_length=10)
    initial_risk_considerations: list[str] = Field(min_length=1, max_length=10)


# ---------------- Agent 2: Workhorse ----------------


class WorkhorseScheduleItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_id: str = Field(min_length=2, max_length=24)
    activity: str = Field(min_length=2, max_length=120)
    start_time: str = Field(pattern=r"^(?:[01]\d|2[0-3]):[0-5]\d$")
    end_time: str = Field(pattern=r"^(?:[01]\d|2[0-3]):[0-5]\d$")
    assigned_role: str = Field(min_length=2, max_length=60)
    dependencies: list[str] = Field(default_factory=list, max_length=8)
    resources: list[str] = Field(default_factory=list, max_length=8)
    kind: Literal["setup", "core", "buffer", "cleanup"] = "core"


class WorkhorseBudgetCategory(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: str = Field(min_length=2, max_length=80)
    allocation_weight: float = Field(gt=0.0, le=1000.0)
    reason: str = Field(min_length=4, max_length=200)
    essential: bool = True
    is_contingency: bool = False


class WorkhorseChecklistItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task_id: str = Field(min_length=2, max_length=24)
    task: str = Field(min_length=3, max_length=120)
    description: str = Field(min_length=4, max_length=240)
    priority: Literal["high", "medium", "low"] = "medium"
    assigned_role: str = Field(min_length=2, max_length=60)
    due_date: date
    stage: Literal["before_event", "event_day", "after_event"] = "before_event"
    dependencies: list[str] = Field(default_factory=list, max_length=8)


class WorkhorseDraft(BaseModel):
    """Structured draft returned by Workhorse agent prior to deterministic enrichment."""

    model_config = ConfigDict(extra="forbid")

    schedule: list[WorkhorseScheduleItem] = Field(min_length=3, max_length=20)
    budget_categories: list[WorkhorseBudgetCategory] = Field(min_length=3, max_length=12)
    checklist: list[WorkhorseChecklistItem] = Field(min_length=4, max_length=24)
    revision_notes: str | None = Field(default=None, max_length=400)


# ---------------- Deterministic Outputs ----------------


class ScheduleItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_id: str
    activity: str
    start_time: str
    end_time: str
    start_iso: str
    end_iso: str
    duration_minutes: int
    assigned_role: str
    dependencies: list[str]
    resources: list[str]
    kind: Literal["setup", "core", "buffer", "cleanup"]


class BudgetCategoryAllocation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: str
    allocation_weight: float
    amount_paise: int
    amount_inr: float
    percentage: float
    reason: str
    essential: bool
    is_contingency: bool


class BudgetSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total_budget_paise: int
    total_allocated_paise: int
    remaining_paise: int
    contingency_paise: int
    cost_per_guest_paise: int
    total_budget_inr: float
    total_allocated_inr: float
    remaining_inr: float
    contingency_inr: float
    cost_per_guest_inr: float
    categories: list[BudgetCategoryAllocation]


class ChecklistItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task_id: str
    task: str
    description: str
    priority: Literal["high", "medium", "low"]
    assigned_role: str
    due_date: date
    stage: Literal["before_event", "event_day", "after_event"]
    dependencies: list[str]
    completed: bool = False


class ValidationIssue(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str
    severity: Literal["critical", "warning"]
    area: Literal["schedule", "budget", "checklist"]
    affected_item: str
    message: str


class ValidationReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    passed: bool
    critical_count: int
    warning_count: int
    issues: list[ValidationIssue] = Field(default_factory=list)


# ---------------- Agent 3: Devil's Advocate ----------------


class ReviewIssue(BaseModel):
    model_config = ConfigDict(extra="forbid")

    issue_id: str = Field(min_length=2, max_length=24)
    area: Literal["schedule", "budget", "checklist", "operations"]
    severity: Literal["critical", "high", "medium", "low"]
    affected_item: str = Field(min_length=2, max_length=120)
    evidence: str = Field(min_length=4, max_length=280)
    recommended_correction: str = Field(min_length=4, max_length=280)


class DevilsAdvocateReview(BaseModel):
    """Independent structured audit produced by Devil's Advocate agent."""

    model_config = ConfigDict(extra="forbid")

    review_status: Literal["approved", "revision_required"]
    issues: list[ReviewIssue] = Field(default_factory=list, max_length=16)
    correction_instructions: list[str] = Field(default_factory=list, max_length=12)
    final_recommendation: str = Field(min_length=6, max_length=350)


# ---------------- Trace, SSE & API Responses ----------------


class AgentTraceEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    agent: Literal["mastermind", "workhorse", "devils_advocate", "deterministic_validator"]
    cycle: int
    status: Literal["started", "completed", "failed"]
    summary: str
    duration_ms: int | None = None


class EventPlanResponse(BaseModel):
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
