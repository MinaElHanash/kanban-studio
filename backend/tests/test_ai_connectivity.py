import json

import httpx
import pytest

from app.ai import (
    OPENROUTER_API_URL,
    OPENROUTER_MODEL,
    OpenRouterError,
    ask_text,
    call_openrouter,
)


def test_call_openrouter_mocked_request_and_response(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key-123")
    captured: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["auth"] = request.headers.get("Authorization")
        captured["body"] = json.loads(request.content.decode("utf-8"))
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": "4",
                        }
                    }
                ]
            },
        )

    transport = httpx.MockTransport(handler)
    with httpx.Client(transport=transport) as client:
        result = ask_text("What is 2+2? Reply with just the number.", client=client)

    assert result == "4"
    assert captured["url"] == OPENROUTER_API_URL
    assert captured["auth"] == "Bearer test-key-123"
    assert captured["body"]["model"] == OPENROUTER_MODEL
    assert captured["body"]["messages"] == [
        {"role": "user", "content": "What is 2+2? Reply with just the number."}
    ]


def test_call_openrouter_raises_on_http_error(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key-123")
    calls = 0

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(401, text="Unauthorized")

    transport = httpx.MockTransport(handler)
    with httpx.Client(transport=transport) as client:
        with pytest.raises(OpenRouterError, match="HTTP 401"):
            call_openrouter([{"role": "user", "content": "hi"}], client=client)
    assert calls == 1


def test_call_openrouter_retries_transient_ssl_eof(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key-123")
    calls = 0

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise httpx.ConnectError(
                "[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol"
            )
        return httpx.Response(
            200,
            json={"choices": [{"message": {"role": "assistant", "content": "4"}}]},
        )

    transport = httpx.MockTransport(handler)
    with httpx.Client(transport=transport) as client:
        assert ask_text("What is 2+2?", client=client) == "4"
    assert calls == 2


def test_call_openrouter_falls_back_on_rate_limit(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key-123")
    monkeypatch.delenv("OPENROUTER_MODEL", raising=False)
    seen_models: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        seen_models.append(body["model"])
        if len(seen_models) == 1:
            return httpx.Response(429, text="Rate limited upstream")
        return httpx.Response(
            200,
            json={"choices": [{"message": {"role": "assistant", "content": "ok"}}]},
        )

    transport = httpx.MockTransport(handler)
    with httpx.Client(transport=transport) as client:
        assert ask_text("hi", client=client) == "ok"
    assert len(seen_models) == 2
    assert seen_models[0] == OPENROUTER_MODEL
    assert seen_models[1] != OPENROUTER_MODEL


def test_call_openrouter_raises_when_api_key_missing(
    monkeypatch: pytest.MonkeyPatch, tmp_path
):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.setattr("app.ai.PROJECT_ROOT", tmp_path)
    monkeypatch.chdir(tmp_path)

    with pytest.raises(OpenRouterError, match="OPENROUTER_API_KEY"):
        ask_text("What is 2+2?")


def test_openrouter_live_two_plus_two():
    answer = ask_text("What is 2+2? Reply with only the single digit.")
    assert "4" in answer
