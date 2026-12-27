import asyncio

import pytest
from fastapi.testclient import TestClient

import main
import planner
from github_service import GitHubServiceError
from llm_service import LLMServiceError
from planner import PlanAnswer, PlanStep, make_plan, plan_task, read_files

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


def use_fake_ai(monkeypatch, *answers):
    """Each answer is (steps, needed_files)."""
    replies = list(answers)
    prompts = []

    async def fake_ai(instructions, prompt, schema):
        prompts.append(prompt)
        steps, needed_files = replies.pop(0)
        return PlanAnswer(summary="Do it", steps=steps, needed_files=needed_files)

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


def test_make_plan_keeps_only_usable_steps(monkeypatch):
    steps = [step("a.js"), step("made-up.js"), step("new.js", "create")]
    prompts = use_fake_ai(monkeypatch, (steps, []))
    plan, needed = asyncio.run(
        make_plan("Fix login", {"a.js": "const a = 1"}, ["a.js"])
    )
    assert [item.path for item in plan.steps] == ["a.js", "new.js"]
    assert needed == []
    assert "Fix login" in prompts[0]
    assert "const a = 1" in prompts[0]


@pytest.mark.parametrize(
    "answer",
    [
        ([], ["b.js", "made-up.js"]),
        ([step("b.js")], []),
        ([step("b.js", "create")], []),
    ],
    ids=["asks for file", "edits unread file", "creates existing file"],
)
def test_reads_the_missing_file_and_plans_again(monkeypatch, answer):
    use_fake_github(monkeypatch, {"a.js": "code a", "b.js": "code b"})
    prompts = use_fake_ai(monkeypatch, answer, ([step("b.js")], []))
    result = asyncio.run(plan_task(URL, "Fix login", ["a.js"], ["a.js", "b.js"]))
    assert [item.path for item in result.steps] == ["b.js"]
    assert result.extra_files == ["b.js"]
    assert "code b" not in prompts[0]
    assert "code b" in prompts[1]


def test_plan_needs_at_least_one_file(monkeypatch):
    use_fake_github(monkeypatch, {"a.js": GitHubServiceError(404, "Missing")})
    with pytest.raises(LLMServiceError) as exc_info:
        asyncio.run(plan_task(URL, "Fix login", ["a.js"], []))
    assert exc_info.value.status_code == 422


def test_plan_endpoint(monkeypatch):
    async def fake_tree(repo_url, github_token=None):
        return {"files": ["a.js"]}

    monkeypatch.setattr(main, "fetch_repo_tree", fake_tree)
    use_fake_github(monkeypatch, {"a.js": "code"})
    use_fake_ai(monkeypatch, ([step("a.js")], []))
    response = TestClient(main.app).post(
        "/api/repo/plan",
        json={"repo_url": URL, "task": "Fix login", "paths": ["a.js"]},
    )
    assert response.status_code == 200
    assert response.json() == {
        "summary": "Do it",
        "steps": [{"path": "a.js", "action": "edit", "change": "Change it"}],
        "skipped_files": [],
        "extra_files": [],
    }
