from abc import ABC, abstractmethod

from pydantic import BaseModel

from app.infrastructure.gemini_client import StructuredModelClient


class BaseAgent[InputT: BaseModel, OutputT: BaseModel](ABC):
    """Abstract base for independent TRIAD agents."""

    name: str

    def __init__(self, client: StructuredModelClient, timeout_seconds: float = 45.0) -> None:
        self._client = client
        self._timeout_seconds = timeout_seconds

    @abstractmethod
    async def run(self, agent_input: InputT) -> OutputT:
        """Execute this agent's dedicated AI call and return validated output."""
