import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator


class Card(BaseModel):
    id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    details: str = ""

    @field_validator("title")
    @classmethod
    def title_must_not_be_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Card title must not be empty.")
        return stripped


class Column(BaseModel):
    id: str = Field(min_length=1)
    title: str
    cardIds: list[str] = Field(default_factory=list)


class BoardData(BaseModel):
    columns: list[Column] = Field(min_length=1)
    cards: dict[str, Card] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_integrity(self) -> "BoardData":
        col_ids = [col.id for col in self.columns]
        if len(col_ids) != len(set(col_ids)):
            raise ValueError("Column IDs must be unique.")

        for key, card in self.cards.items():
            if card.id != key:
                raise ValueError(f"Card key '{key}' does not match card.id '{card.id}'.")

        seen_cards: set[str] = set()
        for col in self.columns:
            for card_id in col.cardIds:
                if card_id not in self.cards:
                    raise ValueError(f"Column '{col.id}' references missing card '{card_id}'.")
                if card_id in seen_cards:
                    raise ValueError(f"Card '{card_id}' appears more than once across columns.")
                seen_cards.add(card_id)

        orphans = set(self.cards.keys()) - seen_cards
        if orphans:
            raise ValueError(f"Unreferenced orphan cards found: {sorted(orphans)}")

        return self


class LoginRequest(BaseModel):
    username: str = Field(min_length=1)
    password: str = Field(min_length=1)


USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9._-]{3,32}$")


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=6, max_length=128)

    @field_validator("username")
    @classmethod
    def validate_username(cls, value: str) -> str:
        stripped = value.strip()
        if not USERNAME_PATTERN.fullmatch(stripped):
            raise ValueError(
                "Username must be 3-32 characters using letters, numbers, '.', '_', or '-'."
            )
        return stripped

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Password must not be blank.")
        return value


class UserResponse(BaseModel):
    id: int
    username: str


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1)

    @field_validator("content")
    @classmethod
    def content_must_not_be_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Message content must not be empty.")
        return stripped


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    history: list[ChatMessage] = Field(default_factory=list)

    @field_validator("message")
    @classmethod
    def message_must_not_be_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Chat message must not be empty.")
        return stripped


class BoardOperation(BaseModel):
    op: Literal["create_card", "edit_card", "move_card", "delete_card", "rename_column"]
    column_id: str | None = None
    card_id: str | None = None
    title: str | None = None
    details: str | None = None
    target_column_id: str | None = None
    position: Literal["top", "bottom"] | None = None


class AIChatOutput(BaseModel):
    reply: str = Field(min_length=1)
    updated_board: BoardData | None = None

    @field_validator("reply")
    @classmethod
    def reply_must_not_be_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("AI reply must not be empty.")
        return stripped


class ChatResponse(BaseModel):
    reply: str
    board: BoardData
    board_updated: bool
