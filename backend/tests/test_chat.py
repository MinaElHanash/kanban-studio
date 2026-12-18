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


def _op(
    op: str,
    *,
    column_id: str | None = None,
    card_id: str | None = None,
    title: str | None = None,
    details: str | None = None,
    target_column_id: str | None = None,
    position: str | None = None,
) -> dict[str, Any]:
    return {
        "op": op,
        "column_id": column_id,
        "card_id": card_id,
        "title": title,
        "details": details,
        "target_column_id": target_column_id,
        "position": position,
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
                "operations": [],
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
    monkeypatch.setattr(
        "app.ai.call_openrouter",
        lambda *_args, **_kwargs: json.dumps(
            {
                "reply": "Added 'Write API docs' to Backlog.",
                "operations": [
                    _op(
                        "create_card",
                        column_id="col-backlog",
                        title="Write API docs",
                        details="Document all REST endpoints.",
                    )
                ],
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
        assert body["board"]["columns"][0]["cardIds"][-1] == "card-9"

        persisted = client.get("/api/board").json()
        assert len(persisted["cards"]) == 9
        assert persisted["cards"]["card-9"]["title"] == "Write API docs"


def test_chat_edits_card_preserving_untouched_fields(
    isolated_db: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(
        "app.ai.call_openrouter",
        lambda *_args, **_kwargs: json.dumps(
            {
                "reply": "Updated card-1 title.",
                "operations": [
                    _op(
                        "edit_card",
                        card_id="card-1",
                        title="Align Q4 roadmap themes",
                    )
                ],
            }
        ),
    )

    with TestClient(app) as client:
        _login(client)
        resp = client.post("/api/chat", json={"message": "Rename card-1 for Q4."})
        assert resp.status_code == 200
        assert resp.json()["board_updated"] is True
        persisted = client.get("/api/board").json()
        assert persisted["cards"]["card-1"]["title"] == "Align Q4 roadmap themes"
        assert (
            persisted["cards"]["card-1"]["details"]
            == DEFAULT_BOARD_DICT["cards"]["card-1"]["details"]
        )


def test_chat_moves_card_resolving_titles_and_top_position(
    isolated_db: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(
        "app.ai.call_openrouter",
        lambda *_args, **_kwargs: json.dumps(
            {
                "reply": "Moved Align roadmap themes to the top of Review.",
                "operations": [
                    _op(
                        "move_card",
                        card_id="Align roadmap themes",
                        target_column_id="Review",
                        position="top",
                    )
                ],
            }
        ),
    )

    with TestClient(app) as client:
        _login(client)
        resp = client.post(
            "/api/chat", json={"message": "Move Align roadmap themes to top of Review."}
        )
        assert resp.status_code == 200
        assert resp.json()["board_updated"] is True
        persisted = client.get("/api/board").json()
        assert "card-1" not in persisted["columns"][0]["cardIds"]
        assert persisted["columns"][3]["cardIds"] == ["card-1", "card-6"]


def test_chat_deletes_card_and_renames_column_without_dangling_refs(
    isolated_db: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(
        "app.ai.call_openrouter",
        lambda *_args, **_kwargs: json.dumps(
            {
                "reply": "Renamed Backlog to Ideas and deleted Gather customer signals.",
                "operations": [
                    _op("rename_column", column_id="col-backlog", title="Ideas"),
                    _op("delete_card", card_id="card-2"),
                ],
            }
        ),
    )

    with TestClient(app) as client:
        _login(client)
        resp = client.post(
            "/api/chat",
            json={"message": "Rename Backlog to Ideas and delete card-2."},
        )
        assert resp.status_code == 200
        persisted = client.get("/api/board").json()
        assert persisted["columns"][0]["id"] == "col-backlog"
        assert persisted["columns"][0]["title"] == "Ideas"
        assert "card-2" not in persisted["cards"]
        assert "card-2" not in persisted["columns"][0]["cardIds"]
        assert len(persisted["cards"]) == 7


def test_chat_multi_operation_batch_update(
    isolated_db: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(
        "app.ai.call_openrouter",
        lambda *_args, **_kwargs: json.dumps(
            {
                "reply": "Applied all requested batch updates.",
                "operations": [
                    _op(
                        "create_card",
                        column_id="col-backlog",
                        title="Draft launch email",
                        details="Target enterprise tier.",
                    ),
                    _op(
                        "create_card",
                        column_id="col-backlog",
                        title="Audit permissions",
                        details="Check RBAC scopes.",
                    ),
                    _op("move_card", card_id="card-3", target_column_id="col-progress"),
                    _op("edit_card", card_id="card-3", title="Build analytics view"),
                    _op("delete_card", card_id="card-8"),
                ],
            }
        ),
    )

    with TestClient(app) as client:
        _login(client)
        resp = client.post(
            "/api/chat",
            json={"message": "Run batch launch updates."},
        )
        assert resp.status_code == 200
        assert resp.json()["board_updated"] is True
        persisted = client.get("/api/board").json()
        assert len(persisted["cards"]) == 9
        assert "card-9" in persisted["columns"][0]["cardIds"]
        assert "card-10" in persisted["columns"][0]["cardIds"]
        assert "card-3" in persisted["columns"][2]["cardIds"]
        assert persisted["cards"]["card-3"]["title"] == "Build analytics view"
        assert "card-8" not in persisted["cards"]


def test_chat_self_corrects_on_invalid_first_attempt(
    isolated_db: Path, monkeypatch: pytest.MonkeyPatch
):
    calls: list[list[dict[str, str]]] = []

    def fake_openrouter(messages, **_kwargs):
        calls.append(messages)
        if len(calls) == 1:
            return json.dumps(
                {
                    "reply": "Deleted card-999.",
                    "operations": [_op("delete_card", card_id="card-999")],
                }
            )
        return json.dumps(
            {
                "reply": "Deleted Gather customer signals (card-2).",
                "operations": [_op("delete_card", card_id="card-2")],
            }
        )

    monkeypatch.setattr("app.ai.call_openrouter", fake_openrouter)

    with TestClient(app) as client:
        _login(client)
        resp = client.post("/api/chat", json={"message": "Delete card-2."})
        assert resp.status_code == 200
        assert resp.json()["board_updated"] is True
        assert len(calls) == 2
        assert "card-999" in calls[1][-1]["content"]
        persisted = client.get("/api/board").json()
        assert "card-2" not in persisted["cards"]


@pytest.mark.parametrize(
    "bad_raw_response",
    [
        "not valid json at all",
        json.dumps({"reply": "   ", "operations": []}),
        json.dumps(
            {
                "reply": "Deleted.",
                "operations": [_op("delete_card", card_id="nonexistent-card")],
            }
        ),
        json.dumps(
            {
                "reply": "Moved.",
                "operations": [
                    _op("move_card", card_id="card-1", target_column_id="col-missing")
                ],
            }
        ),
        json.dumps(
            {
                "reply": "Edited.",
                "operations": [_op("edit_card", card_id="card-1")],
            }
        ),
    ],
)
def test_chat_rejects_unrecoverable_invalid_ai_output_with_clean_error(
    isolated_db: Path, monkeypatch: pytest.MonkeyPatch, bad_raw_response: str
):
    monkeypatch.setattr(
        "app.ai.call_openrouter", lambda *_args, **_kwargs: bad_raw_response
    )

    with TestClient(app) as client:
        _login(client)
        resp = client.post("/api/chat", json={"message": "Do something"})
        assert resp.status_code == 502
        detail = resp.json()["detail"]
        assert "pydantic" not in detail.lower()
        assert "errors.pydantic.dev" not in detail.lower()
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


def test_chat_live_full_operational_matrix(isolated_db: Path):
    """Covers live Scenarios A-H from docs/PLAN.md against OpenRouter and SQLite."""
    with TestClient(app) as client:
        _login(client)

        # Scenario A: Pure Q&A without modifying the board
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

        # Scenarios B + D + E + F (Batch): Create + Move + Delete + Rename in one request
        batch_prompt = (
            "Do these four changes in one step: "
            "1) Create a card titled 'Audit logs' with details 'Track board edits.' in Discovery. "
            "2) Move 'Align roadmap themes' (card-1) to the top of Review. "
            "3) Delete 'Gather customer signals' (card-2). "
            "4) Rename the Backlog column (col-backlog) to 'Priorities'."
        )
        batch_resp = client.post("/api/chat", json={"message": batch_prompt})
        assert batch_resp.status_code == 200, batch_resp.text
        batch_body = batch_resp.json()
        assert batch_body["board_updated"] is True

        persisted = client.get("/api/board").json()
        assert persisted == batch_body["board"]
        assert [c["id"] for c in persisted["columns"]] == [
            c["id"] for c in DEFAULT_BOARD_DICT["columns"]
        ]

        backlog_col = next(c for c in persisted["columns"] if c["id"] == "col-backlog")
        discovery_col = next(c for c in persisted["columns"] if c["id"] == "col-discovery")
        review_col = next(c for c in persisted["columns"] if c["id"] == "col-review")

        assert backlog_col["title"] == "Priorities"
        assert "card-2" not in persisted["cards"]
        assert "card-2" not in backlog_col["cardIds"]
        assert review_col["cardIds"][0] == "card-1"

        audit_card_id = next(
            cid
            for cid in discovery_col["cardIds"]
            if persisted["cards"][cid]["title"] == "Audit logs"
        )
        assert audit_card_id in persisted["cards"]

        # Scenarios C + H: Multi-turn follow-up using conversation history (Edit + Move created card)
        followup_resp = client.post(
            "/api/chat",
            json={
                "message": "Now update that 'Audit logs' card's details to 'Capture auth and card mutations.' and move it to Done.",
                "history": [
                    {"role": "user", "content": batch_prompt},
                    {"role": "assistant", "content": batch_body["reply"]},
                ],
            },
        )
        assert followup_resp.status_code == 200, followup_resp.text
        followup_body = followup_resp.json()
        assert followup_body["board_updated"] is True

        final_board = client.get("/api/board").json()
        done_col = next(c for c in final_board["columns"] if c["id"] == "col-done")
        assert audit_card_id in done_col["cardIds"]
        assert (
            final_board["cards"][audit_card_id]["details"]
            == "Capture auth and card mutations."
        )
