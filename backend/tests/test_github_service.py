import asyncio

import httpx
import pytest
from fastapi.testclient import TestClient

import main
from github_service import (
    GitHubServiceError,
    fetch_repo_tree,
    parse_github_url,
    should_include_file,
)

client = TestClient(main.app)


def test_parse_github_url_valid():
    assert parse_github_url("https://github.com/Ganeshbaidi/devpilot") == (
        "Ganeshbaidi",
        "devpilot",
    )
    assert parse_github_url("https://github.com/Ganeshbaidi/devpilot.git/") == (
        "Ganeshbaidi",
        "devpilot",
    )


def test_parse_github_url_invalid():
    with pytest.raises(GitHubServiceError) as exc_info:
        parse_github_url("https://gitlab.com/user/repo")
    assert exc_info.value.status_code == 400

    with pytest.raises(GitHubServiceError) as exc_info:
        parse_github_url("https://github.com/only-owner")
    assert exc_info.value.status_code == 400


def test_should_include_file():
    assert should_include_file("src/App.jsx") is True
    assert should_include_file("backend/main.py") is True
    assert should_include_file("node_modules/react/index.js") is False
    assert should_include_file("frontend/package-lock.json") is False
    assert should_include_file("public/logo.png") is False


def test_fetch_repo_tree_filters_and_sorts():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/repos/Ganeshbaidi/devpilot":
            return httpx.Response(200, json={"default_branch": "master"})
        if request.url.path == "/repos/Ganeshbaidi/devpilot/git/trees/master":
            return httpx.Response(
                200,
                json={
                    "truncated": False,
                    "tree": [
                        {"path": "src", "type": "tree"},
                        {"path": "src/App.jsx", "type": "blob"},
                        {"path": "README.md", "type": "blob"},
                        {"path": "node_modules/vite/index.js", "type": "blob"},
                        {"path": "logo.png", "type": "blob"},
                    ],
                },
            )
        return httpx.Response(404)

    async def run():
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(handler)
        ) as fake_client:
            return await fetch_repo_tree(
                "https://github.com/Ganeshbaidi/devpilot",
                client=fake_client,
            )

    result = asyncio.run(run())
    assert result == {
        "owner": "Ganeshbaidi",
        "repo": "devpilot",
        "branch": "master",
        "files": ["README.md", "src/App.jsx"],
        "total_files": 2,
        "truncated": False,
    }


def test_fetch_repo_tree_not_found():
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(404)

    async def run():
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(handler)
        ) as fake_client:
            return await fetch_repo_tree(
                "https://github.com/Ganeshbaidi/missing-repo",
                client=fake_client,
            )

    with pytest.raises(GitHubServiceError) as exc_info:
        asyncio.run(run())
    assert exc_info.value.status_code == 404


def test_fetch_repo_tree_follows_redirect_for_renamed_repo():
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path.startswith("/repos/Ganeshbaidi/old-name"):
            new_path = path.replace("/repos/Ganeshbaidi/old-name", "/repositories/1")
            return httpx.Response(
                301, headers={"location": f"https://api.github.com{new_path}"}
            )
        if path == "/repositories/1":
            return httpx.Response(200, json={"default_branch": "main"})
        if path == "/repositories/1/git/trees/main":
            return httpx.Response(
                200, json={"tree": [{"path": "README.md", "type": "blob"}]}
            )
        return httpx.Response(404)

    async def run():
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(handler)
        ) as fake_client:
            return await fetch_repo_tree(
                "https://github.com/Ganeshbaidi/old-name",
                client=fake_client,
            )

    result = asyncio.run(run())
    assert result["files"] == ["README.md"]


def test_fetch_repo_tree_rate_limit():
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(403, headers={"x-ratelimit-remaining": "0"})

    async def run():
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(handler)
        ) as fake_client:
            return await fetch_repo_tree(
                "https://github.com/Ganeshbaidi/devpilot",
                client=fake_client,
            )

    with pytest.raises(GitHubServiceError) as exc_info:
        asyncio.run(run())
    assert exc_info.value.status_code == 429


def test_repo_tree_endpoint_empty_url_returns_422():
    response = client.post("/api/repo/tree", json={"repo_url": ""})
    assert response.status_code == 422


def test_repo_tree_endpoint_success(monkeypatch):
    async def fake_fetch(repo_url: str, github_token: str | None = None):
        return {
            "owner": "Ganeshbaidi",
            "repo": "devpilot",
            "branch": "main",
            "files": ["README.md"],
            "total_files": 1,
            "truncated": False,
        }

    monkeypatch.setattr(main, "fetch_repo_tree", fake_fetch)

    response = client.post(
        "/api/repo/tree",
        json={"repo_url": "https://github.com/Ganeshbaidi/devpilot"},
    )
    assert response.status_code == 200
    assert response.json()["files"] == ["README.md"]


def test_repo_tree_endpoint_error(monkeypatch):
    async def fake_fetch(repo_url: str, github_token: str | None = None):
        raise GitHubServiceError(404, "Repository not found.")

    monkeypatch.setattr(main, "fetch_repo_tree", fake_fetch)

    response = client.post(
        "/api/repo/tree",
        json={"repo_url": "https://github.com/Ganeshbaidi/nope"},
    )
    assert response.status_code == 404
    assert response.json() == {"detail": "Repository not found."}
