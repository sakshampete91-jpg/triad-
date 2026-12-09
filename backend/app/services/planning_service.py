import asyncio
import contextlib
from collections.abc import AsyncGenerator

from app.agents.devils_advocate import DevilsAdvocateAgent
from app.agents.mastermind import MastermindAgent
from app.agents.workhorse import WorkhorseAgent
from app.core.config import Settings
from app.infrastructure.gemini_client import (
    GeminiStructuredClient,
    StructuredModelClient,
)
from app.orchestration.orchestrator import EventPlanningOrchestrator
from app.schemas.planning import (
    EventBriefRequest,
    EventPlanResponse,
    ExecutionState,
    StreamEventPayload,
)


class ConcurrencyLimitError(RuntimeError):
    """Raised when container concurrent planning slots are saturated."""


class PlanningService:
    """Application service managing concurrency, orchestrator wiring, and SSE streaming."""

    def __init__(
        self,
        settings: Settings,
        model_client: StructuredModelClient | None = None,
    ) -> None:
        self._settings = settings
        self._model_client: StructuredModelClient = model_client or GeminiStructuredClient(settings)
        self._semaphore = asyncio.Semaphore(settings.max_concurrent_runs)

    def _build_orchestrator(self) -> EventPlanningOrchestrator:
        timeout = self._settings.gemini_timeout_seconds
        return EventPlanningOrchestrator(
            mastermind=MastermindAgent(self._model_client, timeout_seconds=timeout),
            workhorse=WorkhorseAgent(self._model_client, timeout_seconds=timeout),
            devils_advocate=DevilsAdvocateAgent(self._model_client, timeout_seconds=timeout),
            max_revision_cycles=self._settings.max_revision_cycles,
        )

    def is_ready(self) -> bool:
        return self._settings.has_gemini_key()

    async def generate_plan(self, brief: EventBriefRequest) -> EventPlanResponse:
        if self._semaphore.locked():
            raise ConcurrencyLimitError(
                "Server planning capacity is currently busy. Please retry shortly."
            )
        async with self._semaphore:
            orchestrator = self._build_orchestrator()
            return await orchestrator.execute(brief)

    async def stream_plan(
        self,
        brief: EventBriefRequest,
    ) -> AsyncGenerator[StreamEventPayload, None]:
        if self._semaphore.locked():
            raise ConcurrencyLimitError(
                "Server planning capacity is currently busy. Please retry shortly."
            )

        queue: asyncio.Queue[StreamEventPayload | None] = asyncio.Queue()

        async def emit(payload: StreamEventPayload) -> None:
            await queue.put(payload)

        async def runner() -> None:
            try:
                async with self._semaphore:
                    orchestrator = self._build_orchestrator()
                    await orchestrator.execute(brief, emit=emit)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                # run.failed event is normally emitted by orchestrator; guard against pre-run errors
                if queue.empty():
                    await queue.put(
                        StreamEventPayload(
                            event="run.failed",
                            run_id="run-error",
                            state=ExecutionState.FAILED,
                            summary=str(exc) or "Plan generation failed.",
                        )
                    )
            finally:
                await queue.put(None)

        task = asyncio.create_task(runner())
        try:
            while True:
                item = await queue.get()
                if item is None:
                    break
                yield item
        finally:
            if not task.done():
                task.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await task
