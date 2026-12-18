import copy
import json
import os
import re
from pathlib import Path
from typing import Any

import httpx
from dotenv import load_dotenv
from pydantic import BaseModel, Field, ValidationError

from app.models import AIChatOutput, BoardData, BoardOperation, Card, ChatMessage, Column

OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"
OPENROUTER_MODEL = "nvidia/nemotron-3.5-super-vl:free"
OPENROUTER_FALLBACK_MODELS = ("z-ai/glm-5.3:free",)
RETRYABLE_STATUS_CODES = {429, 502, 503, 504}
DEFAULT_TIMEOUT_SECONDS = 60.0

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

_NULLABLE_STRING: dict[str, Any] = {"anyOf": [{"type": "string"}, {"type": "null"}]}

KANBAN_CHAT_RESPONSE_FORMAT: dict[str, Any] = {
    "type": "json_schema",
    "json_schema": {
        "name": "kanban_operations_output",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "reply": {
                    "type": "string",
                    "description": "Concise plain-text reply to the user with no emojis.",
                },
                "operations": {
                    "type": "array",
                    "description": "Ordered list of board operations to apply. Empty array if no edits were requested.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "op": {
                                "type": "string",
                                "enum": [
                                    "create_card",
                                    "edit_card",
                                    "move_card",
                                    "delete_card",
                                    "rename_column",
                                ],
                            },
                            "column_id": _NULLABLE_STRING,
                            "card_id": _NULLABLE_STRING,
                            "title": _NULLABLE_STRING,
                            "details": _NULLABLE_STRING,
                            "target_column_id": _NULLABLE_STRING,
                            "position": {
                                "anyOf": [
                                    {"type": "string", "enum": ["top", "bottom"]},
                                    {"type": "null"},
                                ]
                            },
                        },
                        "required": [
                            "op",
                            "column_id",
                            "card_id",
                            "title",
                            "details",
                            "target_column_id",
                            "position",
                        ],
                        "additionalProperties": False,
                    },
                },
            },
            "required": ["reply", "operations"],
            "additionalProperties": False,
        },
    },
}


class OpenRouterError(RuntimeError):
    """Raised when an OpenRouter API request fails or returns an invalid payload."""


class BoardOperationError(ValueError):
    """Raised when an AI-requested board operation cannot be applied cleanly."""


class _RawAIOperationsOutput(BaseModel):
    reply: str
    operations: list[BoardOperation] = Field(default_factory=list)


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
        raise OpenRouterError("OpenRouter returned an unexpected response format.") from exc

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
                    break
                raise err from exc
            except httpx.TransportError as exc:
                last_error = OpenRouterError(f"OpenRouter connection error: {exc}")
                if attempt == 0:
                    continue
            except (httpx.HTTPError, ValueError) as exc:
                raise OpenRouterError(f"OpenRouter request failed: {exc}") from exc

    assert last_error is not None
    raise last_error


def ask_text(prompt: str, *, client: httpx.Client | None = None) -> str:
    return call_openrouter([{"role": "user", "content": prompt}], client=client)


def _board_for_prompt(board: BoardData) -> str:
    snapshot = {
        "columns": [
            {
                "id": col.id,
                "title": col.title,
                "cards": [
                    board.cards[cid].model_dump()
                    for cid in col.cardIds
                    if cid in board.cards
                ],
            }
            for col in board.columns
        ]
    }
    return json.dumps(snapshot, indent=2)


def build_kanban_messages(
    board: BoardData,
    message: str,
    history: list[ChatMessage],
) -> list[dict[str, str]]:
    system_prompt = (
        "You are a concise project management assistant for a Kanban board.\n"
        'Respond strictly with JSON matching the schema: {"reply": string, "operations": [...]}.\n'
        "Rules:\n"
        "1. If the user is only asking a question or seeking advice without requesting board edits, "
        'return "operations": [] and answer concisely in "reply".\n'
        "2. If the user asks to change the board, return the minimal ordered list of operations. "
        "Set unused operation fields to null.\n"
        "3. Supported operations:\n"
        '   - create_card: requires "column_id" and "title"; optional "details" and "position" ("top" or "bottom").\n'
        '   - edit_card: requires "card_id" and at least one of "title" or "details" (set unchanged field to null).\n'
        '   - move_card: requires "card_id" and "target_column_id"; optional "position" ("top" or "bottom").\n'
        '   - delete_card: requires "card_id".\n'
        '   - rename_column: requires "column_id" and "title". Columns are fixed; never add or remove columns.\n'
        "4. Always prefer exact column IDs and card IDs from the board JSON below.\n"
        "5. Keep replies concise and plain text. Never use emojis.\n\n"
        f"Current Kanban board:\n{_board_for_prompt(board)}"
    )

    messages: list[dict[str, str]] = [{"role": "system", "content": system_prompt}]
    for item in history:
        messages.append({"role": item.role, "content": item.content})
    messages.append({"role": "user", "content": message})
    return messages


def _resolve_column(columns: list[Column], ref: str | None) -> Column:
    if not ref or not ref.strip():
        raise BoardOperationError("A column_id is required for this operation.")
    key = ref.strip()
    for col in columns:
        if col.id == key:
            return col
    lowered = key.lower()
    title_matches = [col for col in columns if col.title.strip().lower() == lowered]
    if len(title_matches) == 1:
        return title_matches[0]
    raise BoardOperationError(f"Column '{key}' was not found on the board.")


