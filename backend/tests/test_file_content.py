import asyncio
import base64

import httpx
import pytest
from fastapi.testclient import TestClient

import main
from github_service import MAX_FILE_BYTES, GitHubServiceError, fetch_file_content

URL = "https://github.com/octo/demo"


def read_file(path="src/App.jsx", status=200, reply=None):
    """Read a file from a fake GitHub that always gives the same reply."""

    async def run():
        transport = httpx.MockTransport(lambda _: httpx.Response(status, json=reply))
        async with httpx.AsyncClient(transport=transport) as fake_client:
            return await fetch_file_content(URL, path, client=fake_client)

    return asyncio.run(run())


def github_file(content: bytes, size=None):
    return {
        "type": "file",
        "size": len(content) if size is None else size,
        "content": base64.b64encode(content).decode(),
    }


def test_returns_the_text_in_the_file():
    text = "const name = 'गणेश'\n"
    assert read_file(reply=github_file(text.encode())) == text


@pytest.mark.parametrize(
    ("status", "reply", "expected"),
    [
        (404, {}, 404),
        (200, [{"type": "file"}], 400),
        (200, github_file(b"", size=MAX_FILE_BYTES + 1), 413),
        (200, github_file(b"\xff\xfe\x00"), 415),
    ],
    ids=["missing", "folder", "too large", "not text"],
)
def test_files_we_cannot_open(status, reply, expected):
    with pytest.raises(GitHubServiceError) as exc_info:
        read_file(status=status, reply=reply)
    assert exc_info.value.status_code == expected


@pytest.mark.parametrize("path", ["../../../user", "src/../../x", "/etc/passwd"])
def test_blocks_unsafe_paths(path):
    with pytest.raises(GitHubServiceError) as exc_info:
        read_file(path=path, reply=github_file(b"secret"))
    assert exc_info.value.status_code == 400


def test_endpoint_returns_the_file(monkeypatch):
    async def fake_fetch(repo_url, path, github_token=None):
        return "hello"

    monkeypatch.setattr(main, "fetch_file_content", fake_fetch)
    response = TestClient(main.app).post(
        "/api/repo/file", json={"repo_url": URL, "path": "README.md"}
    )
    assert response.status_code == 200
    assert response.json() == {"path": "README.md", "content": "hello"}
