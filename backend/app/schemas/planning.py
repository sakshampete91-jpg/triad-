from datetime import date, datetime
from enum import StrEnum
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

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

    @model_validator(mode="after")
    def validate_future_or_today_date(self) -> "EventBriefRequest":
        today_in_tz = datetime.now(ZoneInfo(self.timezone)).date()
        if self.event_date < today_in_tz:
            raise ValueError(
                f"Event date ({self.event_date.isoformat()}) cannot be in the past "
                f"for timezone {self.timezone}."
            )
        return self


# ---------------- Agent 1: Mastermind ----------------
# Note: Keep JSON Schema simple for Gemini's guided-decoding FSM (avoid nested
# minLength/maxLength/maxItems/pattern matchers in Field); enforce limits in Python validators.


class MastermindTask(BaseModel):
    task_id: str
    title: str
    owner_role: str
    depends_on: list[str] = Field(default_factory=list)
    resources: list[str] = Field(default_factory=list)
    stage: Literal["before_event", "event_day", "after_event"] = "before_event"


class ResponsibilityAssignment(BaseModel):
    role: str
    responsibilities: list[str]


class MastermindPlan(BaseModel):
    """Structured strategic plan returned by Mastermind agent."""

    planning_objectives: list[str]
    task_breakdown: list[MastermindTask]
    responsibility_assignments: list[ResponsibilityAssignment]
    dependencies: list[str] = Field(default_factory=list)
    required_resources: list[str]
    constraints: list[str]
    initial_risk_considerations: list[str]

    @field_validator("task_breakdown")
    @classmethod
    def check_tasks_non_empty(cls, value: list[MastermindTask]) -> list[MastermindTask]:
        if len(value) < 2:
            raise ValueError("Mastermind must produce at least 2 tasks.")
        return value[:16]


# ---------------- Agent 2: Workhorse ----------------


class WorkhorseScheduleItem(BaseModel):
    item_id: str
    activity: str
    start_time: str = Field(description="24-hour HH:MM start time")
    end_time: str = Field(description="24-hour HH:MM end time")
    assigned_role: str
    dependencies: list[str] = Field(default_factory=list)
    resources: list[str] = Field(default_factory=list)
    kind: Literal["setup", "core", "buffer", "cleanup"] = "core"

    @field_validator("start_time", "end_time")
    @classmethod
    def check_hhmm(cls, value: str) -> str:
        parts = value.strip().split(":")
        if len(parts) != 2 or not parts[0].isdigit() or not parts[1].isdigit():
            raise ValueError(f"Invalid HH:MM time format: {value}")
        hour, minute = int(parts[0]), int(parts[1])
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            raise ValueError(f"Out-of-range HH:MM time: {value}")
        return f"{hour:02d}:{minute:02d}"


class WorkhorseBudgetCategory(BaseModel):
    category: str
    allocation_weight: float = Field(description="Positive relative budget weight (> 0)")
    reason: str
    essential: bool = True
    is_contingency: bool = False

    @field_validator("allocation_weight")
    @classmethod
    def check_positive_weight(cls, value: float) -> float:
        if value <= 0 or value > 10000:
            raise ValueError("allocation_weight must be > 0 and <= 10000.")
        return value


class WorkhorseChecklistItem(BaseModel):
    task_id: str
    task: str
    description: str
    priority: Literal["high", "medium", "low"] = "medium"
    assigned_role: str
    due_date: date = Field(description="YYYY-MM-DD date")
    stage: Literal["before_event", "event_day", "after_event"] = "before_event"
    dependencies: list[str] = Field(default_factory=list)


class WorkhorseDraft(BaseModel):
    """Structured draft returned by Workhorse agent prior to deterministic enrichment."""

    schedule: list[WorkhorseScheduleItem]
    budget_categories: list[WorkhorseBudgetCategory]
    checklist: list[WorkhorseChecklistItem]
    revision_notes: str | None = None

    @field_validator("schedule", "budget_categories", "checklist")
    @classmethod
    def check_non_empty_sections(cls, value: list[object]) -> list[object]:
        if len(value) < 2:
            raise ValueError("Workhorse section must contain at least 2 entries.")
        return value[:24]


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
    issue_id: str
    area: Literal["schedule", "budget", "checklist", "operations"]
    severity: Literal["critical", "high", "medium", "low"]
    affected_item: str
    evidence: str
    recommended_correction: str


class DevilsAdvocateReview(BaseModel):
    """Independent structured audit produced by Devil's Advocate agent."""

    review_status: Literal["approved", "revision_required"]
    issues: list[ReviewIssue] = Field(default_factory=list)
    correction_instructions: list[str] = Field(default_factory=list)
    final_recommendation: str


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
