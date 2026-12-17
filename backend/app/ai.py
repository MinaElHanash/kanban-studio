import json
import os
from pathlib import Path
from typing import Any

import httpx
from dotenv import load_dotenv
from pydantic import BaseModel, ValidationError

from app.models import AIChatOutput, BoardData, Card, ChatMessage, Column

OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"
OPENROUTER_MODEL = "nvidia/nemotron-3.5-super-vl:free"
OPENROUTER_FALLBACK_MODELS = (
    "z-ai/glm-5.3:free",
    "liquid/lfm-3-1.7b:free",
)
RETRYABLE_STATUS_CODES = {429, 502, 503, 504}
DEFAULT_TIMEOUT_SECONDS = 60.0

PROJECT_ROOT = Path(__file__).resolve().parents[2]

KANBAN_CHAT_RESPONSE_FORMAT: dict[str, Any] = {
    "type": "json_schema",
    "json_schema": {
        "name": "kanban_chat_output",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "reply": {
                    "type": "string",
                    "description": "Concise plain-text reply to the user with no emojis.",
                },
                "updated_board": {
                    "anyOf": [
                        {
                            "type": "object",
                            "properties": {
                                "columns": {
                                    "type": "array",
                                    "items": {
                                        "type": "object",
                                        "properties": {
                                            "id": {"type": "string"},
                                            "title": {"type": "string"},
                                            "cardIds": {
                                                "type": "array",
                                                "items": {"type": "string"},
                                            },
                                        },
                                        "required": ["id", "title", "cardIds"],
                                        "additionalProperties": False,
                                    },
                                },
                                "cards": {
                                    "type": "array",
                                    "items": {
                                        "type": "object",
                                        "properties": {
                                            "id": {"type": "string"},
                                            "title": {"type": "string"},
                                            "details": {"type": "string"},
                                        },
                                        "required": ["id", "title", "details"],
                                        "additionalProperties": False,
                                    },
                                },
                            },
                            "required": ["columns", "cards"],
                            "additionalProperties": False,
                        },
                        {"type": "null"},
                    ]
                },
            },
            "required": ["reply", "updated_board"],
            "additionalProperties": False,
        },
    },
}


class OpenRouterError(RuntimeError):
    """Raised when an OpenRouter API request fails or returns an invalid payload."""


class _RawUpdatedBoard(BaseModel):
    columns: list[Column]
    cards: list[Card] | dict[str, Card]


class _RawAIChatOutput(BaseModel):
    reply: str
    updated_board: _RawUpdatedBoard | None = None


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


def _candidate_models(model: str | None) -> list[str]:
    if model:
        return [model]
    env_model = os.environ.get("OPENROUTER_MODEL", "").strip()
    if env_model:
        return [env_model]
    return [OPENROUTER_MODEL, *OPENROUTER_FALLBACK_MODELS]


def _post_openrouter(
    headers: dict[str, str],
    body: dict[str, Any],
    *,
    timeout: float,
    client: httpx.Client | None,
) -> dict[str, Any]:
    if client is not None:
        response = client.post(OPENROUTER_API_URL, headers=headers, json=body)
    else:
        with httpx.Client(timeout=timeout) as http_client:
            response = http_client.post(OPENROUTER_API_URL, headers=headers, json=body)
    response.raise_for_status()
    return response.json()


def call_openrouter(
    messages: list[dict[str, str]],
    *,
    model: str | None = None,
    response_format: dict[str, Any] | None = None,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
    client: httpx.Client | None = None,
) -> str:
    api_key = get_openrouter_api_key()
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    last_error: OpenRouterError | None = None
    for candidate_model in _candidate_models(model):
        body: dict[str, Any] = {
            "model": candidate_model,
            "messages": messages,
        }
        if response_format is not None:
            body["response_format"] = response_format

        for attempt in range(2):
            try:
                data = _post_openrouter(headers, body, timeout=timeout, client=client)
                return _extract_content(data)
            except httpx.HTTPStatusError as exc:
                detail = exc.response.text[:300]
                err = OpenRouterError(
                    f"OpenRouter returned HTTP {exc.response.status_code}: {detail}"
                )
                if exc.response.status_code in RETRYABLE_STATUS_CODES:
                    last_error = err
                    break  # Try next fallback model immediately on 429/5xx
                raise err from exc
            except httpx.TransportError as exc:
                last_error = OpenRouterError(f"OpenRouter request failed: {exc}")
                if attempt == 0:
                    continue  # Retry once on fresh connection for transient SSL/EOF drops
            except (httpx.HTTPError, ValueError) as exc:
                raise OpenRouterError(f"OpenRouter request failed: {exc}") from exc

    assert last_error is not None
    raise last_error


