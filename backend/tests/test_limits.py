import asyncio

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel

import limits
import main
from limits import MAX_BODY_BYTES, Limiter, ai_limiter, visitor_limiter
from llm_service import LLMServiceError, ask_for_json

SITE = {"Origin": "http://localhost:5173"}
client = TestClient(main.app)


def test_limiter_counts_each_visitor_and_resets(monkeypatch):
    now = 1000
    monkeypatch.setattr(limits.time, "time", lambda: now)
    limiter = Limiter(max_uses=2, window_seconds=100)
    assert [limiter.allow("a") for _ in range(3)] == [True, True, False]
    assert limiter.allow("b") is True

    now = 1100
    assert limiter.allow("a") is True


@pytest.mark.parametrize(
    "path",
    [
        "/api/repo/tree",
        "/api/repo/select-files",
        "/api/repo/file",
        "/api/repo/plan",
        "/api/repo/changes",
    ],
)
def test_visitor_is_stopped_after_too_many_requests(monkeypatch, path):
    monkeypatch.setattr(visitor_limiter, "max_uses", 1)
    assert client.post(path, json={}).status_code == 422
    response = client.post(path, json={}, headers=SITE)
    assert response.status_code == 429
    assert "Too many requests" in response.json()["detail"]


def test_live_visitors_are_counted_by_the_address_from_cloudflare(monkeypatch):
    monkeypatch.setattr(visitor_limiter, "max_uses", 1)

    def status(visitor, forwarded):
        headers = {"CF-Connecting-IP": visitor, "X-Forwarded-For": forwarded}
        return client.post("/api/repo/tree", json={}, headers=headers).status_code

    assert status("1.1.1.1", "5.5.5.5") == 422
    # Changing X-Forwarded-For doesn't give the same visitor more requests.
    assert status("1.1.1.1", "6.6.6.6") == 429
    assert status("2.2.2.2", "5.5.5.5") == 422


def test_health_check_is_not_limited(monkeypatch):
    monkeypatch.setattr(visitor_limiter, "max_uses", 0)
    assert client.get("/health").status_code == 200


def test_large_request_is_refused_with_a_readable_error():
    response = client.post(
        "/api/repo/tree", content=b"x" * (MAX_BODY_BYTES + 1), headers=SITE
    )
    assert response.status_code == 413
    # Without this header, the browser would hide the message from our page.
    assert response.headers["access-control-allow-origin"] == SITE["Origin"]


def test_request_without_a_size_is_refused():
    response = client.post("/api/repo/tree", content=iter([b"{}"]))
    assert response.status_code == 411


def test_ai_is_not_called_after_the_daily_limit(monkeypatch):
    class Answer(BaseModel):
        text: str

    monkeypatch.setattr(ai_limiter, "max_uses", 0)
    # A plain object has no AI methods, so any call to it would fail differently.
    with pytest.raises(LLMServiceError) as exc_info:
        asyncio.run(ask_for_json("Hi", "Hi", Answer, client=object()))
    assert exc_info.value.status_code == 429
    assert "limit for today" in exc_info.value.message
