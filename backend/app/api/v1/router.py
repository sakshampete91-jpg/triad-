import json
from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import JSONResponse, StreamingResponse

from app.core.config import Settings, get_settings
from app.infrastructure.gemini_client import (
    AgentConfigurationError,
    AgentExecutionError,
    AgentTimeoutError,
)
from app.schemas.planning import EventBriefRequest, EventPlanResponse
from app.services.planning_service import ConcurrencyLimitError, PlanningService

router = APIRouter(prefix="/api/v1", tags=["planning"])


def get_planning_service(request: Request) -> PlanningService:
    service: PlanningService = request.app.state.planning_service
    return service


@router.get("/health")
async def health_check(
    settings: Annotated[Settings, Depends(get_settings)],
) -> dict[str, str]:
    """Container liveness endpoint."""
    return {
        "status": "ok",
        "service": "triad-backend",
        "version": settings.app_version,
    }


@router.get("/ready")
async def readiness_check(
    settings: Annotated[Settings, Depends(get_settings)],
    service: Annotated[PlanningService, Depends(get_planning_service)],
) -> JSONResponse:
    """Readiness probe verifying Gemini key presence without disclosing credential details."""
    ready = service.is_ready() or settings.environment == "test"
    payload = {
        "status": "ready" if ready else "degraded",
        "gemini_configured": service.is_ready(),
        "model": settings.gemini_model,
    }
    return JSONResponse(
        content=payload,
        status_code=status.HTTP_200_OK if ready else status.HTTP_503_SERVICE_UNAVAILABLE,
    )


@router.post("/plans", response_model=EventPlanResponse)
async def create_event_plan(
    brief: EventBriefRequest,
    service: Annotated[PlanningService, Depends(get_planning_service)],
) -> EventPlanResponse:
    """Synchronous plan generation running all three agents and deterministic validation."""
    try:
        return await service.generate_plan(brief)
    except ConcurrencyLimitError as exc:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(exc),
        ) from exc
    except AgentConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except AgentTimeoutError as exc:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail=str(exc),
        ) from exc
    except AgentExecutionError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc


@router.post("/plans/stream")
async def stream_event_plan(
    brief: EventBriefRequest,
    request: Request,
    service: Annotated[PlanningService, Depends(get_planning_service)],
) -> StreamingResponse:
    """Stream real-time three-agent orchestration progress via POST-initiated SSE."""

    async def event_generator() -> AsyncGenerator[str, None]:
        try:
            async for payload in service.stream_plan(brief):
                if await request.is_disconnected():
                    break
                serialized = json.dumps(payload.model_dump(mode="json"))
                yield f"event: {payload.event}\ndata: {serialized}\n\n"
        except ConcurrencyLimitError as exc:
            err_payload = {
                "event": "run.failed",
                "run_id": "run-rejected",
                "state": "FAILED",
                "cycle": 0,
                "agent": None,
                "summary": str(exc),
                "data": None,
            }
            yield f"event: run.failed\ndata: {json.dumps(err_payload)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
