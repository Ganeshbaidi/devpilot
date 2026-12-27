import base64
from urllib.parse import quote, urlparse

import httpx

GITHUB_API_BASE = "https://api.github.com"

IGNORED_DIRS = {
    ".git",
    ".next",
    ".pytest_cache",
    ".ruff_cache",
    ".venv",
    "__pycache__",
    "build",
    "coverage",
    "dist",
    "node_modules",
    "venv",
}

IGNORED_FILES = {
    "package-lock.json",
    "pnpm-lock.yaml",
    "poetry.lock",
    "yarn.lock",
}

IGNORED_EXTENSIONS = {
    ".eot",
    ".gif",
    ".ico",
    ".jpeg",
    ".jpg",
    ".mp3",
    ".mp4",
    ".pdf",
    ".png",
    ".pyc",
    ".svg",
    ".ttf",
    ".webp",
    ".woff",
    ".woff2",
    ".zip",
}

MAX_FILES = 500
MAX_FILE_BYTES = 100_000


class GitHubServiceError(Exception):
    """Raised when a GitHub URL is invalid or the GitHub API call fails."""

    def __init__(self, status_code: int, message: str):
        super().__init__(message)
        self.status_code = status_code
        self.message = message


def parse_github_url(repo_url: str) -> tuple[str, str]:
    """Extract (owner, repo) from a GitHub repository URL."""
    cleaned = repo_url.strip()
    parsed = urlparse(cleaned)

    if parsed.scheme not in {"http", "https"} or parsed.netloc.lower() not in {
        "github.com",
        "www.github.com",
    }:
        raise GitHubServiceError(
            400,
            "Please enter a valid GitHub URL like https://github.com/owner/repo",
        )

    parts = [part for part in parsed.path.strip("/").split("/") if part]
    if len(parts) < 2:
        raise GitHubServiceError(
            400,
            "GitHub URL must include both owner and repository name.",
        )

    owner = parts[0]
    repo = parts[1].removesuffix(".git")
    if not owner or not repo:
        raise GitHubServiceError(
            400,
            "GitHub URL must include both owner and repository name.",
        )

    return owner, repo


def should_include_file(path: str) -> bool:
    """Return True if a file path is useful code/config (not junk or binary)."""
    parts = path.split("/")
    filename = parts[-1].lower()

    if any(part in IGNORED_DIRS for part in parts[:-1]):
        return False

    if filename in IGNORED_FILES:
        return False

    if any(filename.endswith(ext) for ext in IGNORED_EXTENSIONS):
        return False

    return True


def _raise_for_github_status(response: httpx.Response, owner: str, repo: str) -> None:
    if response.status_code == 200:
        return

    if response.status_code == 404:
        raise GitHubServiceError(
            404,
            f"Repository '{owner}/{repo}' was not found or is private.",
        )

    if response.status_code == 429 or (
        response.status_code == 403
        and response.headers.get("x-ratelimit-remaining") == "0"
    ):
        raise GitHubServiceError(
            429,
            "GitHub API rate limit reached. Add a GITHUB_TOKEN or try again later.",
        )

    if response.status_code == 403:
        raise GitHubServiceError(
            403,
            f"Access to repository '{owner}/{repo}' was forbidden by GitHub.",
        )

    raise GitHubServiceError(
        502,
        f"GitHub API returned unexpected status {response.status_code}.",
    )


async def fetch_repo_tree(
    repo_url: str,
    github_token: str | None = None,
    client: httpx.AsyncClient | None = None,
) -> dict:
    """Fetch and filter the file tree for a public GitHub repository."""
    owner, repo = parse_github_url(repo_url)

    headers = {"Accept": "application/vnd.github+json"}
    if github_token:
        headers["Authorization"] = f"Bearer {github_token}"

    owns_client = client is None
    active_client = client or httpx.AsyncClient(timeout=15.0)

    try:
        try:
            repo_response = await active_client.get(
                f"{GITHUB_API_BASE}/repos/{owner}/{repo}",
                headers=headers,
                follow_redirects=True,
            )
            _raise_for_github_status(repo_response, owner, repo)
            repo_data = repo_response.json()
            default_branch = repo_data.get("default_branch", "main")

            tree_response = await active_client.get(
                f"{GITHUB_API_BASE}/repos/{owner}/{repo}/git/trees/{default_branch}",
                params={"recursive": "1"},
                headers=headers,
                follow_redirects=True,
            )
            _raise_for_github_status(tree_response, owner, repo)
            tree_data = tree_response.json()
        except httpx.RequestError as exc:
            raise GitHubServiceError(
                502,
                f"Could not reach GitHub API: {exc}",
            ) from exc
    finally:
        if owns_client:
            await active_client.aclose()

    raw_items = tree_data.get("tree", [])
    files = sorted(
        item["path"]
        for item in raw_items
        if item.get("type") == "blob" and should_include_file(item["path"])
    )

    truncated = bool(tree_data.get("truncated")) or len(files) > MAX_FILES
    return {
        "owner": owner,
        "repo": repo,
        "branch": default_branch,
        "files": files[:MAX_FILES],
        "total_files": len(files),
        "truncated": truncated,
    }


def _check_file_path(path: str) -> None:
    """Block paths like ../../user, which could reach other GitHub API pages."""
    if any(part in {"", ".", ".."} for part in path.split("/")):
        raise GitHubServiceError(400, "That file path is not valid.")


async def fetch_file_content(
    repo_url: str,
    path: str,
    github_token: str | None = None,
    client: httpx.AsyncClient | None = None,
) -> str:
    """Return the text inside one file of a public GitHub repository."""
    owner, repo = parse_github_url(repo_url)
    _check_file_path(path)

    headers = {"Accept": "application/vnd.github+json"}
    if github_token:
        headers["Authorization"] = f"Bearer {github_token}"

    active_client = client or httpx.AsyncClient(timeout=15.0)
    try:
        response = await active_client.get(
            f"{GITHUB_API_BASE}/repos/{owner}/{repo}/contents/{quote(path)}",
            headers=headers,
            follow_redirects=True,
        )
    except httpx.RequestError as exc:
        raise GitHubServiceError(502, f"Could not reach GitHub API: {exc}") from exc
    finally:
        if client is None:
            await active_client.aclose()

    if response.status_code == 404:
        raise GitHubServiceError(404, f"File '{path}' was not found.")
    _raise_for_github_status(response, owner, repo)

    data = response.json()
    # GitHub sends a list when the path is a folder.
    if not isinstance(data, dict) or data.get("type") != "file":
        raise GitHubServiceError(400, f"'{path}' is not a file.")

    if data["size"] > MAX_FILE_BYTES:
        limit_kb = MAX_FILE_BYTES // 1000
        raise GitHubServiceError(
            413, f"'{path}' is too large to open (limit {limit_kb} KB)."
        )

    # GitHub sends the file as base64 text, so we turn it back into normal text.
    try:
        return base64.b64decode(data["content"]).decode("utf-8")
    except UnicodeDecodeError as exc:
        raise GitHubServiceError(415, f"'{path}' is not a text file.") from exc
