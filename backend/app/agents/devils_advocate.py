from pydantic import BaseModel, ConfigDict, Field

from app.agents.base import BaseAgent
from app.agents.prompts import DEVILS_ADVOCATE_SYSTEM_PROMPT, build_devils_advocate_prompt
from app.schemas.planning import (
    DevilsAdvocateReview,
    EventBriefRequest,
    MastermindPlan,
    ValidationReport,
    WorkhorseDraft,
)


class DevilsAdvocateInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    brief: EventBriefRequest
    mastermind: MastermindPlan
    draft: WorkhorseDraft
    validation_report: ValidationReport
    cycle: int = Field(ge=0)


class DevilsAdvocateAgent(BaseAgent[DevilsAdvocateInput, DevilsAdvocateReview]):
    """Agent 3: Independent quality assurance and structured correction generation."""

    name = "devils_advocate"

    async def run(self, agent_input: DevilsAdvocateInput) -> DevilsAdvocateReview:
        return await self._client.generate_structured(
            system_instruction=DEVILS_ADVOCATE_SYSTEM_PROMPT,
            user_prompt=build_devils_advocate_prompt(
                brief=agent_input.brief,
                mastermind=agent_input.mastermind,
                draft=agent_input.draft,
                validation_report=agent_input.validation_report,
                cycle=agent_input.cycle,
            ),
            response_schema=DevilsAdvocateReview,
            temperature=0.1,
            timeout_seconds=self._timeout_seconds,
        )
