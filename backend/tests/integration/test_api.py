import json
from pathlib import Path

from app.core.config import Settings
from app.infrastructure.gemini_client import (
    AgentConfigurationError,
    AgentExecutionError,
    AgentTimeoutError,
)
from app.main import create_app
from fastapi.testclient import TestClient

from tests.agent.test_agents_and_orchestrator import ScriptedModelClient
from tests.fixtures.sample_plans import (
    default_future_event_date,
    make_approved_review,
    make_mastermind_plan,
    make_valid_workhorse_draft,
)


def _test_settings() -> Settings:
    return Settings(
        environment="test",
        gemini_api_key="test-placeholder-never-used-real",
        gemini_model="gemini-3.6-flash",
    )


def test_health_and_readiness_and_security_headers() -> None:
    client = ScriptedModelClient([])
    app = create_app(settings=_test_settings(), model_client=client)
    with TestClient(app) as http:
        res_health = http.get("/api/v1/health")
        assert res_health.status_code == 200
        assert res_health.json()["status"] == "ok"
        assert res_health.headers["X-Content-Type-Options"] == "nosniff"
        assert res_health.headers["X-Frame-Options"] == "DENY"

        res_healthz = http.get("/healthz")
        assert res_healthz.status_code == 200
        assert res_healthz.json()["status"] == "ok"

        res_ready = http.get("/api/v1/ready")
        assert res_ready.status_code == 200
        assert http.get("/readyz").status_code == 200
        body = res_ready.json()
        assert body["status"] == "ready"
        assert "test-placeholder-never-used-real" not in res_ready.text

        oversized = http.post(
            "/api/v1/plans",
            content="x" * 40000,
            headers={"Content-Type": "application/json"},
        )
        assert oversized.status_code == 413


def test_synchronous_plan_endpoint_and_validation_error() -> None:
    model_client = ScriptedModelClient(
        [
            make_mastermind_plan(),
            make_valid_workhorse_draft(),
            make_approved_review(),
        ]
    )
    app = create_app(settings=_test_settings(), model_client=model_client)
    future_date = default_future_event_date().isoformat()
    with TestClient(app) as http:
        bad = http.post(
            "/api/v1/plans",
            json={
                "event_type": "",
                "event_date": future_date,
                "total_budget_inr": 500000,
                "guest_count": 150,
            },
        )
        assert bad.status_code == 422

        res = http.post(
            "/api/v1/plans",
            json={
                "event_type": "Annual Product Summit",
                "event_date": future_date,
                "total_budget_inr": 500000,
                "guest_count": 150,
            },
        )
        assert res.status_code == 200
        data = res.json()
        assert data["state"] == "APPROVED"
        assert data["budget"]["total_allocated_paise"] == 50000000


def test_streaming_sse_endpoint_emits_real_events() -> None:
    model_client = ScriptedModelClient(
        [
            make_mastermind_plan(),
            make_valid_workhorse_draft(),
            make_approved_review(),
        ]
    )
    app = create_app(settings=_test_settings(), model_client=model_client)
    future_date = default_future_event_date().isoformat()
    with TestClient(app) as http:
        res = http.post(
            "/api/v1/plans/stream",
            json={
                "event_type": "Annual Product Summit",
                "event_date": future_date,
                "total_budget_inr": 500000,
                "guest_count": 150,
            },
        )
        assert res.status_code == 200
        assert res.headers["content-type"].startswith("text/event-stream")

        event_names: list[str] = []
        completed_payload: dict[str, object] | None = None
        for line in res.text.splitlines():
            if line.startswith("event: "):
                event_names.append(line.removeprefix("event: ").strip())
            elif line.startswith("data: "):
                parsed = json.loads(line.removeprefix("data: "))
                if parsed["event"] == "plan.completed":
                    completed_payload = parsed

        assert event_names[0] == "run.started"
        assert "validation.completed" in event_names
        assert "review.completed" in event_names
        assert event_names[-1] == "plan.completed"
        assert completed_payload is not None


def test_plan_endpoint_maps_agent_failure_to_502() -> None:
    model_client = ScriptedModelClient([AgentExecutionError("Upstream malformed payload")])
    app = create_app(settings=_test_settings(), model_client=model_client)
    future_date = default_future_event_date().isoformat()
    with TestClient(app) as http:
        res = http.post(
            "/api/v1/plans",
            json={
                "event_type": "Summit",
                "event_date": future_date,
                "total_budget_inr": 100000,
                "guest_count": 50,
            },
        )
        assert res.status_code == 502


def test_readiness_degraded_and_status_mappings(tmp_path: Path) -> None:
    static_dir = tmp_path / "static"
    assets_dir = static_dir / "assets"
    assets_dir.mkdir(parents=True)
    (static_dir / "index.html").write_text("<html><body>TRIAD</body></html>", encoding="utf-8")
    (assets_dir / "app.js").write_text("console.log('triad');", encoding="utf-8")

    prod_settings = Settings(
        environment="production",
        gemini_api_key="YOUR_GEMINI_API_KEY_HERE",
        gemini_model="gemini-3.6-flash",
    )
    assert prod_settings.cors_origins_list() == []
    app_unconfigured = create_app(
        settings=prod_settings,
        model_client=ScriptedModelClient([AgentConfigurationError("Missing key")]),
        static_dir=static_dir,
    )
    future_date = default_future_event_date().isoformat()
    payload = {
        "event_type": "Summit",
        "event_date": future_date,
        "total_budget_inr": 100000,
        "guest_count": 50,
    }
    with TestClient(app_unconfigured) as http:
        assert http.get("/api/v1/ready").status_code == 503
        assert http.get("/readyz").status_code == 503
        assert http.get("/healthz").status_code == 200
        assert http.post("/api/v1/plans", json=payload).status_code == 503
        assert http.get("/").text == "<html><body>TRIAD</body></html>"
        assert "triad" in http.get("/assets/app.js").text
        # Path outside static root falls back to index.html
        assert http.get("/unknown/route").text == "<html><body>TRIAD</body></html>"

    app_timeout = create_app(
        settings=_test_settings(),
        model_client=ScriptedModelClient([AgentTimeoutError("Timed out")]),
    )
    with TestClient(app_timeout) as http:
        assert http.post("/api/v1/plans", json=payload).status_code == 504

    app_busy = create_app(
        settings=_test_settings(),
        model_client=ScriptedModelClient([]),
    )
    app_busy.state.planning_service._semaphore._value = 0
    with TestClient(app_busy) as http:
        assert http.post("/api/v1/plans", json=payload).status_code == 429
        stream_res = http.post("/api/v1/plans/stream", json=payload)
        assert stream_res.status_code == 200
        assert "run.failed" in stream_res.text
