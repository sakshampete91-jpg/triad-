from datetime import date, datetime
from enum import StrEnum
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.security import sanitize_untrusted_text


class ExecutionState(StrEnum):
    """Permitted states for the TRIAD orchestration state machine."""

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
