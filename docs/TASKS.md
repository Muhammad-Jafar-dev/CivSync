# CivSync task board

This is the one authoritative task list. `docs/progress.md` is the short summary for the team and the report. When the two differ, this file wins.

**Status values:** BACKLOG, READY, IN_PROGRESS, BLOCKED, IMPLEMENTED (code written), VERIFIED (checked against the acceptance criteria), DONE (merged into develop), DEFERRED.

**Priority:** P0 needed for the demo, P1 worth doing before the demo, P2 can wait.

**Owners** follow `docs/CONVENTIONS.md` and DEC-020.

## Critical path

```
T-00 merge frontend ──┐
T-01 accounts API ────┼──> T-08 frontend live connection ──> T-10 end-to-end demo run
T-02 categories API ──┤
T-03 API contract ──> T-04 submit report ──> T-05 my reports
                  └─> T-06 officer tasks ──> T-07 confirm or reopen
```

T-00 to T-09 are done. All MVP APIs are connected. T-10 team rehearsal is next.

## Active tasks

| ID | P | Task | Owner | Status | Depends on |
|---|---|---|---|---|---|
| T-00 | P0 | Merge Hamza's frontend work into develop | Hamza (author), Jafar (reviewer) | DONE (PR #3, c18a7e5) | none |
| T-01 | P0 | Accounts API: register, login, refresh, me (UC-01, UC-02) | Ziafat (covered by Jafar) | DONE (PR #4, ad48394) | none |
| T-02 | P0 | Category list API for the report form (WBS 4.2, Increment 2, FR-06, UC-04) | Ziafat | DONE (PR #5, 32798c1) | none |
| T-03 | P0 | Agree the report, incident and task API in `docs/api.md` | Jafar with Hamza | DONE (PR #8, ba09b4f) | none |
| T-04 | P0 | Submit report: routing and one-transaction save (UC-04) | Jafar | DONE (PR #9, 49058cf) | T-03 |
| T-05 | P0 | My reports list and report detail with history (UC-06) | Jafar | DONE (PR #11, ffbb2f5) | T-04 |
| T-06 | P0 | Officer task list, detail, accept, start, resolve (UC-08, UC-09) | Ziafat | DONE (PR #12, ce92a91). Built by Ziafat (PR #12). Review corrections by Jafar. | T-03, T-04 |
| T-07 | P0 | Citizen confirms resolved or reopens (UC-07) | Jafar | DONE (PR #13, 9a6749f) | T-06 |
| T-08 | P0 | Frontend live connection: `api/reports.ts`, `api/tasks.ts`, protected pages use real data | Hamza | DONE (live categories PR #6; submission and tracking PR #10; T-06 officer and T-07 citizen answer pages connected and browser-verified, PR #14, a266dac) | T-00, T-01, T-02, T-03, then each API |
| T-09 | P1 | Permission tests: 401, other department, other citizen (NFR-02) | Ziafat | DONE (feature/5.3-permission-tests, 201 backend tests passed) | T-04, T-06 |
| T-10 | P0 | End-to-end run of the demo script with demo accounts, then fix bugs | All | IN_PROGRESS (technical browser dry run passed, 2 Jan; team rehearsal remains) | T-01 to T-08 |
| T-11 | P1 | Merge develop into main and tag `v0.5-mvp` | Jafar | BACKLOG | T-10 |
| T-12 | P2 | Update the ownership table in `docs/CONVENTIONS.md` once DEC-020 is decided | Jafar | DONE (PR #12) | DEC-020 |
| T-13 | P2 | Add the commit message standard to `docs/CONVENTIONS.md` (DEC-016 was recorded as Approved in PR #5) | Jafar | READY | T-00 |
| T-14 | P2 | Fix the 3 lint warnings (`AuthContext.tsx`, `WorkflowPreviewContext.tsx`) | Hamza | BACKLOG | T-00 |

## Acceptance criteria

**T-00 Merge frontend.** One PR from `feature/5.2-api-test-prep`, which already contains the other three branches. The reviewer runs `npm ci`, `node --test tests/*.test.mjs` and `npm run build` in `frontend`. Merge with "Create a merge commit", never squash. Afterwards, delete the four branches.

**T-01 Accounts API.** Files: `accounts/services.py`, `serializers.py`, `throttles.py`, `views.py`, `urls.py`, `admin.py`, `tests.py`, and the email rule in `models.py`. Use simplejwt for login and refresh. The full contract is in `docs/api.md`, the rules in DEC-026.
- `POST /api/auth/register/` returns 201 with exactly `{id, name, email, role}`. `role` is always `"Citizen"`, even if the request sends another role.
- `POST /api/auth/login/` with email and password returns `{access, refresh}`. A wrong password gives 401.
- `POST /api/auth/refresh/` returns `{access}`.
- `GET /api/auth/me/` returns `{id, name, email, role, department}` and gives 401 without a token.
- Tests for each of these. The frontend checks these exact field names (see `docs/context/SYSTEM.md`, section 6.1).

**T-02 Categories API.** `GET /api/configuration/categories/` returns active categories as `[{id, name, description}]`. All authenticated roles receive one unpaginated array ordered A to Z by name, with Other last when active.

**T-03 API contract.** Jafar and Hamza approved the contract in `docs/api.md`, section "Increments 3 to 5", on 1 January 2027. DEC-024 is confirmed. DEC-027 to DEC-031 record the rules.

**T-04 Submit report.** The logic goes in `reports/services.py` (`submit_report`), with a thin view. Follow `docs/api.md` for fields, errors and history order.
- Find the active service area that contains the pin (shapely), then the rule for that category and area. A pin on the border of an area counts as inside. A rule whose department is inactive counts as no rule.
- Inside `transaction.atomic()`, create the Incident (Open), the Report (LinkedToIncident) and the DepartmentalTask (Assigned), plus StatusHistory rows.
- Category Other, a pin outside every area, no rule, or a rule with an inactive department creates the Incident and a Report with status PendingAdminReview, and **no task**.
- Description must be 10 to 1000 characters.
- The date in the reference number uses Pakistan time.
- A forced error inside the transaction leaves no rows.
- Tests: demo sample reports S1 to S16 give their expected result (the `sample_reports` list in `backend/configuration/fixtures/demo_data.json`, each with its expected result).

**T-05 My reports.** A citizen sees only their own reports, paginated. The detail view includes the incident status, the task status per department and the status history. Another citizen's report gives 403. Fields and history order follow `docs/api.md`.

**T-06 Officer tasks.** An officer sees only tasks of their own department. The allowed moves are Assigned to Accepted, Accepted or Reopened to InProgress, and InProgress to Resolved. Resolving needs a work note (DEC-027). Another department's task gives 403. Each move writes StatusHistory. The incident status follows its tasks, as in `docs/CONVENTIONS.md` section 3: InProgress when a task is accepted, Resolved when all tasks that aren't cancelled are resolved.

**T-07 Confirm or reopen.** A linked citizen confirms a Resolved incident, which becomes Closed (MVP: one citizen per incident), and the report becomes Closed. "Still unresolved" makes the incident Reopened and its resolved tasks Reopened. Earlier confirmations are cleared. A citizen's answer closes the incident only when all linked citizens have confirmed (DEC-029). The 7-day closing is T-24. `resolved_at` is set when the incident is resolved and cleared when it is reopened. Both write StatusHistory.

**T-08 Frontend live.** The protected routes use the real API through `src/api/client.ts`. The preview routes stay available in development only. No fake data on protected routes. The report submission and tracking slices were verified on 1 January in a separate PostgreSQL database with actual browser receipts, persisted list/details after reload, an empty list and ownership denial with no private data shown. The officer slice connected to T-06 was verified on 2 January with real department list/detail, accept, start, required work note, resolve, reload, forbidden detail, empty list and citizen readback. The T-07 answer buttons (Solved and Still unresolved) are connected and browser-verified. On HTTP 400 or an uncertain connection failure the page reads the current report again, preserves the error and never automatically resends the answer. The technical full-cycle dry run verifies direct closing, reopening and resuming the same task, second resolution and final closing.
- Task detail: optional inputs for the field staff name and progress note on Start and Resume. The work note input allows at most 1000 characters.
- My reports: the card shows the reference, category, date and status, without the description.
- Officer task list: the title uses the task id, for example "Task 7".
- Report form: an optional "Use my current location" button (FR-09), built after the form submits real reports. The citizen can still move the pin.

**T-10 Demo run.** Follow the demo script in `docs/context/PROJECT.md`, section 8 on one laptop with a freshly seeded database. A technical dry run verified the steps using one isolated browser with role switches and a disposable database. The full team rehearsal and acceptance remain outstanding.

## Stretch (only after T-10 passes)

| ID | Task | Owner |
|---|---|---|
| T-20 | Nearby search and join an existing incident (UC-05, 300 m, same category, open statuses) | Jafar |
| T-21 | Photographs (up to 3, JPG or PNG, 5 MB, stored before the transaction) | Jafar, Hamza |
| T-22 | Password reset with console email (UC-03) | Ziafat |
| T-23 | In-app notifications list | Ziafat, Hamza |
| T-24 | Daily command that closes incidents resolved for 7 days | Jafar |
| T-25 | Connect the AI category suggestion (experiment exists in `backend/ai/`) | Hamza |

## Done

| ID | Task | Evidence |
|---|---|---|
| D-01 | Foundation: backend, six modules, models, migrations, admin, frontend skeleton | develop 46dcc69, c1b09a8 |
| D-02 | Demo data version 6 and the seed command | develop eaa72e5 (PR #1) |
| D-03 | Jafar's laptop setup | Team confirmation, 25 Dec |
