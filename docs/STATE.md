# CivSync current state

This is the single live status file for the whole project. Update it at every checkpoint (see `docs/RECOVERY.md`). Per-person working notes go in `docs/team/<name>.md`, the task list in `docs/TASKS.md` and decisions in `docs/DECISIONS.md`.

Evidence labels: [CODE] seen in the code, [RUN] a check was executed, [TEAM] a team member said so, [DOC] written in a project document, [PLANNED] not built yet, [UNKNOWN] nobody has confirmed it.

## Identity

| Field | Value |
|---|---|
| Last updated | 1 Jan 2027 (Asia/Karachi) |
| Updated by | Jafar |
| Recorded develop commit | ba09b4f (Merge pull request #8, T-03 API contract) |
| Recorded main commit | 46dcc69 (Initial project setup) |
| Active phase | Increment 3, my reports (T-05) |
| Deadline | FYP-I demo after exams end on 2 January 2027. Exact date not confirmed [DOC: Hamza's demo guide] |

## Where the project stands

**Merged into develop (the team's shared code):**
- Foundation: Django backend with six modules (accounts, configuration, reports, incidents, tasks, ai), all 13 models from the ERD, migrations, Django admin pages for configuration, role permission classes, `/api/health/` [CODE]
- Team demo data version 6 and the `seed_demo` command [CODE]
- React frontend skeleton: routing, API client, Leaflet map, health check page [CODE]
- Hamza's frontend work (T-00, PR #3): login and register pages, token session, role-protected routes, citizen and officer screens, a Postman collection, test cases, a UAT checklist, wireframes, a demo guide and an offline AI classifier experiment (`backend/ai/train.py`) [CODE]
- Accounts API (T-01, PR #4): register, login with an attempt limit, refresh and me [CODE]. Register, login and sign out work with the frontend pages [RUN 27 Dec]
- Category list API (T-02, PR #5), built by Ziafat: active categories A to Z with Other last (WBS 4.2, FR-06, UC-04 action 1.1) [CODE]
- Live category list on the citizen report form (T-08 part 1, PR #6), built by Hamza. It uses the category API and the database ids [CODE]. The form does not submit reports yet (T-08)
- Report, incident and task API contract (T-03, PR #8) in `docs/api.md` [DOC]
- Submit report API (T-04, branch `feature/4.3-submit-report`): `POST /api/reports/` with routing, the one-transaction save and status history (WBS 4.3, UC-04) [CODE]
- With T-04, 84 backend tests pass and no migrations are missing [RUN 1 Jan]. On develop 8512c0f, 21 frontend tests and the frontend build pass [RUN 29 Dec]. The frontend has not changed since

The citizen and officer screens run in a **development preview with simulated data** (`/preview/...`). The real report form loads its categories from the backend. Everything else on these screens is not connected yet. The submit report API exists (T-04). The other report and task APIs do not exist [CODE]. Never present the preview as a working, database-backed system.

**Not built yet (the critical path):**
- My reports, officer tasks, and confirm or reopen APIs (T-05 to T-07) [PLANNED, contract agreed in T-03, see `docs/api.md`]
- Frontend live connection to the report and task APIs (T-08) [PLANNED]

## Laptop setup

| Member | Status |
|---|---|
| Jafar | Done 25 Dec: health check, admin login, frontend "API connected" [TEAM] |
| Hamza | Local health check and CORS verified [DOC: Hamza's progress note] |
| Ziafat | Accounts 0002 applied and backend tested on 28 Dec [RUN] |

After pulling develop, anyone who has not applied `accounts/0002` runs `python manage.py migrate`. T-02 and T-04 need no new setup.

## Open decisions

- DEC-020, a new responsibility split (Tasks to Ziafat, AI to Hamza), is **Proposed**. Until it is approved, `docs/CONVENTIONS.md` ownership applies (Tasks with Jafar).

## Exact next actions

1. **T-05 (Jafar):** build my reports list and report detail from the agreed contract in `docs/api.md`.
2. **T-08 (Hamza):** connect the report form to `POST /api/reports/`.

## Warnings

- Run `python tools/context_check.py` at the start of a session to see whether this file is out of date.
