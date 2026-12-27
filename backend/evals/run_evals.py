"""Runs DevPilot on the tasks in tasks.json and saves what happened.

Run it from the backend folder: python -m evals.run_evals
Finished tasks are skipped, so you can stop and start it again.
To test everything from the beginning, delete the evals/results folder.
"""

import asyncio
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path

from dotenv import load_dotenv

from coder import suggest_changes
from file_selector import select_files
from github_service import GitHubServiceError, fetch_repo_tree
from llm_service import LLMServiceError
from planner import plan_task, read_files

HERE = Path(__file__).parent
RESULTS_DIR = HERE / "results"
RESULTS_FILE = RESULTS_DIR / "results.json"


def git(*args: str, folder: Path, text: str | None = None) -> tuple[bool, str]:
    done = subprocess.run(
        ["git", "-c", "core.autocrlf=false", *args],
        cwd=folder,
        input=None if text is None else text.encode(),
        capture_output=True,
    )
    return done.returncode == 0, (done.stdout or done.stderr).decode().strip()


async def run_task(item: dict, repo_folder: Path) -> tuple[dict, str]:
    """Do what the website does: find files, plan, then suggest changes."""
    url = f"https://github.com/{item['repo']}"
    token = os.getenv("GITHUB_TOKEN")
    expected = set(item["expected_files"])
    result = {**item, "error": ""}
    patch = ""
    start = time.monotonic()

    try:
        tree = await fetch_repo_tree(url, github_token=token)
        # This folder holds the expected answers, so the AI must not see it.
        repo_files = [
            path for path in tree["files"] if not path.startswith("backend/evals/")
        ]
        picked = await select_files(item["task"], repo_files)
        result["picked_files"] = [file.path for file in picked]
        result["picked_right_file"] = bool(expected & set(result["picked_files"]))

        plan = await plan_task(
            url, item["task"], result["picked_files"], repo_files, token
        )
        result["extra_files"] = plan.extra_files
        result["plan"] = [step.model_dump() for step in plan.steps]

        if plan.steps:
            files, _ = await read_files(url, [step.path for step in plan.steps], token)
            diffs = await suggest_changes(item["task"], plan.steps, files)
            patch = "".join(diff.diff for diff in diffs)
            changed = [diff.path for diff in diffs]
            result["changed_files"] = changed
            result["changed_right_file"] = bool(expected & set(changed))
        else:
            result["error"] = f"No plan: {plan.summary}"
    except (GitHubServiceError, LLMServiceError) as exc:
        result["error"] = exc.message

    result["seconds"] = round(time.monotonic() - start)
    result["applies"] = False
    if patch:
        result["applies"], message = git(
            "apply", "--check", "-", folder=repo_folder, text=patch
        )
        if not result["applies"]:
            result["error"] = message
    _, result["commit"] = git("rev-parse", "HEAD", folder=repo_folder)
    return result, patch


async def main() -> None:
    load_dotenv(HERE.parent / ".env")
    RESULTS_DIR.mkdir(exist_ok=True)
    tasks = json.loads((HERE / "tasks.json").read_text(encoding="utf-8"))
    results = {}
    if RESULTS_FILE.exists():
        saved = json.loads(RESULTS_FILE.read_text(encoding="utf-8"))
        results = {item["id"]: item for item in saved}

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        for item in tasks:
            if item["id"] in results:
                continue

            repo_folder = Path(temp) / item["repo"].replace("/", "-")
            if not repo_folder.exists():
                url = f"https://github.com/{item['repo']}.git"
                ok, message = git(
                    "clone", "-q", "--depth", "1", url, str(repo_folder), folder=HERE
                )
                if not ok:
                    raise SystemExit(f"Could not download {item['repo']}: {message}")

            result, patch = await run_task(item, repo_folder)
            if patch:
                patch_file = RESULTS_DIR / f"{item['id']:02}.patch"
                patch_file.write_bytes(patch.encode())
            results[item["id"]] = result
            RESULTS_FILE.write_text(
                json.dumps(list(results.values()), indent=2) + "\n", encoding="utf-8"
            )
            right_file = result.get("changed_right_file", False)
            print(
                f"{item['id']:>2}  right file: {right_file}"
                f"  applies: {result['applies']}  {result['seconds']}s"
                f"  {result['error'][:90]}",
                flush=True,
            )

    applied = sum(item["applies"] for item in results.values())
    print(f"\nPatches that apply: {applied} of {len(results)}")


if __name__ == "__main__":
    asyncio.run(main())
