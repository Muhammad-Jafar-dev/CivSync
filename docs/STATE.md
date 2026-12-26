# CivSync current state

This is the single live status file for the whole project. Update it at every checkpoint (see `docs/RECOVERY.md`). Per-person working notes go in `docs/team/<name>.md`, the task list in `docs/TASKS.md` and decisions in `docs/DECISIONS.md`.

Evidence labels: [CODE] seen in the code, [RUN] a check was executed, [TEAM] a team member said so, [DOC] written in a project document, [PLANNED] not built yet, [UNKNOWN] nobody has confirmed it.

## Identity

| Field | Value |
|---|---|
| Last updated | 26 Dec 2026, 22:40 (Asia/Karachi) |
| Updated by | Jafar (initial snapshot) |
| Recorded develop commit | eaa72e5 (Merge pull request #1, demo data) |
| Recorded main commit | 46dcc69 (Initial project setup) |
| Active phase | Increment 1 and 3 of the MVP (auth API, report submission) |
| Deadline | FYP-I demo after exams end on 2 January 2027. Exact date not confirmed [DOC: Hamza's demo guide] |

## Where the project stands

**Merged into develop (the team's shared code):**
- Foundation: Django backend with six modules (accounts, configuration, reports, incidents, tasks, ai), all 13 models from the ERD, migrations, Django admin pages for configuration, role permission classes, `/api/health/` [CODE]
- Team demo data version 6 and the `seed_demo` command [CODE]
- React frontend skeleton: routing, API client, Leaflet map, health check page [CODE]
- 13 backend tests pass on develop, no missing migrations [RUN 26 Dec]

**Pushed but not merged (Hamza's frontend work, 25 Dec):**

The four branches are stacked: each contains the one before it.

| Branch | Adds |
|---|---|
| `feature/4.9-auth-ui` | Login and register pages, token session, role-protected portal routes |
| `feature/4.9-citizen-ui` | Report form with map pin, my reports, report detail with timeline |
| `feature/4.10-officer-ui` | Officer task list and task detail |
| `feature/5.2-api-test-prep` | All of the above plus a Postman collection, frontend test cases, UAT checklist, wireframes, a demo guide and an offline AI classifier experiment (`backend/ai/train.py`) |

On `feature/5.2-api-test-prep` (commit 94d499a), 13 frontend tests pass, the build passes and lint gives 3 warnings and no errors [RUN 26 Dec, clean checkout].

The citizen and officer screens run in a **development preview with simulated data** (`/preview/...`). They do not talk to the backend yet, because the report and task APIs do not exist [CODE]. Never present the preview as a working, database-backed system.

**Not built yet (the critical path):**
- Accounts API: register, login, refresh, me [PLANNED, contract in `docs/api.md`]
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

1. **T-00:** Hamza opens one pull request for `feature/5.2-api-test-prep` into develop. Jafar reviews it, then merges with "Create a merge commit".
2. **T-01:** Ziafat builds the accounts API to match `docs/api.md` and the shapes Hamza's frontend expects (see `docs/context/SYSTEM.md`, section 6).
3. **T-03:** Jafar and Hamza agree the report and task API in `docs/api.md`. A ready proposal is in `docs/context/SYSTEM.md`, section 6.3. Then Jafar builds T-04.

## Warnings

- Until Hamza's branch is merged, do not edit `docs/progress.md` or `docs/traceability.md` on another branch. His branch changes both, so parallel edits would conflict.
- The decision log in `docs/traceability.md` on develop still says "Proposed" for DEC-016, although it was approved on 25 Dec. The branch that fixed it was deleted (see T-13).
- Run `python tools/context_check.py` at the start of a session to see whether this file is out of date.
