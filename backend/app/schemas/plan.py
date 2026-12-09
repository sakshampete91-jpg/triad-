from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict


class ScheduleItem(BaseModel):
    """Deterministically enriched schedule activity with timezone ISO timestamps."""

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
    """Exact integer-paise category allocation derived from Workhorse weights."""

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
    """Complete deterministic budget breakdown guaranteeing zero rounding discrepancy."""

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
    """Actionable checklist entry grouped by event stage."""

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
    """Finding raised by deterministic schedule, budget, or checklist rules."""

    model_config = ConfigDict(extra="forbid")

    code: str
    severity: Literal["critical", "warning"]
    area: Literal["schedule", "budget", "checklist"]
    affected_item: str
    message: str


class ValidationReport(BaseModel):
    """Aggregated result from deterministic verification checks."""

    model_config = ConfigDict(extra="forbid")

    passed: bool
    critical_count: int
    warning_count: int
    issues: list[ValidationIssue]
