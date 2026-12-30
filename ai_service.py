import os
import time
from functools import lru_cache
from typing import TypeVar

from dotenv import load_dotenv
from pydantic import BaseModel


load_dotenv()

SchemaT = TypeVar("SchemaT", bound=BaseModel)


def ai_is_configured() -> bool:
    key = os.getenv("GEMINI_API_KEY", "").strip()
    return bool(key and "PASTE_" not in key and "your_" not in key.lower())


def planning_model() -> str:
    return os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()


def fast_model() -> str:
    return os.getenv("GEMINI_FAST_MODEL", "gemini-2.5-flash").strip()


@lru_cache(maxsize=1)
def _client():
    if not ai_is_configured():
        raise RuntimeError("GEMINI_API_KEY is not configured")
    from google import genai

    return genai.Client(api_key=os.getenv("GEMINI_API_KEY"))


TRANSIENT_MARKERS = (
    "deadline_exceeded",
    "unavailable",
    "resource_exhausted",
    "internal",
    "429",
    "500",
    "503",
    "504",
)


def _is_transient(error: Exception) -> bool:
    text = str(error).lower()
    return any(marker in text for marker in TRANSIENT_MARKERS)


def generate_structured(
    schema: type[SchemaT],
    prompt: str,
    *,
    system_instruction: str,
    model: str | None = None,
    temperature: float = 0.2,
    thinking_level: str | None = "LOW",
    max_output_tokens: int = 8192,
    attempts: int = 3,
) -> SchemaT:
    from google.genai import types

    selected_model = model or planning_model()
    thinking_config = (
        types.ThinkingConfig(thinking_level=thinking_level)
        if thinking_level and selected_model.startswith("gemini-3")
        else None
    )
    last_error: Exception | None = None
    for attempt in range(attempts):
        try:
            response = _client().models.generate_content(
                model=selected_model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    response_mime_type="application/json",
                    response_schema=schema,
                    temperature=temperature,
                    max_output_tokens=max_output_tokens,
                    thinking_config=thinking_config,
                    http_options=types.HttpOptions(timeout=45000),
                ),
            )
            if response.parsed is None:
                raise RuntimeError("Gemini returned no structured result")
            return response.parsed
        except Exception as error:
            last_error = error
            # Only transient server-side faults are worth repeating; a bad
            # schema or a rejected prompt will fail identically every time.
            if attempt == attempts - 1 or not _is_transient(error):
                raise
            time.sleep(0.6 * (2 ** attempt))
    raise last_error if last_error else RuntimeError("Gemini call failed")


def generate_text(
    prompt: str,
    *,
    system_instruction: str,
    model: str | None = None,
    temperature: float = 0.5,
) -> str:
    from google.genai import types

    selected_model = model or fast_model()
    errors = []
    for candidate_model in dict.fromkeys([selected_model, fast_model(), planning_model()]):
        thinking_config = (
            types.ThinkingConfig(thinking_level="MINIMAL")
            if candidate_model.startswith("gemini-3")
            else None
        )
        try:
            response = _client().models.generate_content(
                model=candidate_model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=temperature,
                    max_output_tokens=1200,
                    thinking_config=thinking_config,
                    http_options=types.HttpOptions(timeout=30000),
                ),
            )
            if response.text:
                return response.text.strip()
            errors.append(f"{candidate_model}: empty response")
        except Exception as error:
            errors.append(f"{candidate_model}: {error}")
    raise RuntimeError("; ".join(errors))
