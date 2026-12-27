import asyncio

import pytest
from fastapi.testclient import TestClient

import coder
import main
from coder import BadEditError, CodeChanges, Edit, FileEdits, apply_edits
from llm_service import LLMServiceError
from planner import PlanStep

STEPS = [PlanStep(path="a.js", action="edit", change="Rename it")]
FILES = {"a.js": "const a = 1\n"}
GOOD_EDIT = Edit(old_text="const a", new_text="const b")
BAD_EDIT = Edit(old_text="not in the file", new_text="x")


def answer(*edits, path="a.js"):
    return CodeChanges(files=[FileEdits(path=path, edits=list(edits))])


def use_fake_ai(monkeypatch, *answers):
    replies = list(answers)
    prompts = []

    async def fake_ai(instructions, prompt, schema):
        prompts.append(prompt)
        return replies.pop(0)

    monkeypatch.setattr(coder, "ask_for_json", fake_ai)
    return prompts


def test_apply_edits():
    assert apply_edits("a.js", FILES["a.js"], [GOOD_EDIT]) == "const b = 1\n"


def test_apply_edits_keeps_windows_line_endings():
    edit = Edit(old_text="a\nb", new_text="a\nc")
    assert apply_edits("a.js", "a\r\nb\r\n", [edit]) == "a\r\nc\r\n"


def test_apply_edits_makes_a_new_file():
    edit = Edit(old_text="", new_text="hello\n")
    assert apply_edits("new.js", None, [edit]) == "hello\n"


@pytest.mark.parametrize("old_text", ["missing", "a", ""])
def test_apply_edits_needs_exactly_one_match(old_text):
    with pytest.raises(BadEditError):
        apply_edits("a.js", "a a\n", [Edit(old_text=old_text, new_text="b")])


def test_asks_again_after_a_bad_edit(monkeypatch):
    prompts = use_fake_ai(monkeypatch, answer(BAD_EDIT), answer(GOOD_EDIT))
    diffs = asyncio.run(coder.suggest_changes("Rename a", STEPS, FILES))
    assert "-const a = 1\n+const b = 1\n" in diffs[0].diff
    assert "found 0 times" in prompts[1]


@pytest.mark.parametrize(
    "bad_answer",
    [answer(BAD_EDIT), answer(GOOD_EDIT, path="other.js"), CodeChanges(files=[])],
    ids=["text not found", "file not in plan", "no changes"],
)
def test_gives_up_after_two_bad_answers(monkeypatch, bad_answer):
    use_fake_ai(monkeypatch, bad_answer, bad_answer)
    with pytest.raises(LLMServiceError) as exc_info:
        asyncio.run(coder.suggest_changes("Rename a", STEPS, FILES))
    assert exc_info.value.status_code == 502


def test_will_not_edit_a_file_it_could_not_read():
    with pytest.raises(LLMServiceError) as exc_info:
        asyncio.run(coder.suggest_changes("Rename a", STEPS, {}))
    assert exc_info.value.status_code == 422


def test_sends_the_reason_when_the_user_rejects(monkeypatch):
    prompts = use_fake_ai(monkeypatch, answer(GOOD_EDIT), answer(GOOD_EDIT))
    asyncio.run(coder.suggest_changes("Rename a", STEPS, FILES))
    asyncio.run(
        coder.suggest_changes(
            "Rename a", STEPS, FILES, feedback="Use c", previous_patch="+const b"
        )
    )
    assert "rejected" not in prompts[0]
    assert "Use c" in prompts[1]
    assert "+const b" in prompts[1]


def test_changes_endpoint(monkeypatch):
    async def fake_read(repo_url, paths, github_token):
        return {"a.js": "const a = 1\n", "b.js": "b\n"}, []

    monkeypatch.setattr(main, "read_files", fake_read)
    use_fake_ai(monkeypatch, answer(GOOD_EDIT))
    steps = [
        {"path": path, "action": "edit", "change": "Rename it"}
        for path in ["a.js", "b.js"]
    ]
    response = TestClient(main.app).post(
        "/api/repo/changes",
        json={
            "repo_url": "https://github.com/octo/demo",
            "task": "Rename a",
            "steps": steps,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["changes"][0]["path"] == "a.js"
    assert body["unchanged_files"] == ["b.js"]
