# CivSync current state

This is the single live status file for the whole project. Update it at every checkpoint (see `docs/RECOVERY.md`). Per-person working notes go in `docs/team/<name>.md`, the task list in `docs/TASKS.md` and decisions in `docs/DECISIONS.md`.

Evidence labels: [CODE] seen in the code, [RUN] a check was executed, [TEAM] a team member said so, [DOC] written in a project document, [PLANNED] not built yet, [UNKNOWN] nobody has confirmed it.

## Identity

| Field | Value |
|---|---|
| Last updated | 27 Dec 2026 (Asia/Karachi) |
| Updated by | Jafar |
| Recorded develop commit | c18a7e5 (Merge pull request #3, Hamza's frontend work) |
| Recorded main commit | 46dcc69 (Initial project setup) |
| Active phase | Increment 1 and 3 of the MVP (auth API, report submission) |
| Deadline | FYP-I demo after exams end on 2 January 2027. Exact date not confirmed [DOC: Hamza's demo guide] |

## Where the project stands

**Merged into develop (the team's shared code):**
- Foundation: Django backend with six modules (accounts, configuration, reports, incidents, tasks, ai), all 13 models from the ERD, migrations, Django admin pages for configuration, role permission classes, `/api/health/` [CODE]
- Team demo data version 6 and the `seed_demo` command [CODE]
- React frontend skeleton: routing, API client, Leaflet map, health check page [CODE]
- 13 backend tests pass on develop, no missing migrations [RUN 26 Dec]

- Hamza's frontend work (T-00, PR #3): login and register pages, token session, role-protected routes, citizen and officer screens, a Postman collection, test cases, a UAT checklist, wireframes, a demo guide and an offline AI classifier experiment (`backend/ai/train.py`) [CODE]

**Built on `feature/4.1-accounts-api`, not merged yet:**
- Accounts API (T-01): register, login with an attempt limit, refresh and me [CODE]. 45 backend tests pass, no missing migrations [RUN 27 Dec]. Register, login and sign out work with the frontend pages [RUN 27 Dec]. Migration `accounts/0002` cleans old emails, so everyone runs `python manage.py migrate` after the merge

Jafar is covering Ziafat's backend work.

The citizen and officer screens run in a **development preview with simulated data** (`/preview/...`). They do not talk to the backend yet, because the report and task APIs do not exist [CODE]. Never present the preview as a working, database-backed system.

**Not built yet (the critical path):**
- Category list API for the report form [PLANNED]
- Report, incident and task APIs, including routing and the one-transaction save [PLANNED, contract not yet agreed]
- Frontend live connection to those APIs [PLANNED]

## Laptop setup

| Member | Status |
|---|---|
| Jafar | Done 25 Dec: health check, admin login, frontend "API connected" [TEAM] |
| Hamza | Local health check and CORS verified [DOC: Hamza's progress note] |
| Ziafat | [UNKNOWN] |

## Open decisions

- DEC-020, a new responsibility split (Tasks to Ziafat, AI to Hamza), is **Proposed**. Until it is approved, `docs/CONVENTIONS.md` ownership applies (Tasks with Jafar).
- DEC-024: every report gets an incident, even when it goes to admin review (the code requires it). Confirm this while agreeing the report API (T-03).

## Exact next actions

1. **T-01:** PR #4 is open. Hamza found two problems in review (a password of only spaces, and old emails with capitals), and both are fixed. Hamza approves, then Jafar merges.
2. **T-02:** Jafar, covering for Ziafat, builds the category list API.
3. **T-03:** Jafar and Hamza agree the report and task API in `docs/api.md`. A ready proposal is in `docs/context/SYSTEM.md`, section 6.3. Then Jafar builds T-04.

## Warnings

- The decision log in `docs/traceability.md` on develop still says "Proposed" for DEC-016, although it was approved on 25 Dec. The branch that fixed it was deleted (see T-13).
- Run `python tools/context_check.py` at the start of a session to see whether this file is out of date.
