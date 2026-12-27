import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from github_service import GitHubServiceError, fetch_repo_tree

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