def _resolve_card_id(cards: dict[str, Card], ref: str | None) -> str:
    if not ref or not ref.strip():
        raise BoardOperationError("A card_id is required for this operation.")
    key = ref.strip()
    if key in cards:
        return key
    lowered = key.lower()
    title_matches = [
        cid for cid, card in cards.items() if card.title.strip().lower() == lowered
    ]
    if len(title_matches) == 1:
        return title_matches[0]
    if len(title_matches) > 1:
        raise BoardOperationError(
            f"Multiple cards match title '{key}'. Please use the exact card_id."
        )
    raise BoardOperationError(f"Card '{key}' was not found on the board.")


def _next_card_id(cards: dict[str, Card], preferred: str | None = None) -> str:
    if preferred and preferred.strip():
        candidate = preferred.strip()
        if candidate not in cards and re.fullmatch(r"[A-Za-z0-9_-]{1,64}", candidate):
            return candidate
    max_num = 0
    for cid in cards:
        match = re.fullmatch(r"card-(\d+)", cid)
        if match:
            max_num = max(max_num, int(match.group(1)))
    num = max(max_num + 1, len(cards) + 1)
    while f"card-{num}" in cards:
        num += 1
    return f"card-{num}"


def apply_board_operations(
    current_board: BoardData, operations: list[BoardOperation]
) -> BoardData | None:
    if not operations:
        return None

    columns = [
        Column(id=col.id, title=col.title, cardIds=list(col.cardIds))
        for col in current_board.columns
    ]
    cards = {cid: copy.deepcopy(card) for cid, card in current_board.cards.items()}

    for op in operations:
        if op.op == "create_card":
            col = _resolve_column(columns, op.column_id or op.target_column_id)
            title = (op.title or "").strip()
            if not title:
                raise BoardOperationError("create_card requires a non-empty title.")
            details = (op.details or "").strip() or "No details yet."
            new_id = _next_card_id(cards, op.card_id)
            cards[new_id] = Card(id=new_id, title=title, details=details)
            if op.position == "top":
                col.cardIds.insert(0, new_id)
            else:
                col.cardIds.append(new_id)

        elif op.op == "edit_card":
            card_id = _resolve_card_id(cards, op.card_id)
            existing = cards[card_id]
            new_title = op.title.strip() if op.title is not None and op.title.strip() else None
            new_details = op.details.strip() if op.details is not None else None
            if new_title is None and new_details is None:
                raise BoardOperationError(
                    f"edit_card for '{card_id}' requires a new title or details."
                )
            cards[card_id] = Card(
                id=card_id,
                title=new_title if new_title is not None else existing.title,
                details=(
                    (new_details or "No details yet.")
                    if new_details is not None
                    else existing.details
                ),
            )

        elif op.op == "move_card":
            card_id = _resolve_card_id(cards, op.card_id or op.title)
            target_col = _resolve_column(columns, op.target_column_id or op.column_id)
            for col in columns:
                col.cardIds = [cid for cid in col.cardIds if cid != card_id]
            if op.position == "top":
                target_col.cardIds.insert(0, card_id)
            else:
                target_col.cardIds.append(card_id)

        elif op.op == "delete_card":
            card_id = _resolve_card_id(cards, op.card_id or op.title)
            cards.pop(card_id, None)
            for col in columns:
                col.cardIds = [cid for cid in col.cardIds if cid != card_id]

        elif op.op == "rename_column":
            col = _resolve_column(columns, op.column_id or op.target_column_id)
            new_title = (op.title or "").strip()
            if not new_title:
                raise BoardOperationError("rename_column requires a non-empty title.")
            col.title = new_title

    try:
        validated = BoardData(columns=columns, cards=cards)
    except ValidationError as exc:
        raise BoardOperationError("Resulting board state failed integrity validation.") from exc

    if [c.id for c in validated.columns] != [c.id for c in current_board.columns]:
        raise BoardOperationError("Fixed board columns cannot be added, removed, or reordered.")

    return validated


def _strip_json_fences(raw_content: str) -> str:
    text = raw_content.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\s*```$", "", text)
    return text.strip()


def parse_ai_chat_output(raw_content: str, current_board: BoardData) -> AIChatOutput:
    try:
        parsed_json = json.loads(_strip_json_fences(raw_content))
        raw_output = _RawAIOperationsOutput.model_validate(parsed_json)
    except (ValueError, ValidationError) as exc:
        raise BoardOperationError(
            "Response was not valid JSON matching the required reply and operations schema."
        ) from exc

    reply = raw_output.reply.strip()
    if not reply:
        raise BoardOperationError("Reply must not be empty.")

    updated_board = apply_board_operations(current_board, raw_output.operations)
    return AIChatOutput(reply=reply, updated_board=updated_board)


def chat_with_board(
    board: BoardData,
    message: str,
    history: list[ChatMessage] | None = None,
    *,
    client: httpx.Client | None = None,
) -> AIChatOutput:
    messages = build_kanban_messages(board, message, history or [])
    last_error: BoardOperationError | None = None

    for attempt in range(2):
        raw_content = call_openrouter(
            messages,
            response_format=KANBAN_CHAT_RESPONSE_FORMAT,
            client=client,
        )
        try:
            return parse_ai_chat_output(raw_content, board)
        except BoardOperationError as exc:
            last_error = exc
            if attempt == 0:
                messages = [
                    *messages,
                    {"role": "assistant", "content": raw_content},
                    {
                        "role": "user",
                        "content": (
                            f"Your previous response could not be applied: {exc} "
                            "Please try again and return strictly valid JSON using exact card_id and column_id values from the board."
                        ),
                    },
                ]
                continue

    assert last_error is not None
    raise OpenRouterError(f"Unable to apply AI board changes: {last_error}") from last_error
