# Frontend test plan (WBS 4.9, 4.10; UC-01, UC-02, UC-04, UC-06, UC-07, UC-08, UC-09)

## Automated unit checks
Run from frontend: node --test tests/*.test.mjs.

| ID | Check | Location |
|---|---|---|
| UI-01 | All supported roles map to distinct landing routes; unknown role rejected | tests/auth.test.mjs |
| UI-02 | Name, minimum password length, confirmation | tests/auth.test.mjs |
| UI-03 | Current-user response rejects malformed records and invalid roles | tests/auth.test.mjs |
| UI-04 | Login token response requires both tokens | tests/auth.test.mjs |
| UI-05 | Required category, description length, valid map coordinates | tests/workflow.test.mjs |
| UI-06 | Simulated assigned/accepted/in-progress/resolved and confirm/reopen behavior | tests/workflow.test.mjs |
| UI-07 | Other category has no simulated assigned task | tests/workflow.test.mjs |

Original run on 25 December 2026 recorded seven passes and a blocked lint attempt. The browser table below includes that earlier run. See the separate rerun below for current coverage.

## Browser and integration test cases

| ID | Scenario | Expected | Status |
|---|---|---|---|
| UI-08 | Register with mismatched passwords | Validation error before submission | Passed (isolated local Chrome) |
| UI-09 | Login with valid demo account | JWT response, /me and correct role route | Passed (three local demo roles) |
| UI-10 | Attempt protected route without login | Redirect to login | Passed (isolated local Chrome) |
| UI-11 | Expired access with valid refresh | One refresh, successful retry | Partial: direct live refresh verified; exact forced expiry/retry only unit-tested |
| UI-12 | Other role visits protected portal | Redirect to authorized portal; backend independently enforces permissions | Passed: role gating, citizen report ownership and foreign department task denial verified in real browser and API (UI-50, UI-53, UI-57, UI-60, UI-61). Backend access is also covered by the T-09 tests |
| UI-13 | Report form without map pin | Validation message | Passed (isolated local Chrome) |
| UI-14 | Preview submit/accept/start/resolve/reopen/confirm | Simulated timeline, no persisted record | Passed (isolated local Chrome) |
| UI-15 | Preview Other category | Pending admin review; no task | Passed (isolated local Chrome) |
| UI-16 | Citizen creates real report with matching rule | Backend returns real reference; correct department task created | Passed (1 Jan, actual protected form, isolated Chrome and separate PostgreSQL demo DB) |
| UI-17 | Officer sees own department only, not others | Backend rejects unauthorized records | Passed (2 Jan, real API and isolated browser; UI-52, UI-53 and UI-61) |
| UI-18 | Citizen confirms or reopens real resolved incident | Backend enforces valid transition and writes history | Passed (2 Jan, real API and isolated browser; UI-62 to UI-64, with recovery checks UI-65 to UI-67) |
| UI-19 | Real active categories | Authenticated GET, numeric IDs, Other last, valid draft but no submission | Passed (isolated browser, real API) |
| UI-20 | Category request fails then retries | Error, no fake options, retry recovers | Passed (isolated browser, blocked request restored) |
| UI-21 | Selected category becomes inactive; then empty list | Selection cleared, no active categories disables validation | Passed (isolated browser and disposable database) |

The preview is exclusively a UI illustration, not evidence of security controls, geospatial routing, database transactions or persistence.

## Repeat checks, 25 December 2026 | WBS 5.2 and 5.4
- Node 24.24.0, node --test tests/*.test.mjs in frontend ran 13 tests, all passed. Added checks cover blank secrets and IDs, draft boundaries, reopening through closure, shared refresh, repeated 401 and late responses after logout. Axios uses a fake adapter in client.test.mjs.
- npm.cmd run build passed (507.44 kB JS bundle warning). npm.cmd run lint exited 0 with two component-export warnings and one state-in-effect warning. No security settings changed.
- Chrome, Vite development mode, keyboard only in a separate window. UI-14 passed with Streetlights and the Golra Mor button. PREVIEW-001 progressed from Assigned through Accepted, InProgress and Resolved. Still unresolved led to Reopened, Resume work, Mark resolved, Confirm resolved and Closed. The timeline retained both resolutions.
- UI-13 and UI-15 passed. Other without a pin showed a validation error. Adding the demo pin produced PREVIEW-002 in PendingAdminReview. My reports showed both references. Officer preview showed only task 001. Pointer placement, mobile layout, UI-08 and UI-10 were not repeated in this run.
- Local GET /api/health/ failed to connect and the retry timed out. Postman requests were not executed. No live login, permissions, routing, database writes or participant results verified.

## Local backend verification, later on 25 December 2026
The earlier health timeout was resolved by completing the local PostgreSQL configuration. Verified fresh civsync_fyp database, applied all migrations, seeded 6 departments, 6 categories, 5 service areas, 22 rules and 10 fictional accounts. Django check passed and all 13 existing backend tests passed in a separate temporary test database. A direct GET /api/health/ returned 200 (status ok); POST returned 405; CORS allowed localhost:5173. GET /api/auth/me/ returned 404, confirming that the account routes are still absent. The seeded administrator password was verified privately using Django authentication. No live account, report, or task API integration has been tested. These direct HTTP checks are not a Postman collection run.

## 27 December 2026: clarified MVP workflow (local frontend only)
- Resolve must require non-blank work note in UI and preview logic; citizen reads latest note before responding, and both old and new resolution notes remain in history.
- Reopening preserves the report reference and task identity in the preview; Resume work sets task and incident InProgress. Resolved/Cancelled have no work action. Repeat reopen remains supported in MVP; second-reopen admin escalation is next semester.
- PendingAdminReview still has an Open incident, no task, no confirmation; citizen report status is prominent, and no task appears for officers.
- Live API acceptance remains blocked: require server-side work-note validation and citizen report detail to expose the task work note; verify same persisted task ID after reopen. No claim of live routing or database tests from this preview.
- 27 Dec run: 16/16 frontend tests passed; production build passed; lint 0 errors and the same three warnings. Isolated headless Chrome verified blank/whitespace note disabled, note visible before response, same simulated reference reopened, new note required after resume, both notes retained, closure, and Other pending-review report list with no officer task. Map pin shortcut used; no live network API or DB writes.

## 28 December 2026: local Accounts API verification
PR #4 merged and accounts migration applied on Hamza's local development database with backup. Direct login and current-user endpoints returned 200 for all three seeded roles; the browser opened role dashboards and local sign-out cleared the session. The refresh endpoint was verified directly. Registration was independently exercised on a disposable database. No report/task record permission claims; no Postman run.

## 29 December 2026: category integration slice
PR #5 merged at 32798c1 and all 63 backend tests passed independently at its reviewed head. The integration draft passed 21/21 frontend unit tests and TypeScript/production build (existing bundle-size warning). An isolated Chrome session logged in to a real backend with a disposable PostgreSQL database, showed six active category names with numeric IDs and Other last, validated a draft, verified network error/retry, cleared a removed selection and blocked an empty list. The simulated Other flow still showed Pending Admin Review; no real report POST occurred. Test database removed. Lint could not execute because Windows Application Control blocked the installed native binding; no security settings were changed. No participant UAT.

## 31 December 2026: FR-09 and proposed T-04 contract checks

| ID | Scenario | Expected | Result |
|---|---|---|---|
| UI-22 | Synthetic device fix and existing issue pin | Map shows approximate device fix; selected pin unchanged until explicit adoption | Passed, isolated Chrome |
| UI-23 | Permission denied | Clear message, manual map picking still works | Passed, isolated Chrome |
| UI-24 | Delayed synthetic location after manual selection | Existing selected issue pin remains unchanged | Passed, isolated Chrome |
| UI-25 | Device location unsupported, invalid, unavailable or timeout | Safe error and optional location not chosen | Passed, unit tests |
| UI-26 | Proposed report POST payload and 201 responses | Numeric active category ID and pin; linked and PendingAdminReview results validated | Passed, mock transport |
| UI-27 | Duplicate action, malformed response, network or server validation failure | Single in-flight request; no blind transport retry; server validation error preserved | Passed, unit/mock tests |

28/28 frontend tests, TypeScript and production build passed. Lint exited 0 with three pre-existing warnings. Chrome ran against a local development preview with synthetic coordinates and map tile network requests blocked. No real device location or report record was obtained. At the time of the 31 December run, UI-16 through UI-18 had not been tested against real backend APIs. No Postman run or participant UAT.

## 1 January 2027: proposed T-05 citizen tracking checks

| ID | Scenario | Expected | Result |
|---|---|---|---|
| UI-28 | Mock report list with unused description and pending report | Reference, category, date and primary status, no description | Passed, unit and isolated mock browser |
| UI-29 | Mock pagination, duplicate identifiers, invalid statuses | Fixed numeric GET page, invalid responses rejected, next and previous controls | Passed, unit and isolated mock browser |
| UI-30 | Mock report detail with nullable notes and equal timestamps | Department status, work note, history in original order, no unrelated citizen fields | Passed, unit and isolated mock browser |
| UI-31 | Pending admin review | Pending Admin Review primary status, report history only, no task card or response action | Passed, unit, preview and isolated mock browser |
| UI-32 | Report detail wrong identifier, forbidden/not found, network error, retry, empty list | Safe error without private data, valid retry and empty state | Passed, unit and isolated mock browser |
| UI-33 | Protected routes before T-05 | Explicit API pending message, no simulated records | Passed, isolated Chrome |

33/33 frontend tests, TypeScript and production build passed. Lint exited 0 with three existing warnings. The isolated browser test temporarily transformed the served module in memory and supplied synthetic GET responses. During that preparation run the repository gate was false. It also rechecked the preview resolve/reopen/resume/confirm workflow. No live tracking endpoint, database ownership or participant UAT was verified.

## 1 January 2027: proposed T-06 officer task checks

| ID | Scenario | Expected | Result |
|---|---|---|---|
| UI-34 | Task list pages and details | Task ID title, report count, category, numeric coordinates, date, statuses, linked reports and other departments | Passed, unit and isolated mock browser |
| UI-35 | Accept, start/resume and resolve | Exact requested endpoints, correct optional staff and note payloads, required work note, valid status transitions only | Passed, unit and isolated mock browser |
| UI-36 | Reopen and resume | Same synthetic task ID, prior work note and staff preserved, progress note shown to citizen | Passed, unit and preview browser |
| UI-37 | Duplicate or unknown action | Only one mutation in flight, no automatic retry, action locked until refresh | Passed, unit and isolated mock browser |
| UI-38 | Permission errors, retry and empty task list | No unrelated task data, safe errors and retry | Passed, unit and isolated mock browser |
| UI-39 | Protected routes before T-06 | Explicit API pending message | Passed, isolated Chrome |

41/41 frontend tests and production build passed, lint zero errors and three pre-existing warnings. The isolated browser transformed the served TASK_API_READY flag only in memory and intercepted synthetic task GET and POST responses. No real task endpoint, database persistence, departmental authorization or participant UAT was verified.

## 1 January 2027: T-08 real report submission

| ID | Scenario | Expected | Result |
|---|---|---|---|
| UI-40 | Real Other category at S13 | Actual reference and PendingAdminReview; Open incident, empty departments, no task | Passed, isolated Chrome and PostgreSQL |
| UI-41 | Rapid repeated submit for Streetlights at S13 | One 201 receipt, one report and incident, one CDA Assigned task and four history entries | Passed, isolated Chrome and PostgreSQL |
| UI-42 | Invalid access token and valid refresh on Other | Definitive 401, one refresh and one saved report after retry | Passed, isolated Chrome and PostgreSQL |
| UI-43 | Synthetic 400 validation and ambiguous connection failure | Draft retained, 400 allows correction, unknown outcome locks submission without automatic retry | Passed, isolated browser interception |

All 42 frontend tests and the production build passed. Lint exited 0 with three existing warnings. The actual successful browser requests were independently checked in Django Admin and the database. Both receipts were real, not preview records. The normal development database was not changed. At the time of that submission run, UI-17, UI-18 and live tracking had not been exercised. No Postman execution or participant UAT.

## 1 January 2027: website entry point

| ID | Scenario | Expected | Result |
|---|---|---|---|
| UI-44 | Signed-out root and registration link | Direct sign-in form, no developer controls, Create account opens register | Passed, isolated Chrome |
| UI-45 | Development diagnostics route | Map check and preview link available at /dev/checks | Passed, isolated Chrome |
| UI-46 | Existing demo citizen signs in and opens root again | Role portal; report form still has map and Submit report | Passed, isolated Chrome, real Accounts API, no new report |

42 frontend tests, production build and lint passed with the same three pre-existing warnings.

## 1 January 2027: T-05 API verification before protected tracking integration

Jafar reported 107 backend tests and 19 Postman requests passed. PR #11 merged at ffbb2f5 after review. Hamza independently ran the 107 backend tests and one additional JWT login, real report POST, list/detail readback and citizen isolation check on PR head 7fd3d66 in a disposable PostgreSQL test database (108/108 passed). Streetlights and Other were both saved and read by their returned ids and references, with correct task and history data. A different citizen received 403 and the unauthenticated GET returned 401. The real T-05 response payloads were accepted by the existing TypeScript adapters. UI-16 remains passed based on the earlier actual browser submit test. UI-17 and UI-18 were still blocked at that time, and later passed in UI-61 to UI-64. The independent API review did not exercise the protected browser pages; see the later T-08 live tracking checks. No independent Postman rerun or participant UAT.

## 1 January 2027: T-08 live My Reports and report detail

| ID | Scenario | Expected | Result |
|---|---|---|---|
| UI-47 | Citizen submits Streetlights and Other, opens My reports from each receipt | Actual saved references in the list, category, date and status; no description on cards | Passed, real React browser and separate PostgreSQL database |
| UI-48 | Routed Streetlights report detail and full reload | Same persisted reference and description, numeric selected location, CDA Assigned task, four ordered history entries | Passed, actual GET API and browser |
| UI-49 | Other pending review detail and full reload | Same persisted reference, Pending Admin Review as primary status, explanatory message, no task card, two report-only history entries | Passed, actual GET API and browser |
| UI-50 | Citizen 2 opens citizen 1's real detail ID | HTTP 403, safe permission message, no reference, description, task or history displayed | Passed, actual GET API and browser |
| UI-51 | Citizen 2's own list before any submission | Empty list, zero reports and report-an-issue link | Passed, actual GET API and browser |

Both report receipts were returned by real 201 responses in a separate seeded PostgreSQL database. A synthetic browser location at S13 (33.613900, 72.967000) was explicitly adopted as the issue pin. Each detail persisted after reload. No real device location or actual citizen data was used. No officer actions or live citizen response buttons were present. REPORT_TRACKING_API_READY is true on the feature branch, TASK_API_READY stays false, and citizen response requires T-07. All 42 frontend tests and production build passed. Lint had zero errors and three existing warnings. All 107 backend tests passed in a disposable PostgreSQL test database that Django destroyed after the run, and the system check reported no issues. No independent Postman rerun or participant UAT.

## 2 January 2027: T-08 live officer task integration

| ID | Scenario | Expected | Result |
|---|---|---|---|
| UI-52 | CDA officer views tasks after two routed reports | Own department task only, linked reference and no citizen email | Passed, real React browser and PostgreSQL |
| UI-53 | CDA officer opens Sanitation task | Permission error without foreign report content | Passed, actual GET API and browser |
| UI-54 | Accept and start with optional staff and progress note | Same task, Accepted then InProgress, incident InProgress, staff and history retained | Passed, actual POST API and browser |
| UI-55 | Blank or whitespace work note, then valid resolution | Disabled action until valid note, task and incident Resolved, no further actions, persisted after reload | Passed, actual POST API and browser |
| UI-56 | Water officer list before any assigned reports | Empty list | Passed, actual GET API and browser |
| UI-57 | Citizen reloads actual resolved report and attempts officer route | Resolved, latest work note and progress history, no answer buttons, role redirect | Passed, actual GET API and browser |

T-06 merged at ce92a91. Real S13 Streetlights and S3 Garbage reports were created by authenticated API requests in a separate seeded PostgreSQL database. The isolated browser performed the officer actions without mock responses. A final API read verified the saved work note, staff name and resolved incident. The test database was removed. All 42 frontend tests and production build passed, with three existing lint warnings and zero lint errors. All 151 backend tests passed in 179.711 seconds, with no system check issues. Django destroyed the isolated test database. Actual citizen reopening and same-task resume remain to be verified after T-07. No independent Postman rerun or participant UAT.

## 2 January 2027: T-08 live citizen answers and technical T-10 dry run

| ID | Scenario | Expected | Result |
|---|---|---|---|
| UI-58 | Django admin sign in, departments, service areas, rules | 6 departments, 5 areas, 22 rules | Passed, real browser |
| UI-59 | Citizen submits S3 Garbage and S13 Streetlights | Actual RCB Sanitation and CDA receipt and task | Passed, actual 201 API and browser |
| UI-60 | Second citizen submits S11 Drainage and Sewerage and tries foreign detail | Pending Admin Review, no task or buttons; foreign detail denied | Passed, actual API and browser |
| UI-61 | CDA and Sanitation officers process own assignments | Own visible tasks; other department denied; accept/start/resolve | Passed, actual API and browser |
| UI-62 | Citizen confirms resolved Garbage | Closed, no response buttons, closed after reload | Passed, actual T-07 POST and GET |
| UI-63 | Citizen says Still unresolved to Streetlights | Reopened, same task, old note, no further answer until resolved | Passed, actual T-07 POST and GET |
| UI-64 | Officer resumes same task, resolves again; citizen confirms | Original ID, both notes, closed report and incident after reload | Passed, actual API and browser |

Unit tests cover valid T-07 response shapes, explicit boolean and incident ID, malformed/uncertain result, definitive rejection and overlapping answers. All 45 frontend tests passed, production build passed and lint reported zero errors and three existing warnings. Synthetic geolocation used the configured demo pins. The final browser test used a fresh isolated PostgreSQL database, then confirmed exactly 3 reports, 3 incidents, 2 tasks, 2 Closed reports, 1 PendingAdminReview and 2 Resolved tasks in the database. The database was removed. All 179 backend tests passed in 388.621 seconds and Django destroyed the isolated test database. No system check issues. Earlier browser harness attempts encountered a department-label assertion and a navigation timeout; the full rerun passed after correcting the harness. No regular database changes, independent Postman rerun, participant UAT or team acceptance.


## 2 January 2027: T-08 citizen answer recovery refinement

| ID | Scenario | Expected | Result |
|---|---|---|---|
| UI-65 | Inject HTTP 400 on the Solved action | Server detail remains visible, exactly one GET reloads current report, no repeated POST | Passed, browser interception of 400 and real GET |
| UI-66 | Interrupt a successful real Still unresolved POST response | One GET shows Reopened and the uncertain-answer message, no second mutation; same task resumes | Passed, browser response interception with real Django write and read |
| UI-67 | Interrupt follow-up GET after successful Solved | Saved-answer message, actions locked, manual Refresh report retrieves Closed | Passed, real Django POST and injected GET failure |

The complete isolated real browser flow was rerun, including S3, S13, S11, role access, resolution, same-task resume, both notes and final Solved closure. Four additional frontend tests cover the read after success and HTTP 400, ambiguous eligible state, failed GET and permission or navigation cancellation. All 49 frontend tests, production build and lint passed (three existing warnings). Database readback verified exactly 3 reports, 3 incidents and 2 tasks (2 Closed reports, 1 PendingAdminReview, 2 Closed incidents, 1 Open, 2 Resolved tasks). The disposable database was removed. An earlier browser run passed but its final SQL check used incorrect table names. The complete rerun passed after correcting the readback query. No backend changes or new backend suite run. The error injections test frontend recovery, not backend error implementation. No participant UAT or team acceptance.


Final review rerun on 2 January: UI-68 verified Still unresolved and Refresh report on the same row at a 1578 px browser viewport, with an 8 px horizontal gap. All 49 tests, production build and lint passed (three existing warnings). The full real browser lifecycle and all three recovery scenarios passed again. Database readback verified two Closed reports, one PendingAdminReview, two Closed incidents, one Open and two Resolved tasks. The disposable database was removed. The full team rehearsal remains in progress.
