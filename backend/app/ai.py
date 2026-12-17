import os
from pathlib import Path
from typing import Any

import httpx
from dotenv import load_dotenv

OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"
OPENROUTER_MODEL = "z-ai/glm-5.3:free"
DEFAULT_TIMEOUT_SECONDS = 60.0

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class OpenRouterError(RuntimeError):
    """Raised when an OpenRouter API request fails or returns an invalid payload."""


def get_openrouter_model() -> str:
    return os.environ.get("OPENROUTER_MODEL", "").strip() or OPENROUTER_MODEL


def get_openrouter_api_key() -> str:
    api_key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not api_key:
        load_dotenv(PROJECT_ROOT / ".env")
        api_key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not api_key:
        raise OpenRouterError("OPENROUTER_API_KEY is not configured.")
    return api_key


def _extract_content(payload: dict[str, Any]) -> str:
    try:
        message = payload["choices"][0]["message"]
        content = message.get("content")
    except (KeyError, IndexError, TypeError) as exc:
        raise OpenRouterError(f"Unexpected OpenRouter response shape: {payload}") from exc

    if isinstance(content, str) and content.strip():
        return content.strip()
    if isinstance(content, list):
        parts = [
            part.get("text", "")
            for part in content
            if isinstance(part, dict) and isinstance(part.get("text"), str)
        ]
        joined = "".join(parts).strip()
        if joined:
            return joined

    raise OpenRouterError("OpenRouter returned an empty response.")


def call_openrouter(
    messages: list[dict[str, str]],
    *,
    model: str | None = None,
    response_format: dict[str, Any] | None = None,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
    client: httpx.Client | None = None,
) -> str:
    api_key = get_openrouter_api_key()
    selected_model = model or get_openrouter_model()
    body: dict[str, Any] = {
        "model": selected_model,
        "messages": messages,
    }
    if response_format is not None:
        body["response_format"] = response_format

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    try:
        if client is not None:
            response = client.post(OPENROUTER_API_URL, headers=headers, json=body)
        else:
            with httpx.Client(timeout=timeout) as http_client:
                response = http_client.post(OPENROUTER_API_URL, headers=headers, json=body)
        response.raise_for_status()
        data = response.json()
    except httpx.HTTPStatusError as exc:
        detail = exc.response.text[:300]
        raise OpenRouterError(
            f"OpenRouter returned HTTP {exc.response.status_code}: {detail}"
        ) from exc
    except (httpx.HTTPError, ValueError) as exc:
        raise OpenRouterError(f"OpenRouter request failed: {exc}") from exc

    return _extract_content(data)


def ask_text(prompt: str, *, client: httpx.Client | None = None) -> str:
    return call_openrouter([{"role": "user", "content": prompt}], client=client)
