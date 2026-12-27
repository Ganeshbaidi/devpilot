# DevPilot

[![CI](https://github.com/Ganeshbaidi/devpilot/actions/workflows/ci.yml/badge.svg)](https://github.com/Ganeshbaidi/devpilot/actions/workflows/ci.yml)

DevPilot is an AI assistant for developers. You give it a public GitHub repo and a coding task, and it finds the files that matter for that task.

It then plans the change, one file at a time. It is in progress: the goal is for DevPilot to also suggest a patch, which a person approves or rejects.

![DevPilot showing the files the AI picked for a task, with the code of one file open](docs/screenshot.png)

## What works today

- Load the file tree of a public GitHub repo
- Describe a task and get up to 8 relevant files, each with a reason
- Open a chosen file and read its code
- Get a step-by-step plan, based on the code in those files

## Planned next

- [ ] Suggest code changes and show them as a diff
- [ ] Approve a change to download a patch, or reject it with a reason
- [ ] Measure the results on 15 test tasks
- [ ] Deploy a live version

## How it works

1. React sends the repo link and task to the FastAPI backend.
2. The backend gets the file list from the GitHub API and removes files that don't help, such as images and `node_modules`.
3. Gemini picks the relevant files from that list and replies in JSON.
4. Pydantic checks the format of the reply, and the backend removes any file that isn't in the repo.
5. React shows the files. You can open any of them to read its code.
6. When you ask for a plan, the backend sends the code of those files to Gemini and drops any step that edits a file it hasn't read.

## Design choices

- **Pick files first.** Sending a whole repo to an LLM is slow and uses many tokens, so DevPilot narrows it down first.
- **Don't trust the AI's answer.** An LLM can invent file names, so every path is checked against the real file list.
- **Have a backup model.** If the first Gemini model is busy or gives a badly formatted answer, DevPilot tries a second one.
- **Never run code from the repo.** DevPilot only reads files.

## Tech stack

| Part | Tools |
| --- | --- |
| Frontend | React 19, Vite, TypeScript and JavaScript |
| Backend | Python, FastAPI, Pydantic, httpx |
| AI | Google Gemini API |
| Quality | pytest, Vitest, Ruff, Biome, GitHub Actions |

## Run it on your computer

You need Python 3.12, Node.js 22 and a [Gemini API key](https://aistudio.google.com/apikey).

### 1. Get the code

```bash
git clone https://github.com/Ganeshbaidi/devpilot.git
cd devpilot
```

### 2. Start the backend

```bash
cd backend
python -m venv venv
```

Activate the virtual environment:

- Windows (PowerShell): `.\venv\Scripts\Activate.ps1`
- macOS or Linux: `source venv/bin/activate`

```bash
pip install -r requirements-dev.txt
cp .env.example .env
```

Add your key to `backend/.env`, then start the server:

```bash
uvicorn main:app --reload
```

The API runs at http://localhost:8000, with a test page at http://localhost:8000/docs.

GitHub allows only 60 requests an hour without a token. To raise the limit, add a `GITHUB_TOKEN` to `backend/.env`.

### 3. Start the frontend

In a second terminal, from the `devpilot` folder:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

## Run the tests

```bash
# in backend/, with the virtual environment active
pytest
ruff check .

# in frontend/
npm test
npm run check
npm run typecheck
```

The tests use fake GitHub and Gemini replies, so they don't need a key.

## Current limits

- Public repos only
- Up to 500 files per repo, and 100 KB per file
- The AI picks files from their names, not their code, so it sometimes includes one that isn't needed
