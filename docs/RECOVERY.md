# Starting, pausing and recovering a work session

Anyone who starts working, whether a team member or an assistant helping them, follows this file. It lets work continue after a break, a crash or a hand-over without re-explaining the project.

## 1. Start of a session

1. Read `docs/STATE.md`, then your own `docs/team/<name>.md`, then `docs/TASKS.md`.
2. Run the read-only check from the project root:
   ```
   python tools/context_check.py
   ```
   It shows the branch, the commit, uncommitted files, and whether `docs/STATE.md` is older than the code.
3. If develop moved since your last pull, check what came in. The check prints these hints as well:

   | If the change includes | Run (in `backend` with the venv active, or in `frontend`) |
   |---|---|
   | a new file in a `migrations` folder | `python manage.py migrate` |
   | `requirements.txt` | `pip install -r requirements.txt` |
   | `package.json` or `package-lock.json` | `npm install` |
   | `demo_data.json` | `python manage.py seed_demo` |
4. Read only the context you need for the task: `docs/DECISIONS.md` for rules, `docs/context/SYSTEM.md` for code and API, `docs/context/PROJECT.md` for scope and workflows.
5. Compare the notes with the real code. **The code decides what exists. Approved decisions decide what should exist.** If they disagree, say so and fix the notes.

## 2. Checkpoint (during work)

Update your `docs/team/<name>.md` "Current work" section when you:
- start a task (write the goal and the plan first)
- finish a function, an endpoint or a screen
- make a decision or change an API field
- find a blocker or fix an important bug
- stop working, even for a short break

A checkpoint is 3 to 8 lines: the task ID, what is done, what is unfinished, the files touched, and the exact next step. Commit it with the code on your feature branch.

## 3. Hand-over (planned switch)

Before switching to another person or assistant:
1. Write a checkpoint.
2. List anything uncommitted (`git status`), and commit or clearly note it.
3. Note any command whose result you didn't see, for example a migration that was interrupted.
4. Write one line that says exactly where to continue: file, function and next step.

## 4. Recovery (the previous session stopped suddenly)

Assume the last checkpoint may be out of date.
1. Read `docs/STATE.md` and the member's `docs/team/<name>.md`. Note the last recorded task and next step.
2. Inspect the real state, **read-only**:
   ```
   git branch --show-current
   git log --oneline -5
   git status
   git diff --stat
   git diff --staged --stat
   ```
3. Open the changed files. Look for half-written functions, missing imports and unfinished tests.
4. Run the safe checks: `python manage.py test` and `python manage.py makemigrations --check --dry-run` in `backend`, and `node --test tests/*.test.mjs` and `npm run build` in `frontend`.
5. Decide what was finished and what wasn't. Write a new checkpoint with what you found.
6. Continue the same task. If the intent is unclear and a wrong guess would be costly, ask the member.

**Never:**
- discard uncommitted changes (`git restore`, `git reset --hard`, `git checkout .`) without the member's OK
- re-run a command that may already have changed the database, just because you didn't see its result
- overwrite a file because a note looks out of date. Check the code first

## 5. Stale notes

The notes are stale when:
- the commit recorded in `docs/STATE.md` differs from develop
- there are uncommitted code changes newer than the last checkpoint
- a task marked "not built" already has code, or the other way round

Fix the affected file only. Don't rewrite everything.
