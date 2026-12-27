import asyncio

from fastapi.testclient import TestClient

import file_selector
import main
from file_selector import FileSelection, SelectedFile, keep_real_files, select_files
from llm_service import LLMServiceError

client = TestClient(main.app)
URL = "https://github.com/octo/demo"


def pick(path):
    return SelectedFile(path=path, reason="Needed")


async def fake_tree(repo_url, github_token=None):
    return {
        "owner": "octo",
        "repo": "demo",
        "branch": "main",
        "files": ["README.md", "src/Login.jsx"],
    }


def test_keep_real_files_drops_made_up_and_repeated_files():
    picked = [pick("src/App.jsx"), pick("src/Fake.jsx"), pick("src/App.jsx")]
    assert keep_real_files(picked, ["README.md", "src/App.jsx"]) == [
        pick("src/App.jsx")
    ]


def test_keep_real_files_has_a_limit():
    paths = [f"file{number}.js" for number in range(20)]
    assert len(keep_real_files([pick(path) for path in paths], paths)) == 8


def test_empty_repo_does_not_call_the_ai():
    assert asyncio.run(select_files("Fix login", [])) == []


def test_endpoint_returns_only_real_files(monkeypatch):
    async def fake_ai(instructions, prompt, schema):
        assert "Fix the login button" in prompt
        assert "src/Login.jsx" in prompt
        return FileSelection(files=[pick("src/Login.jsx"), pick("src/Fake.jsx")])

    monkeypatch.setattr(main, "fetch_repo_tree", fake_tree)
    monkeypatch.setattr(file_selector, "ask_for_json", fake_ai)

    response = client.post(
        "/api/repo/select-files",
        json={"repo_url": URL, "task": "Fix the login button"},
    )
    assert response.status_code == 200
    assert response.json()["files"] == [{"path": "src/Login.jsx", "reason": "Needed"}]


def test_endpoint_shows_ai_errors(monkeypatch):
    async def busy_ai(instructions, prompt, schema):
        raise LLMServiceError(502, "The AI is busy.")

    monkeypatch.setattr(main, "fetch_repo_tree", fake_tree)
    monkeypatch.setattr(file_selector, "ask_for_json", busy_ai)

    response = client.post(
        "/api/repo/select-files",
        json={"repo_url": URL, "task": "Fix the login button"},
    )
    assert response.status_code == 502
    assert response.json() == {"detail": "The AI is busy."}


def test_endpoint_rejects_an_empty_task():
    response = client.post("/api/repo/select-files", json={"repo_url": URL, "task": ""})
    assert response.status_code == 422
