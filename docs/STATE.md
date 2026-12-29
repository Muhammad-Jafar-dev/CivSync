# CivSync current state

This is the single live status file for the whole project. Update it at every checkpoint (see `docs/RECOVERY.md`). Per-person working notes go in `docs/team/<name>.md`, the task list in `docs/TASKS.md` and decisions in `docs/DECISIONS.md`.

Evidence labels: [CODE] seen in the code, [RUN] a check was executed, [TEAM] a team member said so, [DOC] written in a project document, [PLANNED] not built yet, [UNKNOWN] nobody has confirmed it.

## Identity

| Field | Value |
|---|---|
| Last updated | 29 Dec 2026 (Asia/Karachi) |
| Updated by | Jafar |
| Recorded develop commit | 8512c0f (Merge pull request #6, live category list on the report form) |
| Recorded main commit | 46dcc69 (Initial project setup) |
| Active phase | Increment 2 configuration API and Increment 3 report planning |
| Deadline | FYP-I demo after exams end on 2 January 2027. Exact date not confirmed [DOC: Hamza's demo guide] |

## Where the project stands

**Merged into develop (the team's shared code):**
- Foundation: Django backend with six modules (accounts, configuration, reports, incidents, tasks, ai), all 13 models from the ERD, migrations, Django admin pages for configuration, role permission classes, `/api/health/` [CODE]
- Team demo data version 6 and the `seed_demo` command [CODE]
- React frontend skeleton: routing, API client, Leaflet map, health check page [CODE]
- Hamza's frontend work (T-00, PR #3): login and register pages, token session, role-protected routes, citizen and officer screens, a Postman collection, test cases, a UAT checklist, wireframes, a demo guide and an offline AI classifier experiment (`backend/ai/train.py`) [CODE]
- Accounts API (T-01, PR #4): register, login with an attempt limit, refresh and me [CODE]. Register, login and sign out work with the frontend pages [RUN 27 Dec]
- Category list API (T-02, PR #5), built by Ziafat: active categories A to Z with Other last (WBS 4.2, FR-06, UC-04 action 1.1) [CODE]
- Live category list on the citizen report form (T-08 part 1, PR #6), built by Hamza. It uses the category API and the database ids [CODE]. Submitting a report is not possible yet
- On develop 8512c0f, 63 backend tests and 21 frontend tests pass, the frontend build passes and no migrations are missing [RUN 29 Dec]

The citizen and officer screens run in a **development preview with simulated data** (`/preview/...`). The real report form loads its categories from the backend. Everything else on these screens waits for the report and task APIs, which do not exist [CODE]. Never present the preview as a working, database-backed system.

**Not built yet (the critical path):**
- Report, incident and task APIs, including routing and the one-transaction save [PLANNED, contract proposed in T-03, not yet agreed]
- Frontend live connection to those APIs [PLANNED]

## Laptop setup

| Member | Status |
|---|---|
| Jafar | Done 25 Dec: health check, admin login, frontend "API connected" [TEAM] |
| Hamza | Local health check and CORS verified [DOC: Hamza's progress note] |
| Ziafat | Accounts 0002 applied and backend tested on 28 Dec [RUN] |

After pulling develop, anyone who has not applied `accounts/0002` runs `python manage.py migrate`. T-02 needs no new setup.

## Open decisions

- DEC-020, a new responsibility split (Tasks to Ziafat, AI to Hamza), is **Proposed**. Until it is approved, `docs/CONVENTIONS.md` ownership applies (Tasks with Jafar).
- DEC-024: every report gets an incident, even when it goes to admin review (the code requires it). Confirm this while agreeing the report API (T-03).

## Exact next actions

1. **T-03:** Jafar and Hamza agree the report and task API in `docs/api.md`. A ready proposal is in `docs/context/SYSTEM.md`, section 6.3. Then Jafar builds T-04.

## Warnings

- Run `python tools/context_check.py` at the start of a session to see whether this file is out of date.
