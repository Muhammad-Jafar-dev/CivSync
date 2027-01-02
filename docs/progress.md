# CivSync progress (7th semester MVP)

Status values: Done, In progress, Next, Later. Update this file in the same pull request as the work.

## MVP scope
Core workflow: a citizen submits a report with a map pin, the system routes it by rules to a departmental task, the officer processes and resolves it, and the citizen confirms or reopens it. Configuration is done through the Django admin site in the MVP.

## Foundation (Increment 1, WBS 3)
| WBS | Task | Owner | Status |
|---|---|---|---|
| 3.1 | Development tools installed on each laptop | All | In progress |
| 3.2 | GitHub repository with main and develop branches | Jafar | Done |
| 3.3 | Django project, six apps, models and migrations | Jafar | Done |
| 3.4 | React project with routing, API client and map | Hamza | Done |
| 3.5 | Frontend reaches the API (health check page) | All | Done (Hamza local health and CORS verified; check other laptops) |
| 4.2 | Demo configuration data and seed command | Ziafat | Done |

## MVP features
| WBS | Task | Use case | Owner | Status |
|---|---|---|---|---|
| 4.1 | Register, login, token refresh, current user API | UC-01, UC-02 | Ziafat (covered by Jafar) | Done (PR #4, ad48394) |
| 4.2 | T-02 Configuration category list API, Increment 2 (FR-06, related FR-42) | UC-04 action 1.1, related UC-16 | Ziafat | Done (PR #5, 32798c1). The live form uses it since PR #6 |
| 2.5 | T-03 API contract for reports, incidents and tasks | UC-04, UC-06 to UC-09 | Jafar with Hamza | Done (PR #8, ba09b4f, see `docs/api.md`) |
| 4.9 | Login and register pages, token handling, role-based pages | UC-01, UC-02 | Hamza | Done for auth UI (local role login, registration smoke and token refresh verified; report/task integration separate) |
| 4.3 | Submit report: routing and one-transaction save | UC-04 | Jafar | Done (T-04, PR #9, 49058cf) |
| 4.9 | Report form with map pin, device location and category list | UC-04 | Hamza | Done (live categories PR #6, 8512c0f; FR-09 and T-04 protected form merged in PR #10, 0311119; browser-verified) |
| 4.3 | My reports list and report detail with status history | UC-06 | Jafar | Done (T-05, PR #11, ffbb2f5) |
| 4.9 | My reports page and status timeline | UC-06 | Hamza | Done (FE-02 live My Reports list/detail merged in PR #10, 0311119; browser-verified) |
| 4.5 | Officer task list, detail, accept, start/resume and resolve | UC-08, UC-09 | Ziafat | Done (T-06, PR #12, ce92a91). See T-06 verification below |
| 4.10 | Officer task list and task detail pages | UC-08, UC-09 | Hamza | Done for MVP officer UI (T-08, feature/4.10-officer-integration; protected list/detail and accept, start, resolve browser-verified; real citizen reopen/resume browser cycle verified in T-08) |
| 4.6 | Confirm resolved or report unresolved (close or reopen) | UC-07 | Jafar | Done (T-07, PR #13, 9a6749f). See T-07 verification below |
| 4.9 | Confirmation buttons for the citizen | UC-07 | Hamza | Done (T-08 live answer buttons and complete close/reopen/resume cycle verified on feature/4.10-officer-integration) |
| 5.3 | Permission tests (401, other department, other citizen) | NFR-02 | Ziafat | T-09 DONE (feature/5.3-permission-tests). 201 tests passed. WBS 5.3.4 deferred under T-20. |

## Hamza Shahid | 25 December 2026

| WBS | Deliverable | Status |
|---|---|---|
| 2.6 | [Citizen, officer and administrator sketches](wireframes.md) | Done |
| 4.7 | [Offline category classifier experiment](../backend/ai/EXPERIMENT.md) | In progress (synthetic starter samples and trained baseline; real data and API pending; excluded from core MVP) |
| 4.9, 4.10 | Tab sessions, multiple preview reports, pin fallback, resume and closure | Done for MVP (live officer and citizen workflow and same-task reopen, resume and closure verified in T-08, PR #14) |
| 5.2 | Postman cases reviewed against develop eaa72e5 | In progress (health GET/POST verified directly, accounts planned, report and task contracts agreed in T-03, report requests added with T-05, task requests added with T-06, confirmation requests added with T-07) |
| 5.4 | [Frontend checks](testing/frontend_test_cases.md) | Done for MVP frontend checks (49 automated checks, production build, lint and real browser lifecycle/recovery verified). Full team rehearsal and participant UAT remain separate |
| 5.9 | [Usability protocol](testing/user_acceptance_checklist.md) | In progress (no participants yet) |
| 6.5 | [Frontend demo and recovery guide](demo_frontend.md) | Done for preview |

## Stretch (only if the MVP works)
Nearby search and join (UC-05), photographs, password reset with console email (UC-03), in-app notifications, daily closing command.

## Next semester
Link and unlink reports, department requests, task return, admin review, monitoring, React admin portal, AI category suggestion, Gmail password reset, load test.

## 27 December 2026 | Hamza's local MVP clarification
WBS 4.9 and 4.10: required resolution work note, citizen note and timeline, same-task resume and explicit Pending Admin Review in development preview. Live API integration still pending. Second unresolved admin escalation and assigning a department from Django admin review are next semester.

## 29 December 2026 | T-08 category slice
Accounts API merged in PR #4 and local authentication verified. Categories API merged in PR #5 at 32798c1. The protected form fetches real active category IDs through Axios, handles loading/error/empty responses and validates membership before checking the description and pin. The preview keeps its string codes and fixed demo pin separately. 21 frontend tests and the production build passed; isolated browser verified live categories, valid draft, load error/retry, stale selection and empty list, plus preview Other. Lint execution was blocked by Windows Application Control; no policy was changed. At that 29 December run, real report submission, tracking, tasks and Postman execution had not yet been tested.

## 31 December 2026 | FR-09 and T-08 contract-first preparation

Local `feature/4.9-report-integration` from `aecef69`: device location is optional, and the complaint pin is chosen independently. The proposed T-04 report request/response is typed and tested with mocked transport. 28 frontend tests passed, the production build passed, lint had zero errors and three existing warnings. Isolated Chrome passed synthetic location success, denial and delayed-result/manual-pin preservation. No real device-location request, report submission, database write, or new backend API was verified. At that 31 December run, the T-03 contract and T-04/T-05 endpoints had not yet been finalized or tested.

## 1 January 2027 | T-08 / FE-02 contract-first tracking preparation

Local feature/4.9-report-integration: proposed T-05 list/detail types, response validation, authenticated GET adapters, pagination, request cancellation, errors, retry, report cards and detail timeline prepared. List omits description, pending review shows no department, and the response action is not connected. 33 frontend tests and production build passed. Lint has zero errors and three pre-existing warnings. Browser preview and isolated browser-only mock GETs verified list, pagination, detail, work note, pending review, permission errors, retry and empty state. During that preparation run, protected report tracking was still disabled. No backend or database changes were made. See the later live integration evidence.

## 1 January 2027 | T-08 / FE-03 officer task preparation

Local feature/4.9-report-integration: proposed T-06 task list/detail and action adapters, shared preview and protected task UI, optional staff and progress notes, and required work note prepared. Numeric task ID, pagination, linked reports, task/incident states and history use proposed fields. Actions use server responses, reject invalid transitions, prevent duplicate sends and require refresh after unknown outcomes. 41 frontend tests, production build and isolated browser preview and synthetic GET/POST cases passed. Lint zero errors and three existing warnings. Protected task routes stay disabled pending T-06. No actual task persistence or department authorization was verified.

## 1 January 2027 | T-04 independent verification and sync

PR #8 agreed the contract; PR #9 merged submit and routing into develop at 49058cf. Independent verification ran 84 backend tests plus one smoke test (85 passed) in a disposable PostgreSQL test database. S13 Streetlights returned 201 with CDA and one Assigned task; Other at the same pin returned PendingAdminReview with no task. The database was destroyed after testing. The local submit adapter parsed both actual responses, and 41 frontend tests and TypeScript checking passed. A rejected 401 saved no report and a refreshed-token submission saved one. An ambiguous timeout was not automatically retried; server-side deduplication is not implemented. At the time of this independent run the protected form was not connected. At that T-04 review, T-05, T-06 and T-07 were not yet merged.

## 1 January 2027 | T-08 live submit report

On feature/4.9-report-integration the protected form sends real authenticated POST requests to the T-04 endpoint. Isolated Chrome and a separate seeded PostgreSQL demo database verified 201 receipts for Streetlights at S13, linked to CDA with one Assigned task, and Other, PendingAdminReview with no task. A rapid duplicate action was blocked, a rejected access token refreshed with one saved report, and synthetic 400 and ambiguous transport failures retained the draft. All 42 frontend unit tests and the production build passed. Lint exited 0 with three existing warnings. At that submission run, live tracking had not yet been connected. Officer actions and citizen response remain pending T-06 and T-07. No regular database changes, Postman run or participant UAT.

## 1 January 2027 | T-05 merged and independently verified

PR #11 merged the My Reports list and report detail APIs into develop at ffbb2f5. Jafar reported 107 backend tests and 19 Postman requests passed. Hamza's independent review of PR head 7fd3d66 ran all 107 backend tests and one additional authenticated POST/list/detail and ownership check in a disposable PostgreSQL test database (108/108 passed). Real Streetlights and Other receipts matched the stored list and detail responses, the other citizen received 403, and the existing frontend TypeScript parsers accepted the responses. The test database was destroyed. That independent API review did not rerun the Postman collection or test the protected browser tracking pages. The later T-08 entry records the successful live browser integration. T-06 and T-07 remain pending.

## 1 January 2027 | T-08 live My Reports and report detail

The feature/4.9-report-integration branch includes merged T-05 at ffbb2f5. REPORT_TRACKING_API_READY is true and TASK_API_READY remains false. A real authenticated browser on a separate seeded PostgreSQL database submitted two S13 reports, used the receipt's My reports link, opened both stored details and reloaded each. Streetlights had CDA Assigned and four timeline entries; Other had Pending Admin Review, no task and two report-only timeline entries. The list showed both references without descriptions. A second citizen saw an empty list and HTTP 403 for the first citizen's detail, with no private data rendered. No citizen response or officer actions were enabled. 42 frontend tests, production build and lint passed with three pre-existing warnings. All 107 backend tests passed again in a disposable PostgreSQL test database, with no Django system check issues. See UI-47 to UI-51. No participant UAT or independent Postman rerun.

## 1 January 2027 | T-06 officer backend verification

After merge 002a5ff, 150 backend tests passed on isolated PostgreSQL. The 43 task tests include four concurrency cases, four forced rollbacks and a locked ownership recheck. Three isolated HTTP workflows verified numeric conversion, blank and omitted optional fields, and invalid requests. Django checks found no issues or missing migrations. Live HTTP verified CDA and RCB Sanitation from report submission to task resolution, access denial, repeated actions and citizen tracking. Multi-task completion and resume used automated fixtures only. The officer frontend remains disabled for live use.

## 2 January 2027 | T-07 confirm or reopen verification

179 backend tests passed on PostgreSQL. The 28 incident tests cover closing, reopening, refused answers, access, two forced rollbacks and three cases of parallel answers. Django checks found no issues or missing migrations. All 44 Postman requests passed on a local server with a disposable database and the demo data, run from the command line with Newman. The answer buttons in the live pages were not tested, because they come with T-08.

Independent review of exact PR head a33317e: 180 backend tests passed (179 repository tests and one additional real JWT full cycle). Two reopen and resume cycles retained the original task ID and work notes, and final confirmation closed the report and incident. 42 frontend tests passed and the existing parsers accepted actual response samples. PR #13 merged at 9a6749f. No independent Postman rerun or live citizen answer browser test.

## 2 January 2027 | T-08 live officer task integration

After T-06 merged at ce92a91, TASK_API_READY was enabled on feature/4.10-officer-integration. Two real API submissions generated tasks for CDA and RCB Sanitation in a separate seeded PostgreSQL database. The browser verified the CDA list, foreign task denial without report content, empty Water department list, accept, start with optional staff and progress note, blank and whitespace work note prevention, resolve and persisted notes/status on reload. The citizen saw the real Resolved status and work note and was prevented from entering officer routes. No live citizen answers were enabled. The database was removed. All 42 frontend tests and the production build passed. Lint passed with three existing warnings. All 151 backend tests passed in a disposable PostgreSQL test database, which Django removed. No system check issues. At that officer integration run, resume after actual citizen reopening, full T-10, Postman rerun and participant UAT remained outstanding.

## 2 January 2027 | T-08 live citizen answers and technical T-10 dry run

The T-07 API is connected via the typed answer adapter. Protected detail shows answer buttons only when can_respond is true. The POST uses the incident ID and explicit boolean; the page reads the updated report and history from the server. Ambiguous results originally blocked further actions until refresh. In a real browser with a new seeded PostgreSQL database, admin login and configuration counts, S3 Garbage to RCB Sanitation, S13 Streetlights to CDA, S11 Drainage and Sewerage pending review without task, department and citizen access denial, direct close, same-task reopen/resume/resolve and final close were verified. Both work notes remained after reload. Readback showed 3 reports, 3 incidents and 2 tasks, with two reports Closed and one PendingAdminReview. The database was removed. The 45 frontend tests, build and lint passed (three existing warnings). All 179 repository backend tests passed in a disposable PostgreSQL test database, with no system check issues. Team demo rehearsal, T-09 and participant UAT remain outstanding.


## 2 January 2027 | T-08 citizen answer recovery refinement

The live answer button is Solved. An HTTP 400 or uncertain reply triggers a single report read without an automatic answer resend, and the error remains visible. A failed follow-up read leaves actions locked. 49 frontend tests and production build passed, lint had zero errors and three existing warnings. The real browser lifecycle passed again, including injected 400, a lost successful response and a failed GET after a saved answer. The backend source is unchanged. See UI-65 to UI-67. Team rehearsal and participant UAT remain separate.
