import asyncio

import pytest
from fastapi.testclient import TestClient

import main
import planner
from github_service import GitHubServiceError
from llm_service import LLMServiceError
from planner import Plan, PlanStep, make_plan, read_files

URL = "https://github.com/octo/demo"


def step(path, action="edit"):
    return PlanStep(path=path, action=action, change="Change it")


def use_fake_github(monkeypatch, replies):
    async def fake_fetch(repo_url, path, github_token=None):
        reply = replies[path]
        if isinstance(reply, Exception):
            raise reply
        return reply

    monkeypatch.setattr(planner, "fetch_file_content", fake_fetch)


def use_fake_ai(monkeypatch, steps):
    prompts = []

    async def fake_ai(instructions, prompt, schema):
        prompts.append(prompt)
        return Plan(summary="Do it", steps=steps)

    monkeypatch.setattr(planner, "ask_for_json", fake_ai)
    return prompts


def test_read_files_skips_files_it_cannot_use(monkeypatch):
    replies = {
        "a.js": "code",
        "big.js": GitHubServiceError(413, "Too large"),
        "long.js": "x" * planner.MAX_TOTAL_CHARS,
    }
    use_fake_github(monkeypatch, replies)
    files, skipped = asyncio.run(read_files(URL, ["a.js", "big.js", "long.js", "a.js"]))
    assert files == {"a.js": "code"}
    assert skipped == ["big.js", "long.js"]


def test_read_files_stops_on_rate_limit(monkeypatch):
    use_fake_github(monkeypatch, {"a.js": GitHubServiceError(429, "Limit")})
    with pytest.raises(GitHubServiceError) as exc_info:
        asyncio.run(read_files(URL, ["a.js"]))
    assert exc_info.value.status_code == 429


def test_make_plan_sends_code_and_drops_unread_files(monkeypatch):
    prompts = use_fake_ai(
        monkeypatch, [step("a.js"), step("unread.js"), step("new.js", "create")]
    )
    plan = asyncio.run(make_plan("Fix login", {"a.js": "const a = 1"}))
    assert [item.path for item in plan.steps] == ["a.js", "new.js"]
    assert "Fix login" in prompts[0]
    assert "const a = 1" in prompts[0]


def test_make_plan_fails_when_no_step_is_usable(monkeypatch):
    use_fake_ai(monkeypatch, [step("unread.js")])
    with pytest.raises(LLMServiceError) as exc_info:
        asyncio.run(make_plan("Fix login", {"a.js": "code"}))
    assert exc_info.value.status_code == 502


def test_make_plan_needs_at_least_one_file():
    with pytest.raises(LLMServiceError) as exc_info:
        asyncio.run(make_plan("Fix login", {}))
    assert exc_info.value.status_code == 422


def test_plan_endpoint(monkeypatch):
    use_fake_github(monkeypatch, {"a.js": "code"})
    use_fake_ai(monkeypatch, [step("a.js")])
    response = TestClient(main.app).post(
        "/api/repo/plan",
        json={"repo_url": URL, "task": "Fix login", "paths": ["a.js"]},
    )
    assert response.status_code == 200
    assert response.json() == {
        "summary": "Do it",
        "steps": [{"path": "a.js", "action": "edit", "change": "Change it"}],
        "skipped_files": [],
    }
