from pydantic import BaseModel, ConfigDict

from app.agents.base import BaseAgent
from app.agents.prompts import MASTERMIND_SYSTEM_PROMPT, build_mastermind_prompt
from app.schemas.planning import EventBriefRequest, MastermindPlan


class MastermindInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    brief: EventBriefRequest


class MastermindAgent(BaseAgent[MastermindInput, MastermindPlan]):
    """Agent 1: Strategic event planning, task breakdown, and risk identification."""

    name = "mastermind"

    async def run(self, agent_input: MastermindInput) -> MastermindPlan:
        return await self._client.generate_structured(
            system_instruction=MASTERMIND_SYSTEM_PROMPT,
            user_prompt=build_mastermind_prompt(agent_input.brief),
            response_schema=MastermindPlan,
            temperature=0.3,
            timeout_seconds=self._timeout_seconds,
        )
