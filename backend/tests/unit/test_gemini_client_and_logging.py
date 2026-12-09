import asyncio
import logging
from types import SimpleNamespace

import pytest
from app.core.config import Settings
from app.core.logging import SecretRedactingFilter
from app.infrastructure.gemini_client import (
    AgentConfigurationError,
    AgentExecutionError,
    AgentTimeoutError,
    GeminiStructuredClient,
)
from app.schemas.planning import MastermindPlan
from google.genai.errors import APIError

from tests.fixtures.sample_plans import make_mastermind_plan


def test_secret_redacting_filter_scrubs_api_keys() -> None:
    flt = SecretRedactingFilter()
    synthetic_key = "".join(["AIza", "SyDummyTestFixture012345678901234"])
    record = logging.LogRecord(
        name="triad",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg=f"Failed using key GEMINI_API_KEY={synthetic_key}",
        args=(),
        exc_info=None,
    )
    assert flt.filter(record) is True
    assert "AIzaSy" not in record.getMessage()
    assert "[REDACTED_SECRET]" in record.getMessage()


async def test_gemini_client_rejects_missing_api_key() -> None:
    settings = Settings(environment="test", gemini_api_key="YOUR_GEMINI_API_KEY_HERE")
    client = GeminiStructuredClient(settings)
    with pytest.raises(AgentConfigurationError):
        await client.generate_structured(
            system_instruction="sys",
            user_prompt="usr",
            response_schema=MastermindPlan,
            temperature=0.2,
            timeout_seconds=5.0,
        )


async def test_gemini_client_handles_valid_empty_malformed_and_timeout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = Settings(
        environment="test",
        gemini_api_key="test-key-value",
        gemini_max_retries=0,
    )
    expected = make_mastermind_plan()

    class FakeModels:
        def __init__(self, behavior: str) -> None:
            self._behavior = behavior

        async def generate_content(self, **_kwargs: object) -> object:
            if self._behavior == "valid":
                return SimpleNamespace(parsed=expected, text="")
            if self._behavior == "empty":
                return SimpleNamespace(parsed=None, text="   ")
            if self._behavior == "malformed":
                return SimpleNamespace(parsed=None, text="{bad json")
            await asyncio.sleep(0.2)
            return SimpleNamespace(parsed=expected, text="")

    client = GeminiStructuredClient(settings)

    monkeypatch.setattr(
        client, "_client", SimpleNamespace(aio=SimpleNamespace(models=FakeModels("valid")))
    )
    res = await client.generate_structured(
        system_instruction="s",
        user_prompt="u",
        response_schema=MastermindPlan,
        temperature=0.1,
        timeout_seconds=2.0,
    )
    assert res == expected

    monkeypatch.setattr(
        client, "_client", SimpleNamespace(aio=SimpleNamespace(models=FakeModels("empty")))
    )
    with pytest.raises(AgentExecutionError):
        await client.generate_structured(
            system_instruction="s",
            user_prompt="u",
            response_schema=MastermindPlan,
            temperature=0.1,
            timeout_seconds=2.0,
        )

    monkeypatch.setattr(
        client, "_client", SimpleNamespace(aio=SimpleNamespace(models=FakeModels("malformed")))
    )
    with pytest.raises(AgentExecutionError):
        await client.generate_structured(
            system_instruction="s",
            user_prompt="u",
            response_schema=MastermindPlan,
            temperature=0.1,
            timeout_seconds=2.0,
        )

    monkeypatch.setattr(
        client, "_client", SimpleNamespace(aio=SimpleNamespace(models=FakeModels("slow")))
    )
    with pytest.raises(AgentTimeoutError):
        await client.generate_structured(
            system_instruction="s",
            user_prompt="u",
            response_schema=MastermindPlan,
            temperature=0.1,
            timeout_seconds=0.05,
        )

    class ErrorModels:
        def __init__(self, exc: Exception) -> None:
            self._exc = exc

        async def generate_content(self, **_kwargs: object) -> object:
            raise self._exc

    monkeypatch.setattr(
        client,
        "_client",
        SimpleNamespace(
            aio=SimpleNamespace(
                models=ErrorModels(APIError(400, {"error": {"status": "INVALID_ARGUMENT"}}, None))
            )
        ),
    )
    with pytest.raises(AgentExecutionError, match="400"):
        await client.generate_structured(
            system_instruction="s",
            user_prompt="u",
            response_schema=MastermindPlan,
            temperature=0.1,
            timeout_seconds=2.0,
        )

    monkeypatch.setattr(
        client,
        "_client",
        SimpleNamespace(aio=SimpleNamespace(models=ErrorModels(RuntimeError("network drop")))),
    )
    with pytest.raises(AgentExecutionError, match="Unexpected"):
        await client.generate_structured(
            system_instruction="s",
            user_prompt="u",
            response_schema=MastermindPlan,
            temperature=0.1,
            timeout_seconds=2.0,
        )
