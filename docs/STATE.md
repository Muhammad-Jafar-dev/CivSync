# CivSync current state

This is the single live status file for the whole project. Update it at every checkpoint (see `docs/RECOVERY.md`). Per-person working notes go in `docs/team/<name>.md`, the task list in `docs/TASKS.md` and decisions in `docs/DECISIONS.md`.

Evidence labels: [CODE] seen in the code, [RUN] a check was executed, [TEAM] a team member said so, [DOC] written in a project document, [PLANNED] not built yet, [UNKNOWN] nobody has confirmed it.

## Identity

| Field | Value |
|---|---|
| Last updated | 1 Jan 2027 (Asia/Karachi) |
| Updated by | Hamza (T-08 feature branch checkpoint) |
| Recorded develop commit | 0311119 (PR #10, live citizen report integration) |
| Recorded main commit | 46dcc69 (Initial project setup) |
| Active phase | Increment 4, officer tasks (T-06) |
| Deadline | FYP-I demo after exams end on 2 January 2027. Exact date not confirmed [DOC: Hamza's demo guide] |

## Where the project stands

**Merged into develop (the team's shared code):**
- Foundation: Django backend with six modules (accounts, configuration, reports, incidents, tasks, ai), all 13 models from the ERD, migrations, Django admin pages for configuration, role permission classes, `/api/health/` [CODE]
- Team demo data version 6 and the `seed_demo` command [CODE]
- React frontend skeleton: routing, API client, Leaflet map, health check page [CODE]
- Hamza's frontend work (T-00, PR #3): login and register pages, token session, role-protected routes, citizen and officer screens, a Postman collection, test cases, a UAT checklist, wireframes, a demo guide and an offline AI classifier experiment (`backend/ai/train.py`) [CODE]
- Accounts API (T-01, PR #4): register, login with an attempt limit, refresh and me [CODE]. Register, login and sign out work with the frontend pages [RUN 27 Dec]
- Category list API (T-02, PR #5), built by Ziafat: active categories A to Z with Other last (WBS 4.2, FR-06, UC-04 action 1.1) [CODE]
- Live category list on the citizen report form (T-08 part 1, PR #6), built by Hamza. It uses the category API and the database ids [CODE]. The submission and tracking UI changes are recorded in the live citizen pages section below.
- Report, incident and task API contract (T-03, PR #8) in `docs/api.md` [DOC]
- Submit report API (T-04, PR #9, 49058cf): `POST /api/reports/` with routing, the one-transaction save and status history (WBS 4.3, UC-04) [CODE]
- My reports and report detail API (T-05, PR #11, ffbb2f5): `GET /api/reports/` and `GET /api/reports/{id}/` with the tasks, the status history and the owner check (WBS 4.3, UC-06) [CODE]
- With T-05, 107 backend tests pass and no migrations are missing [RUN 1 Jan]. On develop 8512c0f, 21 frontend tests and the frontend build passed [RUN 29 Dec]. Latest feature branch checks are below.

**Live citizen pages (T-08 part 2, PR #10):**
- Direct Sign in entry, real accounts, categories and optional device location, T-04 protected submit, and T-05 protected My Reports and detail are connected and browser-verified [RUN 1 Jan].
- A separate demo database verified Streetlights and Other receipt-to-list-to-detail persistence on reload, empty citizen list and HTTP 403 without private data. 42 frontend tests, production build and lint (three existing warnings) passed. All 107 backend tests passed again in a disposable test database with no system check issues [RUN 1 Jan].

**Officer tasks (T-06, `feature/4.5-officer-tasks`)**
- Department list, detail, accept, start/resume and resolve APIs are built [CODE]. Phase 1 (bba2bb9) passed 116 backend tests and verified isolation and pagination with 22 tasks [RUN 1 Jan].
- After integrating PR #10, all 150 backend tests passed on isolated PostgreSQL, including 43 task tests. Three isolated HTTP workflows verified standard numeric text conversion, optional inputs and invalid values. No missing migrations or system check issues. Live HTTP verified two department workflows and citizen tracking. Resume and multi-task completion were tested automatically only [RUN 1 Jan].
- The officer UI was tested with mocks. `TASK_API_READY` remains false [CODE]. The development preview (`/preview/...`) still uses simulated data. Never present the preview as a working, database-backed system.

**Not built yet (the critical path):**
- Citizen confirmation and reopening (T-07) [PLANNED, see `docs/api.md`].
- Remaining T-08 frontend integration of officer tasks and citizen answers [PLANNED].

## Laptop setup

| Member | Status |
|---|---|
| Jafar | Done 25 Dec: health check, admin login, frontend "API connected" [TEAM] |
| Hamza | Local health check and CORS verified [DOC: Hamza's progress note] |
| Ziafat | Accounts 0002 applied and backend tested on 28 Dec [RUN] |

After pulling develop, anyone who has not applied `accounts/0002` runs `python manage.py migrate`. T-02, T-04 and T-05 need no new setup.

## Open decisions

- DEC-020, a new responsibility split (Tasks to Ziafat, AI to Hamza), is **Proposed**. Until it is approved, `docs/CONVENTIONS.md` ownership applies (Tasks with Jafar).

## Exact next actions

1. **T-06 review (Hamza):** review the officer task APIs against the approved request rules in `docs/api.md`.
2. **T-08 (Hamza):** connect the officer task pages after T-06 and the answer buttons after T-07.

## Warnings

- Run `python tools/context_check.py` at the start of a session to see whether this file is out of date.
