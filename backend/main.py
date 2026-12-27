import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from file_selector import MAX_SELECTED_FILES, select_files
from github_service import (
    GitHubServiceError,
    fetch_file_content,
    fetch_repo_tree,
)
from llm_service import LLMServiceError
from planner import make_plan, read_files

# Read secrets such as GEMINI_API_KEY from backend/.env.
load_dotenv(Path(__file__).with_name(".env"))

app = FastAPI(title="DevPilot API")

# Allow the React (Vite) dev server to call this backend from the browser.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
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


class FileContentRequest(RepoTreeRequest):
    path: str = Field(..., min_length=1, max_length=500, description="File path")


@app.get("/")
def read_root():
    return {"message": "DevPilot backend is running"}


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/api/repo/tree")
async def get_repo_tree(payload: RepoTreeRequest):
    github_token = os.getenv("GITHUB_TOKEN")
    try:
        return await fetch_repo_tree(payload.repo_url, github_token=github_token)
    except GitHubServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@app.post("/api/repo/select-files")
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


@app.post("/api/repo/file")
async def get_file_content(payload: FileContentRequest):
    github_token = os.getenv("GITHUB_TOKEN")
    try:
        content = await fetch_file_content(
            payload.repo_url, payload.path, github_token=github_token
        )
    except GitHubServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    return {"path": payload.path, "content": content}


@app.post("/api/repo/plan")
async def plan_change(payload: PlanRequest):
    github_token = os.getenv("GITHUB_TOKEN")
    try:
        files, skipped = await read_files(payload.repo_url, payload.paths, github_token)
        plan = await make_plan(payload.task, files)
    except (GitHubServiceError, LLMServiceError) as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    return {"summary": plan.summary, "steps": plan.steps, "skipped_files": skipped}
