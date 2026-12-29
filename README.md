# DevPilot

[![CI](https://github.com/Ganeshbaidi/devpilot/actions/workflows/ci.yml/badge.svg)](https://github.com/Ganeshbaidi/devpilot/actions/workflows/ci.yml)

DevPilot is an AI assistant for developers. You give it a public GitHub repo and a coding task, and it finds the files that matter for that task.

It then plans the change and suggests the code as a diff. You approve it to download a patch, or reject it with a reason and DevPilot tries again. It never changes the repo itself.

**[Try it live](https://devpilot-ganesh.onrender.com)**. The free server sleeps when nobody uses it, so the first visit can take about a minute.

![DevPilot showing the AI-picked files, the plan and the suggested code change for a task](docs/screenshot.png)

## What works today

- Load the file tree of a public GitHub repo
- Describe a task and get up to 8 relevant files, each with a reason
- Open a chosen file and read its code
- Get a step-by-step plan, based on the code in those files
- Get suggested code changes, shown as a diff
- Approve the changes to download a patch, or reject them with a reason and get a new suggestion

## Planned next

- [ ] Review by hand whether the 15 test patches do what was asked

## How it works

1. React sends the repo link and task to the FastAPI backend.
2. The backend gets the file list from the GitHub API and removes files that don't help, such as images and `node_modules`.
3. Gemini picks the relevant files from that list and replies in JSON.
4. Pydantic checks the format of the reply, and the backend removes any file that isn't in the repo.
5. React shows the files. You can open any of them to read its code.
6. When you ask for a plan, the backend sends the code of those files to Gemini and drops any step that edits a file it hasn't read. If Gemini needs another file, the backend reads it and asks for the plan once more.
7. For the code, Gemini returns small find-and-replace edits. The backend checks that each one matches the file exactly once, then builds the diff with Python's `difflib`.
8. If you reject the changes, Gemini gets its last suggestion and your reason, and tries again.

## Results

I ran DevPilot once on 15 small tasks in 3 public repos:

- **15 of 15** patches apply with `git apply`.
- **9 of 10** keep the repo's own tests passing. The other 5 are for a repo without tests.

I am still reviewing by hand whether each patch does what was asked. A patch that applies can still be wrong, so a person approves every change. See [the tasks, patches and method](backend/evals/README.md).

## Design choices

- **Pick files first.** Sending a whole repo to an LLM is slow and uses many tokens, so DevPilot narrows it down first.
- **Don't trust the AI's answer.** An LLM can invent file names, so every path is checked against the real file list.
- **Have a backup model.** If the first Gemini model is busy or gives a badly formatted answer, DevPilot tries a second one.
- **Build the diff in Python.** An LLM often gets line numbers wrong in a diff, so it only suggests edits. The tests check the diffs with real `git apply`.
- **Never run code from the repo.** DevPilot only reads files.

## Safety

- API keys stay in the backend and out of Git.
- Each visitor can send 60 requests an hour, and the app makes at most 300 AI calls a day.
- Large requests, large files and unsafe file paths are refused.
- Code from a repo is treated as data. Hidden instructions in it could still mislead the AI, so its answers are checked and a person reviews every change.
- Code from a repo is never run.

## Tech stack

| Part | Tools |
| --- | --- |
| Frontend | React 19, Vite, TypeScript and JavaScript |
| Backend | Python, FastAPI, Pydantic, httpx |
| AI | Google Gemini API |
| Quality | pytest, Vitest, Ruff, Biome, GitHub Actions |
| Hosting | Render, set up in [render.yaml](render.yaml) |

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
- The AI picks files from their names, not their code, so it can include one that isn't needed or miss one that is. The planning step can ask for up to 4 more files
