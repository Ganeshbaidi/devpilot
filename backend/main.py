import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from coder import suggest_changes
from file_selector import MAX_SELECTED_FILES, select_files
from github_service import (
    GitHubServiceError,
    fetch_file_content,
    fetch_repo_tree,
)
from limits import limit_body_size, limit_visitor
from llm_service import LLMServiceError
from planner import PlanStep, plan_task, read_files

# Read secrets such as GEMINI_API_KEY from backend/.env.
load_dotenv(Path(__file__).with_name(".env"))


def get_allowed_origins() -> list[str]:
    """The websites that may call this backend, separated by commas in the setting."""
    origins = os.getenv("ALLOWED_ORIGINS") or "http://localhost:5173"
    return [origin.strip().rstrip("/") for origin in origins.split(",")]


app = FastAPI(title="DevPilot API")

# Added before CORS, so the browser can still read its error messages.
app.middleware("http")(limit_body_size)

# Allow our React site to call this backend from the browser.
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_allowed_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class RepoTreeRequest(BaseModel):
    repo_url: str = Field(..., min_length=1, description="Public GitHub repository URL")


class SelectFilesRequest(RepoTreeRequest):
    task: str = Field(..., min_length=5, max_length=1000, description="Coding task")


class PlanRequest(SelectFilesRequest):
    paths: list[str] = Field(..., min_length=1, max_length=MAX_SELECTED_FILES)


class ChangesRequest(SelectFilesRequest):
    steps: list[PlanStep] = Field(..., min_length=1, max_length=20)
    # Filled in only when the user rejects a suggestion and asks for a new one.
    feedback: str = Field("", max_length=1000)
    previous_patch: str = Field("", max_length=200_000)


class FileContentRequest(RepoTreeRequest):
    path: str = Field(..., min_length=1, max_length=500, description="File path")


@app.get("/")
def read_root():
    return {"message": "DevPilot backend is running"}


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/api/repo/tree", dependencies=[Depends(limit_visitor)])
async def get_repo_tree(payload: RepoTreeRequest):
    github_token = os.getenv("GITHUB_TOKEN")
    try:
        return await fetch_repo_tree(payload.repo_url, github_token=github_token)
    except GitHubServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@app.post("/api/repo/select-files", dependencies=[Depends(limit_visitor)])
async def select_repo_files(payload: SelectFilesRequest):
    github_token = os.getenv("GITHUB_TOKEN")
    try:
        tree = await fetch_repo_tree(payload.repo_url, github_token=github_token)
        files = await select_files(payload.task, tree["files"])
    except (GitHubServiceError, LLMServiceError) as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    return {
        "owner": tree["owner"],
        "repo": tree["repo"],
        "branch": tree["branch"],
        "task": payload.task,
        "files": files,
    }


@app.post("/api/repo/file", dependencies=[Depends(limit_visitor)])
async def get_file_content(payload: FileContentRequest):
    github_token = os.getenv("GITHUB_TOKEN")
    try:
        content = await fetch_file_content(
            payload.repo_url, payload.path, github_token=github_token
        )
    except GitHubServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    return {"path": payload.path, "content": content}


@app.post("/api/repo/plan", dependencies=[Depends(limit_visitor)])
async def plan_change(payload: PlanRequest):
    github_token = os.getenv("GITHUB_TOKEN")
    try:
        tree = await fetch_repo_tree(payload.repo_url, github_token=github_token)
        return await plan_task(
            payload.repo_url, payload.task, payload.paths, tree["files"], github_token
        )
    except (GitHubServiceError, LLMServiceError) as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@app.post("/api/repo/changes", dependencies=[Depends(limit_visitor)])
async def suggest_code_changes(payload: ChangesRequest):
    github_token = os.getenv("GITHUB_TOKEN")
    paths = [step.path for step in payload.steps]
    try:
        files, _ = await read_files(payload.repo_url, paths, github_token)
        diffs = await suggest_changes(
            payload.task,
            payload.steps,
            files,
            feedback=payload.feedback,
            previous_patch=payload.previous_patch,
        )
    except (GitHubServiceError, LLMServiceError) as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    changed = {diff.path for diff in diffs}
    unchanged = [path for path in dict.fromkeys(paths) if path not in changed]
    return {"changes": diffs, "unchanged_files": unchanged}