def ask_text(prompt: str, *, client: httpx.Client | None = None) -> str:
    return call_openrouter([{"role": "user", "content": prompt}], client=client)


def _board_for_prompt(board: BoardData) -> str:
    prompt_payload = {
        "columns": [col.model_dump() for col in board.columns],
        "cards": [card.model_dump() for card in board.cards.values()],
    }
    return json.dumps(prompt_payload, indent=2)


def build_kanban_messages(
    board: BoardData,
    message: str,
    history: list[ChatMessage],
) -> list[dict[str, str]]:
    system_prompt = (
        "You are a concise project management assistant for a Kanban board.\n"
        "Respond strictly with JSON matching the provided schema: "
        '{"reply": string, "updated_board": {"columns": [...], "cards": [...]} | null}.\n'
        "Rules:\n"
        "1. If the user is only asking a question or seeking advice without requesting board changes, "
        'set "updated_board" to null and answer clearly in "reply".\n'
        "2. If the user asks to create, edit, move, or delete one or more cards, or rename columns, "
        'return the complete updated board in "updated_board" preserving all unchanged columns and cards.\n'
        "3. Keep the exact same column IDs in the exact same order (columns may be renamed, never added or removed).\n"
        "4. Every card ID in columns[].cardIds must exist in cards, and every card in cards must appear in exactly one column.\n"
        "5. For new cards, assign a unique id (e.g., card-9, card-10) and non-empty title.\n"
        "6. Keep replies concise and plain text. Never use emojis.\n\n"
        f"Current Kanban board JSON:\n{_board_for_prompt(board)}"
    )

    messages: list[dict[str, str]] = [{"role": "system", "content": system_prompt}]
    for item in history:
        messages.append({"role": item.role, "content": item.content})
    messages.append({"role": "user", "content": message})
    return messages


def parse_ai_chat_output(raw_content: str, current_board: BoardData) -> AIChatOutput:
    try:
        parsed_json = json.loads(raw_content)
        raw_output = _RawAIChatOutput.model_validate(parsed_json)
    except (ValueError, ValidationError) as exc:
        raise OpenRouterError(f"AI returned invalid structured output: {exc}") from exc

    updated_board: BoardData | None = None
    if raw_output.updated_board is not None:
        raw_cards = raw_output.updated_board.cards
        if isinstance(raw_cards, list):
            cards_dict: dict[str, Card] = {}
            for card in raw_cards:
                if card.id in cards_dict:
                    raise OpenRouterError(
                        f"AI returned duplicate card id '{card.id}' in updated_board."
                    )
                cards_dict[card.id] = card
        else:
            cards_dict = raw_cards

        try:
            updated_board = BoardData(
                columns=raw_output.updated_board.columns,
                cards=cards_dict,
            )
        except ValidationError as exc:
            raise OpenRouterError(f"AI returned invalid board state: {exc}") from exc

        expected_col_ids = [col.id for col in current_board.columns]
        actual_col_ids = [col.id for col in updated_board.columns]
        if actual_col_ids != expected_col_ids:
            raise OpenRouterError(
                "AI attempted to add, remove, or reorder fixed board columns."
            )

    try:
        return AIChatOutput(reply=raw_output.reply, updated_board=updated_board)
    except ValidationError as exc:
        raise OpenRouterError(f"AI returned invalid reply: {exc}") from exc


def chat_with_board(
    board: BoardData,
    message: str,
    history: list[ChatMessage] | None = None,
    *,
    client: httpx.Client | None = None,
) -> AIChatOutput:
    messages = build_kanban_messages(board, message, history or [])
    raw_content = call_openrouter(
        messages,
        response_format=KANBAN_CHAT_RESPONSE_FORMAT,
        client=client,
    )
    return parse_ai_chat_output(raw_content, board)
