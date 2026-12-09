from pydantic import BaseModel, ConfigDict

from app.agents.base import BaseAgent
from app.agents.prompts import WORKHORSE_SYSTEM_PROMPT, build_workhorse_prompt
from app.schemas.planning import (
    DevilsAdvocateReview,
    EventBriefRequest,
    MastermindPlan,
    ValidationReport,
    WorkhorseDraft,
)


class WorkhorseInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    brief: EventBriefRequest
    mastermind: MastermindPlan
    prior_draft: WorkhorseDraft | None = None
    review_feedback: DevilsAdvocateReview | None = None
    validation_report: ValidationReport | None = None


class WorkhorseAgent(BaseAgent[WorkhorseInput, WorkhorseDraft]):
    """Agent 2: Tactical plan execution and structured revision."""

    name = "workhorse"

    async def run(self, agent_input: WorkhorseInput) -> WorkhorseDraft:
        return await self._client.generate_structured(
            system_instruction=WORKHORSE_SYSTEM_PROMPT,
            user_prompt=build_workhorse_prompt(
                brief=agent_input.brief,
                mastermind=agent_input.mastermind,
                prior_draft=agent_input.prior_draft,
                review_feedback=agent_input.review_feedback,
                validation_report=agent_input.validation_report,
            ),
            response_schema=WorkhorseDraft,
            temperature=0.2,
            timeout_seconds=self._timeout_seconds,
        )
