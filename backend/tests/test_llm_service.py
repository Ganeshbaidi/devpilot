import asyncio
from types import SimpleNamespace

import pytest
from pydantic import BaseModel

from llm_service import MODELS, LLMServiceError, ask_for_json


class Answer(BaseModel):
    files: list[str]


class FakeClient:
    """Stands in for Gemini. Gives back the replies we choose, in order."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.calls = []
        self.aio = SimpleNamespace(interactions=SimpleNamespace(create=self.create))

    async def create(self, **kwargs):
        self.calls.append(kwargs)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return SimpleNamespace(output_text=reply)


class FakeApiError(Exception):
    def __init__(self, status_code):
        super().__init__("secret details")
        self.status_code = status_code


def ask(client):
    return asyncio.run(ask_for_json("Pick files.", "Task", Answer, client=client))


def test_returns_checked_object():
    client = FakeClient('{"files": ["src/App.jsx"]}')
    assert ask(client) == Answer(files=["src/App.jsx"])
    assert len(client.calls) == 1


def test_uses_next_model_after_bad_json():
    client = FakeClient("not json", '{"files": []}')
    assert ask(client) == Answer(files=[])
    assert len(client.calls) == 2


def test_uses_next_model_when_first_is_busy():
    client = FakeClient(FakeApiError(503), '{"files": []}')
    assert ask(client) == Answer(files=[])
    assert [call["model"] for call in client.calls] == MODELS


def test_gives_up_when_every_answer_is_bad():
    client = FakeClient("not json", '{"wrong_field": 1}')
    with pytest.raises(LLMServiceError) as exc_info:
        ask(client)
    assert exc_info.value.status_code == 502
    assert len(client.calls) == 2


@pytest.mark.parametrize(
    ("ai_status", "our_status"), [(429, 429), (401, 502), (500, 502)]
)
def test_api_errors_become_safe_messages(ai_status, our_status):
    with pytest.raises(LLMServiceError) as exc_info:
        ask(FakeClient(*[FakeApiError(ai_status) for _ in MODELS]))
    assert exc_info.value.status_code == our_status
    assert "secret" not in exc_info.value.message


def test_missing_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(LLMServiceError) as exc_info:
        ask(None)
    assert exc_info.value.status_code == 503
