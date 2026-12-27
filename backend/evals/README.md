# How well does DevPilot work?

DevPilot was run once on 15 small coding tasks in 3 public repos, on 27 December 2026. The tasks were written before the run, and no patch was edited or run again.

| Question | Result |
| --- | --- |
| Did it change the expected file? | 15 of 15 |
| Does the patch apply with `git apply`? | 15 of 15 |
| Do the repo's own tests still pass? | 9 of the 10 patches in repos that have tests |
| Does it do what the task asked? | Being reviewed by hand |

## What the numbers mean

- **Patches should apply.** DevPilot checks that each edit matches the file exactly once before it builds a patch. So 15 of 15 shows that this check works, not that the code is right.
- **The failure is a common one.** In task 14, the AI added icons to the file tree but didn't update a test that looks for the old text.
- **This is a small, easy test.** The tasks are short and the repos have 60 files or fewer. Results on large repos will probably be worse.

## Results

| # | Repo | Task | Applies | Repo's tests after the patch | Code | Does the task |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | todo-react | Stop the user from adding an empty task | Yes | No tests; builds | [patch](results/01.patch) | Not yet |
| 2 | todo-react | When the user edits a task, fill the text box with the current name | Yes | No tests; builds | [patch](results/02.patch) | Not yet |
| 3 | todo-react | Add a Clear completed button that removes all completed tasks | Yes | No tests; builds | [patch](results/03.patch) | Not yet |
| 4 | todo-react | Save the tasks in local storage so they are still there after a page refresh | Yes | No tests; builds | [patch](results/04.patch) | Not yet |
| 5 | todo-react | Ask the user to confirm before a task is deleted | Yes | No tests; builds | [patch](results/05.patch) | Not yet |
| 6 | slugify | Add a maxLength option that limits how many characters the slug can have | Yes | Pass | [patch](results/06.patch) | Not yet |
| 7 | slugify | Replace the % sign with the word percent by default | Yes | Pass | [patch](results/07.patch) | Not yet |
| 8 | slugify | Throw a TypeError when the separator option is not a string | Yes | Pass | [patch](results/08.patch) | Not yet |
| 9 | slugify | Add a has(slug) method to the counter function that tells if a slug was already returned | Yes | Pass | [patch](results/09.patch) | Not yet |
| 10 | slugify | Add a test for a string that has only spaces | Yes | Pass | [patch](results/10.patch) | Not yet |
| 11 | devpilot | Add a Copy button that copies a suggested diff to the clipboard | Yes | Pass | [patch](results/11.patch) | Not yet |
| 12 | devpilot | Show how many characters the user has typed under the task box | Yes | Pass | [patch](results/12.patch) | Not yet |
| 13 | devpilot | Remember the last repo URL so it is filled in after a page refresh | Yes | Pass | [patch](results/13.patch) | Not yet |
| 14 | devpilot | Show a different icon for folders and files in the file tree | Yes | **1 fails** | [patch](results/14.patch) | Not yet |
| 15 | devpilot | Check the backend status again every 30 seconds | Yes | Pass | [patch](results/15.patch) | Not yet |

Repos: [mdn/todo-react](https://github.com/mdn/todo-react), [sindresorhus/slugify](https://github.com/sindresorhus/slugify) and [Ganeshbaidi/devpilot](https://github.com/Ganeshbaidi/devpilot). The exact commit used for each task is in [results.json](results/results.json).

## Run it yourself

From the `backend` folder, with the virtual environment active and your key in `.env`:

```bash
python -m evals.run_evals
```

Finished tasks are skipped. To run them all again, delete `evals/results` first. AI answers vary, so your results may differ.

The script checks the files and `git apply`. The repos' own tests were run separately, in temporary copies.
