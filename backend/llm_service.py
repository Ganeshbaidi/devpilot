"""The only file that talks to the AI. The rest of the app calls ask_for_json."""

import logging
import os

from google import genai
from google.genai import types
from pydantic import BaseModel, ValidationError

from limits import ai_limiter

# Tried in order. If one is busy or gives a bad answer, we use the next one.
MODELS = ["gemini-3.5-flash-lite", "gemini-4-hydrogen"]
TIMEOUT_MS = 20_000


logger = logging.getLogger(__name__)


class LLMServiceError(Exception):
    """Raised when the AI can't be reached or gives an unusable answer."""

    def __init__(self, status_code: int, message: str):
        super().__init__(message)
        self.status_code = status_code
        self.message = message


def _create_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise LLMServiceError(503, "The AI is not set up. Add GEMINI_API_KEY to .env.")
    return genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(timeout=TIMEOUT_MS),
    )


def _to_service_error(exc: Exception) -> LLMServiceError:
    """Turn an SDK error into a message that is safe to show the user."""
    status = getattr(exc, "status_code", None)
    if status == 429:
        return LLMServiceError(429, "The AI's usage limit is reached. Try again later.")
    if status in {400, 401, 403, 404}:
        return LLMServiceError(
            502, "The AI rejected the request. Check the API key and model name."
        )
    return LLMServiceError(502, "The AI is busy or not responding. Try again later.")


# ModelT means: whichever Pydantic model you pass in is the type you get back.
async def ask_for_json[ModelT: BaseModel](
    instructions: str,
    prompt: str,
    schema: type[ModelT],
    client: genai.Client | None = None,
) -> ModelT:
    """Ask the AI a question and return its answer as a checked Pydantic object."""
    active_client = client or _create_client()
    last_error = None

    for model in MODELS:
        if not ai_limiter.allow("all visitors"):
            raise LLMServiceError(
                429, "DevPilot has used its AI limit for today. Try again tomorrow."
            )
        try:
            interaction = await active_client.aio.interactions.create(
                model=model,
                system_instruction=instructions,
                input=prompt,
                response_format={
                    "type": "text",
                    "mime_type": "application/json",
                    "schema": schema.model_json_schema(),
                },
                store=False,
            )
            return schema.model_validate_json(interaction.output_text or "")
        except ValidationError:
            last_error = LLMServiceError(
                502, "The AI gave an answer in the wrong format. Try again."
            )
        except Exception as exc:
            last_error = _to_service_error(exc)
            logger.warning("%s failed: %s", model, type(exc).__name__)

    raise last_error
