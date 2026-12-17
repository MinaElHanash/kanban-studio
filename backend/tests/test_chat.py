import copy
import json
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.ai import KANBAN_CHAT_RESPONSE_FORMAT, OpenRouterError
from app.db import DEFAULT_BOARD_DICT
from app.main import app


@pytest.fixture
def isolated_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    db_file = tmp_path / "chat_test.db"
    monkeypatch.setenv("DB_PATH", str(db_file))
    return db_file


def _board_to_ai_payload(board_dict: dict[str, Any]) -> dict[str, Any]:
    return {
        "columns": copy.deepcopy(board_dict["columns"]),
        "cards": list(copy.deepcopy(board_dict["cards"]).values()),
    }


def _login(client: TestClient) -> None:
    resp = client.post(
        "/api/auth/login", json={"username": "user", "password": "password"}
    )
    assert resp.status_code == 200


def test_chat_requires_authentication(isolated_db: Path):
    with TestClient(app) as client:
        resp = client.post("/api/chat", json={"message": "Summarize the board."})
        assert resp.status_code == 401


def test_chat_rejects_blank_message(isolated_db: Path):
    with TestClient(app) as client:
        _login(client)
        resp = client.post("/api/chat", json={"message": "   "})
        assert resp.status_code == 422


def test_chat_qa_without_board_edits(
    isolated_db: Path, monkeypatch: pytest.MonkeyPatch
):
    captured: dict[str, Any] = {}

    def fake_call_openrouter(messages, *, response_format=None, **_kwargs):
        captured["messages"] = messages
        captured["response_format"] = response_format
        return json.dumps(
            {
                "reply": "You currently have 8 cards across 5 columns.",
                "updated_board": None,
            }
        )

    monkeypatch.setattr("app.ai.call_openrouter", fake_call_openrouter)

    with TestClient(app) as client:
        _login(client)
        resp = client.post(
            "/api/chat",
            json={
                "message": "How many cards do I have?",
                "history": [
                    {"role": "user", "content": "Hello"},
                    {"role": "assistant", "content": "How can I help with your board?"},
                ],
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["reply"] == "You currently have 8 cards across 5 columns."
        assert body["board_updated"] is False
        assert body["board"] == DEFAULT_BOARD_DICT

        assert captured["response_format"] == KANBAN_CHAT_RESPONSE_FORMAT
        assert captured["messages"][0]["role"] == "system"
        assert captured["messages"][1] == {"role": "user", "content": "Hello"}
        assert captured["messages"][2] == {
            "role": "assistant",
            "content": "How can I help with your board?",
        }
        assert captured["messages"][3] == {
            "role": "user",
            "content": "How many cards do I have?",
        }


def test_chat_creates_card_and_persists_to_sqlite(
    isolated_db: Path, monkeypatch: pytest.MonkeyPatch
):
    updated = _board_to_ai_payload(DEFAULT_BOARD_DICT)
    updated["cards"].append(
        {
            "id": "card-9",
            "title": "Write API docs",
            "details": "Document all REST endpoints.",
        }
    )
    updated["columns"][0]["cardIds"].append("card-9")

    monkeypatch.setattr(
        "app.ai.call_openrouter",
        lambda *_args, **_kwargs: json.dumps(
            {
                "reply": "Added 'Write API docs' to Backlog.",
                "updated_board": updated,
            }
        ),
    )

    with TestClient(app) as client:
        _login(client)
        resp = client.post("/api/chat", json={"message": "Add a Write API docs card."})
        assert resp.status_code == 200
        body = resp.json()
        assert body["board_updated"] is True
        assert "card-9" in body["board"]["cards"]
        assert "card-9" in body["board"]["columns"][0]["cardIds"]

        persisted = client.get("/api/board").json()
        assert persisted["cards"]["card-9"]["title"] == "Write API docs"
        assert "card-9" in persisted["columns"][0]["cardIds"]


def test_chat_edits_card_and_persists(
    isolated_db: Path, monkeypatch: pytest.MonkeyPatch
):
    updated = _board_to_ai_payload(DEFAULT_BOARD_DICT)
    for card in updated["cards"]:
        if card["id"] == "card-1":
            card["title"] = "Align Q4 roadmap themes"
            card["details"] = "Include revenue and retention KPIs."

    monkeypatch.setattr(
        "app.ai.call_openrouter",
        lambda *_args, **_kwargs: json.dumps(
            {"reply": "Updated card-1.", "updated_board": updated}
        ),
    )

    with TestClient(app) as client:
        _login(client)
        resp = client.post("/api/chat", json={"message": "Update card-1 for Q4."})
        assert resp.status_code == 200
        assert resp.json()["board_updated"] is True
        persisted = client.get("/api/board").json()
        assert persisted["cards"]["card-1"]["title"] == "Align Q4 roadmap themes"
        assert (
            persisted["cards"]["card-1"]["details"]
            == "Include revenue and retention KPIs."
        )


def test_chat_moves_card_and_persists(
    isolated_db: Path, monkeypatch: pytest.MonkeyPatch
):
    updated = _board_to_ai_payload(DEFAULT_BOARD_DICT)
    updated["columns"][0]["cardIds"].remove("card-1")
    updated["columns"][3]["cardIds"].append("card-1")

    monkeypatch.setattr(
        "app.ai.call_openrouter",
        lambda *_args, **_kwargs: json.dumps(
            {"reply": "Moved card-1 to Review.", "updated_board": updated}
        ),
    )

    with TestClient(app) as client:
        _login(client)
        resp = client.post(
            "/api/chat", json={"message": "Move Align roadmap themes to Review."}
        )
        assert resp.status_code == 200
        assert resp.json()["board_updated"] is True
        persisted = client.get("/api/board").json()
        assert "card-1" not in persisted["columns"][0]["cardIds"]
        assert "card-1" in persisted["columns"][3]["cardIds"]


def test_chat_deletes_card_and_renames_column(
    isolated_db: Path, monkeypatch: pytest.MonkeyPatch
):
    updated = _board_to_ai_payload(DEFAULT_BOARD_DICT)
    updated["columns"][0]["title"] = "Ideas"
    updated["columns"][4]["cardIds"].remove("card-8")
    updated["cards"] = [c for c in updated["cards"] if c["id"] != "card-8"]

    monkeypatch.setattr(
        "app.ai.call_openrouter",
        lambda *_args, **_kwargs: json.dumps(
            {
                "reply": "Renamed Backlog to Ideas and deleted card-8.",
                "updated_board": updated,
            }
        ),
    )

    with TestClient(app) as client:
        _login(client)
        resp = client.post(
            "/api/chat",
            json={"message": "Rename Backlog to Ideas and delete Close onboarding sprint."},
        )
        assert resp.status_code == 200
        persisted = client.get("/api/board").json()
        assert persisted["columns"][0]["title"] == "Ideas"
        assert "card-8" not in persisted["cards"]
        assert "card-8" not in persisted["columns"][4]["cardIds"]


def test_chat_multi_card_batch_update(
    isolated_db: Path, monkeypatch: pytest.MonkeyPatch
):
    updated = _board_to_ai_payload(DEFAULT_BOARD_DICT)
    # Create two cards, edit one, and move another
    updated["cards"].append(
        {"id": "card-9", "title": "Draft launch email", "details": "Target enterprise tier."}
    )
    updated["cards"].append(
        {"id": "card-10", "title": "Audit permissions", "details": "Check RBAC scopes."}
    )
    updated["columns"][0]["cardIds"].extend(["card-9", "card-10"])
    updated["columns"][1]["cardIds"].remove("card-3")
    updated["columns"][2]["cardIds"].append("card-3")
    for card in updated["cards"]:
        if card["id"] == "card-3":
            card["title"] = "Build analytics view"

    monkeypatch.setattr(
        "app.ai.call_openrouter",
        lambda *_args, **_kwargs: json.dumps(
            {
                "reply": "Added two cards, promoted card-3 to In Progress, and updated its title.",
                "updated_board": updated,
            }
        ),
    )

    with TestClient(app) as client:
        _login(client)
        resp = client.post(
            "/api/chat",
            json={"message": "Add two launch cards and move card-3 to In Progress."},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["board_updated"] is True
        persisted = client.get("/api/board").json()
        assert len(persisted["cards"]) == 10
        assert "card-9" in persisted["columns"][0]["cardIds"]
        assert "card-10" in persisted["columns"][0]["cardIds"]
        assert "card-3" in persisted["columns"][2]["cardIds"]
        assert persisted["cards"]["card-3"]["title"] == "Build analytics view"


@pytest.mark.parametrize(
    "bad_raw_response",
    [
        "not valid json at all",
        json.dumps({"reply": "   ", "updated_board": None}),
        # Missing referenced card
        json.dumps(
            {
                "reply": "Updated.",
                "updated_board": {
                    "columns": [
                        {"id": "col-backlog", "title": "Backlog", "cardIds": ["missing"]},
                        {"id": "col-discovery", "title": "Discovery", "cardIds": []},
                        {"id": "col-progress", "title": "In Progress", "cardIds": []},
                        {"id": "col-review", "title": "Review", "cardIds": []},
                        {"id": "col-done", "title": "Done", "cardIds": []},
                    ],
                    "cards": [],
                },
            }
        ),
        # Orphan card
        json.dumps(
            {
                "reply": "Updated.",
                "updated_board": {
                    "columns": [
                        {"id": "col-backlog", "title": "Backlog", "cardIds": []},
                        {"id": "col-discovery", "title": "Discovery", "cardIds": []},
                        {"id": "col-progress", "title": "In Progress", "cardIds": []},
                        {"id": "col-review", "title": "Review", "cardIds": []},
                        {"id": "col-done", "title": "Done", "cardIds": []},
                    ],
                    "cards": [
                        {"id": "orphan-1", "title": "Orphan", "details": "Not in column"}
                    ],
                },
            }
        ),
        # Attempted to remove fixed columns
        json.dumps(
            {
                "reply": "Removed columns.",
                "updated_board": {
                    "columns": [
                        {"id": "col-backlog", "title": "Backlog", "cardIds": []},
                    ],
                    "cards": [],
                },
            }
        ),
    ],
)
def test_chat_rejects_invalid_ai_output_without_corrupting_db(
    isolated_db: Path, monkeypatch: pytest.MonkeyPatch, bad_raw_response: str
):
    monkeypatch.setattr(
        "app.ai.call_openrouter", lambda *_args, **_kwargs: bad_raw_response
    )

    with TestClient(app) as client:
        _login(client)
        resp = client.post("/api/chat", json={"message": "Do something"})
        assert resp.status_code == 502
        assert client.get("/api/board").json() == DEFAULT_BOARD_DICT


def test_chat_handles_openrouter_upstream_error(
    isolated_db: Path, monkeypatch: pytest.MonkeyPatch
):
    def fail_openrouter(*_args, **_kwargs):
        raise OpenRouterError("OpenRouter returned HTTP 503: Service Unavailable")

    monkeypatch.setattr("app.ai.call_openrouter", fail_openrouter)

    with TestClient(app) as client:
        _login(client)
        resp = client.post("/api/chat", json={"message": "Hello"})
        assert resp.status_code == 502
        assert "HTTP 503" in resp.json()["detail"]
        assert client.get("/api/board").json() == DEFAULT_BOARD_DICT


def test_chat_live_openrouter_qa_and_board_mutation(isolated_db: Path):
    with TestClient(app) as client:
        _login(client)

        # 1. Live Q&A without modifying the board
        qa_resp = client.post(
            "/api/chat",
            json={
                "message": "How many cards are currently in the Backlog column? Answer briefly without changing the board."
            },
        )
        assert qa_resp.status_code == 200
        qa_body = qa_resp.json()
        assert qa_body["board_updated"] is False
        assert qa_body["board"] == DEFAULT_BOARD_DICT
        assert "2" in qa_body["reply"] or "two" in qa_body["reply"].lower()

        # 2. Live board mutation: create a new card and move an existing card
        edit_resp = client.post(
            "/api/chat",
            json={
                "message": (
                    "Create a new card titled 'Verify backup restore' with details "
                    "'Test SQLite recovery.' in the Discovery column, and move "
                    "'Align roadmap themes' (card-1) to the Review column."
                )
            },
        )
        assert edit_resp.status_code == 200
        edit_body = edit_resp.json()
        assert edit_body["board_updated"] is True
        assert edit_body["reply"]

        persisted = client.get("/api/board").json()
        assert persisted == edit_body["board"]

        review_col = next(c for c in persisted["columns"] if c["id"] == "col-review")
        discovery_col = next(c for c in persisted["columns"] if c["id"] == "col-discovery")
        assert "card-1" in review_col["cardIds"]
        assert any(
            persisted["cards"][cid]["title"] == "Verify backup restore"
            for cid in discovery_col["cardIds"]
        )
