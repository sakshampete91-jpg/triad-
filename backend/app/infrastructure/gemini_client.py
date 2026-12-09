import asyncio
from typing import Protocol, TypeVar

from google import genai
from google.genai import types
from google.genai.errors import APIError
from pydantic import BaseModel, ValidationError

from app.core.config import Settings
from app.core.logging import get_logger

T = TypeVar("T", bound=BaseModel)
logger = get_logger(__name__)


class AgentConfigurationError(RuntimeError):
    """Raised when Gemini API credentials or client configuration are missing."""


class AgentTimeoutError(TimeoutError):
    """Raised when an AI agent call exceeds its configured timeout."""


class AgentExecutionError(RuntimeError):
    """Raised when an AI agent fails or returns malformed/unusable structured output."""


class StructuredModelClient(Protocol):
    """Protocol for dependency-injected structured Gemini model execution."""

    async def generate_structured(
        self,
        *,
        system_instruction: str,
        user_prompt: str,
        response_schema: type[T],
        temperature: float,
        timeout_seconds: float,
    ) -> T: ...


class GeminiStructuredClient:
    """Official Google Gen AI SDK adapter enforcing structured Pydantic outputs and timeouts."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client: genai.Client | None = None

    def _get_client(self) -> genai.Client:
        if not self._settings.has_gemini_key():
            raise AgentConfigurationError(
                "GEMINI_API_KEY is not configured. Set a key in .env or Secret Manager."
            )
        if self._client is None:
            self._client = genai.Client(api_key=self._settings.gemini_api_key.strip())
        return self._client

    async def _invoke_once(
        self,
        *,
        client: genai.Client,
        system_instruction: str,
        user_prompt: str,
        response_schema: type[T],
        temperature: float,
        timeout_seconds: float,
    ) -> T:
        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_mime_type="application/json",
            response_schema=response_schema,
            temperature=temperature,
            max_output_tokens=8192,
        )
        response = await asyncio.wait_for(
            client.aio.models.generate_content(
                model=self._settings.gemini_model,
                contents=user_prompt,
                config=config,
            ),
            timeout=timeout_seconds,
        )
        parsed = getattr(response, "parsed", None)
        if isinstance(parsed, response_schema):
            return parsed

        raw_text = (getattr(response, "text", None) or "").strip()
        if not raw_text:
            raise AgentExecutionError("Model returned an empty structured response.")
        return response_schema.model_validate_json(raw_text)

    async def generate_structured(
        self,
        *,
        system_instruction: str,
        user_prompt: str,
        response_schema: type[T],
        temperature: float,
        timeout_seconds: float,
    ) -> T:
        """Execute a schema-constrained Gemini generation call with bounded transient retry."""
        client = self._get_client()
        max_attempts = 1 + self._settings.gemini_max_retries

        for attempt in range(1, max_attempts + 1):
            try:
                return await self._invoke_once(
                    client=client,
                    system_instruction=system_instruction,
                    user_prompt=user_prompt,
                    response_schema=response_schema,
                    temperature=temperature,
                    timeout_seconds=timeout_seconds,
                )
            except TimeoutError as exc:
                logger.warning("Gemini timeout on attempt %d/%d", attempt, max_attempts)
                if attempt >= max_attempts:
                    raise AgentTimeoutError(
                        f"Agent model call exceeded {timeout_seconds:.1f}s timeout."
                    ) from exc
            except ValidationError as exc:
                logger.warning("Gemini schema validation mismatch on attempt %d", attempt)
                raise AgentExecutionError("Model output failed strict schema validation.") from exc
            except APIError as exc:
                code = getattr(exc, "code", "unknown")
                status_text = getattr(exc, "status", "ERROR")
                logger.warning(
                    "Gemini API error (%s/%s) on attempt %d/%d",
                    code,
                    status_text,
                    attempt,
                    max_attempts,
                )
                if attempt >= max_attempts:
                    raise AgentExecutionError(
                        f"Gemini service rejected request (status {code}: {status_text})."
                    ) from exc
            except AgentExecutionError:
                raise
            except Exception as exc:
                logger.warning("Unexpected Gemini client exception on attempt %d", attempt)
                if attempt >= max_attempts:
                    raise AgentExecutionError(
                        "Unexpected failure communicating with Gemini API."
                    ) from exc

            await asyncio.sleep(0.4 * attempt)

        raise AgentExecutionError("Agent call failed.")
