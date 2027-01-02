# CivSync current state

This is the single live status file for the whole project. Update it at every checkpoint (see `docs/RECOVERY.md`). Per-person working notes go in `docs/team/<name>.md`, the task list in `docs/TASKS.md` and decisions in `docs/DECISIONS.md`.

Evidence labels: [CODE] seen in the code, [RUN] a check was executed, [TEAM] a team member said so, [DOC] written in a project document, [PLANNED] not built yet, [UNKNOWN] nobody has confirmed it.

## Identity

| Field | Value |
|---|---|
| Last updated | 2 Jan 2027 (Asia/Karachi) |
| Updated by | Ziafat (T-09 permission tests) |
| Recorded develop commit | a266dac (PR #14, T-08 live officer and citizen answers) |
| Recorded main commit | 46dcc69 (Initial project setup) |
| Active phase | End-to-end MVP verification (T-10). All MVP APIs merged and frontend connected |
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

**Officer tasks (T-06, merged in PR #12, ce92a91):**
- Department list, detail, accept, start/resume and resolve APIs are built [CODE]. Phase 1 (bba2bb9) passed 116 backend tests and verified isolation and pagination with 22 tasks [RUN 1 Jan].
- After integrating PR #10, all 150 backend tests passed on isolated PostgreSQL, including 43 task tests. Three isolated HTTP workflows verified standard numeric text conversion, optional inputs and invalid values. No missing migrations or system check issues. Live HTTP verified two department workflows and citizen tracking. Resume and multi-task completion were tested automatically only [RUN 1 Jan].
- After the review corrections, 151 backend tests pass, including 44 task tests. No missing migrations or system check issues [RUN 1 Jan].
- The officer UI is connected to the merged T-06 API with `TASK_API_READY` true (merged in PR #14, a266dac) [CODE]. An isolated browser and PostgreSQL run verified department filtering, forbidden detail, empty list, accept, start, required resolution note, resolve, reload and citizen readback [RUN 2 Jan]. All 42 frontend tests, build and lint passed (three existing warnings), and all 151 backend tests passed in a disposable PostgreSQL test database [RUN 2 Jan]. The development preview (`/preview/...`) still uses simulated data. Never present the preview as a working, database-backed system.

**Confirm or reopen (T-07, merged PR #13, 9a6749f):**
- `POST /api/incidents/{id}/respond/` closes or reopens a Resolved incident in one transaction (WBS 4.6, UC-07) [CODE].
- 179 backend tests pass, including 28 incident tests. No missing migrations or system check issues [RUN 2 Jan].
- All 44 Postman requests of folders 01 to 04 passed in Jafar's local server run [RUN 2 Jan]. Hamza independently verified the exact PR head a33317e with 179 original tests plus one authenticated complete cycle test (180/180 passed). The same task was reopened twice, resumed, resolved and closed. The real responses passed existing frontend parsers and all 42 frontend tests passed [RUN 2 Jan].

**Live citizen answers (T-08, merged in PR #14, a266dac):**
- Solved and Still unresolved use the merged T-07 API. Eligibility, duplicate actions and safe automatic report reload after HTTP 400 or connection failure are handled. The error remains visible and the answer is not resent [CODE].
- Technical T-10 dry run verified actual admin access, three browser submissions, two department routes, pending review, ownership denial, direct close, same-task reopen/resume/resolve/close, and reload persistence in a fresh PostgreSQL database. Database readback: two Closed reports, one PendingAdminReview, two Resolved tasks [RUN 2 Jan]. 45 frontend tests, production build and lint passed (three existing warnings). All 179 backend tests passed on the merged tree in a disposable PostgreSQL test database, with no system check issues [RUN 2 Jan].
- PR #14 refinements: 49 frontend tests, production build and lint passed (three existing warnings). A real browser lifecycle rerun with a disposable PostgreSQL database also verified injected HTTP 400, interrupted successful POST response and failed follow-up GET. Each recovery attempted one answer POST and one report GET. No backend source changed [RUN 2 Jan].
- The full team demo rehearsal remains outstanding. No participant UAT or supervisor acceptance is claimed.

**T-09 permission tests DONE (feature/5.3-permission-tests, Ziafat).**
- All 179 original and 22 new backend tests passed on isolated PostgreSQL. No missing migrations or Django system check issues [RUN 2 Jan].
- JWT checks, role changes, department transfers, citizen ownership, rejected writes and shared incident privacy passed. Jafar approved the health contract correction (DEC-032). WBS 5.3.4 join privacy remains deferred under T-20.

## Laptop setup

| Member | Status |
|---|---|
| Jafar | Done 25 Dec: health check, admin login, frontend "API connected" [TEAM] |
| Hamza | Local health check and CORS verified [DOC: Hamza's progress note] |
| Ziafat | Accounts 0002 applied and backend tested on 28 Dec [RUN] |

After pulling develop, anyone who has not applied `accounts/0002` runs `python manage.py migrate`. T-02, T-04, T-05, T-06 and T-07 need no new setup.

## Open decisions

None.

## Exact next actions

1. **T-10 (all):** confirm the technical dry run with the full team demo rehearsal.

## Warnings

- Run `python tools/context_check.py` at the start of a session to see whether this file is out of date.
