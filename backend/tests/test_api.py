from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.db import create_user, init_db
from app.main import app


@pytest.fixture
def isolated_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    db_file = tmp_path / "nested" / "pm_test.db"
    monkeypatch.setenv("DB_PATH", str(db_file))
    return db_file


def test_db_auto_created_on_startup(isolated_db: Path):
    assert not isolated_db.exists()
    with TestClient(app) as client:
        assert isolated_db.exists()
        resp = client.get("/api/health")
        assert resp.status_code == 200
        assert resp.json() == {"status": "ok"}


def test_unauthenticated_access_rejected(isolated_db: Path):
    with TestClient(app) as client:
        assert client.get("/api/auth/me").status_code == 401
        assert client.get("/api/board").status_code == 401
        assert client.put("/api/board", json={"columns": [], "cards": {}}).status_code == 401


def test_login_invalid_credentials_rejected(isolated_db: Path):
    with TestClient(app) as client:
        resp = client.post(
            "/api/auth/login", json={"username": "user", "password": "wrong"}
        )
        assert resp.status_code == 401
        resp2 = client.post(
            "/api/auth/login", json={"username": "nobody", "password": "password"}
        )
        assert resp2.status_code == 401


def test_login_me_and_logout_flow(isolated_db: Path):
    with TestClient(app) as client:
        login_resp = client.post(
            "/api/auth/login", json={"username": "user", "password": "password"}
        )
        assert login_resp.status_code == 200
        assert login_resp.json()["username"] == "user"
        assert "pm_session" in login_resp.cookies

        me_resp = client.get("/api/auth/me")
        assert me_resp.status_code == 200
        assert me_resp.json()["username"] == "user"

        logout_resp = client.post("/api/auth/logout")
        assert logout_resp.status_code == 200
        assert client.get("/api/auth/me").status_code == 401
        assert client.get("/api/board").status_code == 401


def test_board_read_update_and_persistence_across_sessions(isolated_db: Path):
    with TestClient(app) as client:
        assert (
            client.post(
                "/api/auth/login", json={"username": "user", "password": "password"}
            ).status_code
            == 200
        )

        initial = client.get("/api/board")
        assert initial.status_code == 200
        board = initial.json()
        assert len(board["columns"]) == 5
        assert len(board["cards"]) == 8

        board["columns"][0]["title"] = "Priorities"
        board["cards"]["card-1"]["title"] = "Updated roadmap"
        board["cards"]["card-9"] = {
            "id": "card-9",
            "title": "New persisted card",
            "details": "Stored in SQLite.",
        }
        board["columns"][1]["cardIds"].append("card-9")

        put_resp = client.put("/api/board", json=board)
        assert put_resp.status_code == 200
        assert put_resp.json()["columns"][0]["title"] == "Priorities"

    # Open a brand new client session against the same SQLite file
    with TestClient(app) as client2:
        assert (
            client2.post(
                "/api/auth/login", json={"username": "user", "password": "password"}
            ).status_code
            == 200
        )
        reloaded = client2.get("/api/board").json()
        assert reloaded["columns"][0]["title"] == "Priorities"
        assert reloaded["cards"]["card-1"]["title"] == "Updated roadmap"
        assert "card-9" in reloaded["cards"]
        assert "card-9" in reloaded["columns"][1]["cardIds"]


def test_board_validation_rejects_corrupted_payloads(isolated_db: Path):
    with TestClient(app) as client:
        client.post("/api/auth/login", json={"username": "user", "password": "password"})

        # Missing referenced card
        bad_ref = {
            "columns": [{"id": "col-1", "title": "A", "cardIds": ["missing-card"]}],
            "cards": {},
        }
        assert client.put("/api/board", json=bad_ref).status_code == 422

        # Duplicate card across two columns
        dup_card = {
            "columns": [
                {"id": "col-1", "title": "A", "cardIds": ["c1"]},
                {"id": "col-2", "title": "B", "cardIds": ["c1"]},
            ],
            "cards": {"c1": {"id": "c1", "title": "Task", "details": ""}},
        }
        assert client.put("/api/board", json=dup_card).status_code == 422

        # Orphan card not in any column
        orphan = {
            "columns": [{"id": "col-1", "title": "A", "cardIds": []}],
            "cards": {"c1": {"id": "c1", "title": "Orphan", "details": ""}},
        }
        assert client.put("/api/board", json=orphan).status_code == 422


def test_multi_user_board_isolation(isolated_db: Path):
    init_db(isolated_db)
    create_user("alice", "alicepass", isolated_db)

    with TestClient(app) as client_user, TestClient(app) as client_alice:
        assert (
            client_user.post(
                "/api/auth/login", json={"username": "user", "password": "password"}
            ).status_code
            == 200
        )
        assert (
            client_alice.post(
                "/api/auth/login", json={"username": "alice", "password": "alicepass"}
            ).status_code
            == 200
        )

        alice_board = client_alice.get("/api/board").json()
        alice_board["columns"][0]["title"] = "Alice Backlog"
        assert client_alice.put("/api/board", json=alice_board).status_code == 200

        user_board = client_user.get("/api/board").json()
        assert user_board["columns"][0]["title"] == "Backlog"
        assert client_alice.get("/api/board").json()["columns"][0]["title"] == "Alice Backlog"


def test_register_creates_isolated_user_and_session(isolated_db: Path):
    with TestClient(app) as client_new, TestClient(app) as client_default:
        reg_resp = client_new.post(
            "/api/auth/register",
            json={"username": "new_member", "password": "strongpass123"},
        )
        assert reg_resp.status_code == 201
        assert reg_resp.json()["username"] == "new_member"
        assert "pm_session" in reg_resp.cookies

        assert client_new.get("/api/auth/me").json()["username"] == "new_member"

        # New user gets their own isolated board
        new_board = client_new.get("/api/board").json()
        new_board["columns"][0]["title"] = "Member Inbox"
        assert client_new.put("/api/board", json=new_board).status_code == 200

        # Default user's board is untouched
        assert (
            client_default.post(
                "/api/auth/login", json={"username": "user", "password": "password"}
            ).status_code
            == 200
        )
        assert client_default.get("/api/board").json()["columns"][0]["title"] == "Backlog"

        # Log out and sign back in with the newly registered credentials
        assert client_new.post("/api/auth/logout").status_code == 200
        assert client_new.get("/api/auth/me").status_code == 401
        relogin = client_new.post(
            "/api/auth/login",
            json={"username": "new_member", "password": "strongpass123"},
        )
        assert relogin.status_code == 200
        assert (
            client_new.get("/api/board").json()["columns"][0]["title"] == "Member Inbox"
        )


def test_register_rejects_duplicate_and_invalid_inputs(isolated_db: Path):
    with TestClient(app) as client:
        dup = client.post(
            "/api/auth/register",
            json={"username": "user", "password": "anotherpassword"},
        )
        assert dup.status_code == 409
        assert "already taken" in dup.json()["detail"].lower()

        short_user = client.post(
            "/api/auth/register",
            json={"username": "ab", "password": "strongpass123"},
        )
        assert short_user.status_code == 422

        bad_chars = client.post(
            "/api/auth/register",
            json={"username": "bad:name", "password": "strongpass123"},
        )
        assert bad_chars.status_code == 422

        short_pass = client.post(
            "/api/auth/register",
            json={"username": "valid_user", "password": "12345"},
        )
        assert short_pass.status_code == 422
