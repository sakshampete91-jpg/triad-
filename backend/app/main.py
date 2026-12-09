from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.base import RequestResponseEndpoint

from app.api.v1.router import (
    get_planning_service,
    health_check,
    readiness_check,
)
from app.api.v1.router import (
    router as api_v1_router,
)
from app.core.config import Settings, get_settings
from app.core.logging import configure_logging, get_logger
from app.infrastructure.gemini_client import StructuredModelClient
from app.services.planning_service import PlanningService

logger = get_logger(__name__)


def create_app(
    *,
    settings: Settings | None = None,
    model_client: StructuredModelClient | None = None,
    static_dir: Path | None = None,
) -> FastAPI:
    """Create and configure the TRIAD FastAPI application."""
    cfg = settings or get_settings()
    configure_logging(cfg.log_level)

    app = FastAPI(
        title=cfg.app_name,
        version=cfg.app_version,
        description="Three-agent AI Event Planning Command Center API.",
    )
    app.state.planning_service = PlanningService(cfg, model_client=model_client)
    logger.info(
        "TRIAD backend starting (env=%s, version=%s, model=%s)",
        cfg.environment,
        cfg.app_version,
        cfg.gemini_model,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins_list(),
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type"],
    )

    @app.middleware("http")
    async def enforce_request_size_and_security_headers(
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:
        content_length = request.headers.get("content-length")
        if (
            content_length
            and content_length.isdigit()
            and int(content_length) > cfg.max_request_bytes
        ):
            return JSONResponse(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                content={"detail": "Request payload exceeds allowed size limit."},
            )

        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Permissions-Policy",
            "camera=(), microphone=(), geolocation=()",
        )
        if not request.url.path.startswith("/docs"):
            response.headers.setdefault(
                "Content-Security-Policy",
                "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data:; font-src 'self' data:; connect-src 'self'; "
                "object-src 'none'; base-uri 'self'; form-action 'none'; frame-ancestors 'none';",
            )
        return response

    @app.get("/healthz", tags=["health"])
    async def root_healthz(
        settings_dep: Annotated[Settings, Depends(get_settings)],
    ) -> dict[str, str]:
        """Container liveness probe endpoint."""
        return await health_check(settings=settings_dep)

    @app.get("/readyz", tags=["health"])
    async def root_readyz(
        settings_dep: Annotated[Settings, Depends(get_settings)],
        service_dep: Annotated[PlanningService, Depends(get_planning_service)],
    ) -> JSONResponse:
        """Container readiness probe endpoint."""
        return await readiness_check(settings=settings_dep, service=service_dep)

    app.include_router(api_v1_router)

    resolved_static = static_dir or Path("/app/static")
    if resolved_static.is_dir():
        assets_dir = resolved_static / "assets"
        if assets_dir.is_dir():
            app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

        @app.get("/{full_path:path}", include_in_schema=False)
        async def serve_spa(full_path: str) -> FileResponse:
            candidate = (resolved_static / full_path).resolve()
            if full_path and candidate.is_file() and resolved_static.resolve() in candidate.parents:
                return FileResponse(candidate)
            return FileResponse(resolved_static / "index.html")

    return app


app = create_app()
