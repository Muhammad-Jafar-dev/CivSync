# CivSync team and coordination

## Members

| Member | Student ID | Main role | Builds (`CONVENTIONS.md`, DEC-020) |
|---|---|---|---|
| Muhammad Jafar Nawaz | 56474 | Project lead, architect, integration owner | `backend/reports`, `backend/incidents`; owns `settings.py`, `civsync/urls.py`, `requirements.txt` |
| Ziafat Hussain | 55062 | Backend developer, testing lead | `backend/accounts`, `backend/configuration`, `backend/tasks`, Django admin, seed data, tests, permission tests |
| Hamza Shahid | 54523 | Frontend developer, UI designer | Everything in `frontend/`, `backend/ai`; owns `package.json` and `package-lock.json` |

Supervisor: Mr. Abu Zhar. Programme: BSSE, Riphah International University, Islamabad.

**Integration owner:** Jafar. He keeps `docs/STATE.md` and `docs/TASKS.md` current after each merge and decides the order of merges.

## Shared resources (one owner each)

| Resource | Owner | Rule |
|---|---|---|
| Models and migrations of an app | Owner of that app | Announce a model change in the group chat first. Small separate PR. Never edit a merged migration |
| `backend/civsync/settings.py`, `urls.py`, `requirements.txt` | Jafar | Ask before changing |
| `frontend/package.json`, lock file, `src/api/client.ts`, `App.tsx` routes | Hamza | Ask before changing |
| `docs/api.md` (API contract) | Endpoint builder and Hamza together | An endpoint is agreed here before it is built. A change after agreement must be announced |
| `demo_data.json` and `seed_demo` | Ziafat | Changes go through a PR. Everyone runs `seed_demo` after pulling it |
| `docs/STATE.md`, `docs/TASKS.md`, `docs/DECISIONS.md` | Jafar | Others may add lines in a PR. Jafar resolves conflicts |
| `docs/team/<name>.md` | That member | Each person edits only their own file |

## Who can work at the same time

| In parallel (safe) | In sequence (wait) |
|---|---|
| T-00 to T-08 are done for core integration. T-09 permission tests (Ziafat) remain | T-10 technical dry run verified; team rehearsal remains |
| Frontend live login and category list are done (T-01, PR #6); T-04 submission and T-05 tracking frontend verified on feature/4.9-report-integration (PR #10). Frontend live officer tasks (T-08, Hamza) connected and browser-verified on feature/4.10-officer-integration | Citizen answer buttons connected and live-verified on feature/4.10-officer-integration |

Likely conflict points: `backend/civsync/urls.py` (each module's prefix is already there, so it shouldn't need editing), `frontend/src/App.tsx`, and the doc files listed above.

## Review pairs

Jafar reviews Hamza, Hamza reviews Ziafat, Ziafat reviews Jafar.

## Keeping three laptops in sync

1. Start of each work session: `git switch develop`, then `git pull`. Then check whether you need `migrate`, `pip install -r requirements.txt`, `npm install` or `seed_demo` (see `docs/RECOVERY.md`, step 3).
2. Start a task: `git switch -c feature/<WBS>-<name>`.
3. Work, commit often, and update your own `docs/team/<name>.md` in the same branch.
4. Before the PR: `git switch develop`, `git pull`, `git switch feature/...`, `git merge develop --no-edit`, then run the tests.
5. Push, open a PR into develop, get it reviewed, merge, delete the branch.
6. After a merge, the integration owner updates `docs/STATE.md` and `docs/TASKS.md`.

Nothing travels between laptops by itself. Files, including these docs, reach the other laptops only through GitHub: commit, push, PR, merge, pull.

**Unfinished work** stays on your feature branch. Push the branch (without opening a PR) if you want a backup. Never put unfinished work on develop.

## One member, two assistants

If you switch between two AI assistants on the same task:
- use the same project folder and the same branch, so the uncommitted changes stay in place
- never run both assistants on the same task at the same time
- before switching, say HANDOVER to the current assistant. If it stopped suddenly, say RECOVER to the new one (see `docs/RECOVERY.md`)
