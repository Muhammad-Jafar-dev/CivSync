# CivSync design traceability

This file proves that the code follows the project report (Chapters 3 and 4) and keeps a clear record of what is built and what remains. Update it in the same pull request whenever a file is created, a use case changes status or a design change is adopted.

Status values: **Done** (built and tested), **Built** (built, not yet tested by the team), **Next**, **Later** (this semester), **Next semester**.

## 1. Design to code

| Design artifact (report) | Where it is in the code | Status |
|---|---|---|
| Architecture, five layers (Figure 4.1) | Layer files in every module, see the README "Architecture" section | Done |
| Entity relationship diagram, 12 tables (Figure 4.18) | `models.py` in accounts, configuration, reports, incidents, tasks. Table names match the ERD exactly | Done |
| Class diagram, 13 classes (Figure 4.17) | 12 data classes are the models. The AI module is `ai/services.py`. Class operations are built as functions in each module's `services.py` | Models done, operations built with each feature |
| State diagrams (Figures 4.14 to 4.16) | `Report.Status`, `Incident.Status`, `DepartmentalTask.Status` in the models. Transition rules are listed in `docs/CONVENTIONS.md` section 3 and are enforced in `services.py` | Statuses done, transitions built with each feature |
| Activity and sequence diagrams (Figures 4.6 to 4.13) | The workflow logic in each module's `services.py` | Built with each feature |
| Non-functional requirements NFR-01 to NFR-03 | NFR-01: pagination, indexes, stateless JWT API. NFR-02: `accounts/permissions.py` plus object-level checks. NFR-03: one transaction in report submission | Foundation done, rest built with features |

### T-02 category list API (Increment 2)

Ziafat verified WBS 4.2 (Configuration module) against report section 5.1.2.
The primary links are FR-06 and UC-04 Submit Report, system action 1.1.
The API supplies active category names and short descriptions. The live report form displays them since PR #6 (T-08 part 1).
FR-42 and UC-16 Manage Categories are related through the records maintained in Django admin.
This endpoint alone does not complete either requirement or use case.

Figure 4.1 separates the API view and serializer from the service and model.
Under DEC-016 (Figure 4.17), `get_active_categories()` queries the existing Category model (Figure 4.18).

## 2. Use cases

| Use case | Module | Increment | Scope | Status |
|---|---|---|---|---|
| UC-01 Register Account | accounts | 1 | MVP | Built (forms connected to the accounts API) |
| UC-02 Log In | accounts | 1 | MVP | Built (forms connected to the accounts API) |
| UC-03 Reset Password | accounts | 1 | Stretch | Later |
| UC-04 Submit Report (manual category) | reports | 3 | MVP | API done (T-04, PR #9, 49058cf). Protected form connected and browser-verified on feature/4.9-report-integration (T-08) |
| UC-05 Join Existing Incident | reports | 3 | Stretch | Later |
| UC-06 Track Report | reports | 3 | MVP | API done (T-05, PR #11, ffbb2f5). Protected list and detail connected and browser-verified on feature/4.9-report-integration (T-08). Step 3, in-app notifications, comes with T-23 |
| UC-07 Confirm Resolution | incidents | 5 | MVP | API built (T-07) and live answer buttons verified (T-08). Notification and 7-day closing remain stretch T-23 and T-24 |
| UC-08 View Assigned Work | tasks | 4 | MVP | Department list/detail and protected officer pages connected and browser-verified (T-06, T-08) |
| UC-09 Process Departmental Task | tasks | 4 | MVP | Accept, start/resume and resolve built. FR-31 and FR-32 follow DEC-027. PostgreSQL rollback and concurrency verified. Protected accept/start/resolve verified in real browser (T-08); actual citizen reopen, same-task resume and second resolve verified in the real browser |
| UC-10 Link Related Reports | incidents | 5 | Next semester | Next semester |
| UC-11 Unlink Report | incidents | 5 | Next semester | Next semester |
| UC-12 Request Additional Department | tasks | 4 | Next semester | Next semester |
| UC-13 Return Task | tasks | 4 | Next semester | Next semester |
| UC-14 Manage Departments | configuration | 2 | MVP (Django admin) | Built |
| UC-15 Manage Officer Accounts | accounts | 2 | MVP (Django admin) | Built |
| UC-16 Manage Categories | configuration | 2 | MVP (Django admin) | Built |
| UC-17 Manage Service Areas (overlap check) | configuration | 2 | MVP (Django admin) | Built, overlap check tested |
| UC-18 Manage Responsibility Rules (one per category and area) | configuration | 2 | MVP (Django admin) | Built, constraint tested |
| UC-19 Review and Correct Reports | incidents | 5 | Next semester | Next semester |
| UC-20 Add Departmental Task | tasks | 4 | Next semester | Next semester |
| UC-21 Monitor Incidents | incidents | 5 | Next semester | Next semester |
| AI category suggestion (part of UC-04) | ai | 6 | Next semester | Next semester |

UC-14 to UC-18 use the Django admin site in the MVP. The React admin screens follow next semester.

## 3. What exists now

- **Backend:** all six modules with every layer file, all 12 tables with migrations, admin pages for configuration, the service area overlap check, role permissions, the demo data and its seed command, the health check, the accounts API (register, login, refresh, current user), the category list API, the submit report API (routing, one-transaction save, status history), the my reports and report detail APIs (owner check, tasks, status history), the officer task APIs (list, detail, accept, start, resolve), the answer API (confirm or reopen) and 201 tests.
- **Frontend:** routing, the API client, the Leaflet map component and a check page. Login and registration screens, shared AuthLayout, typed auth APIs, JWT session handling, and protected role landing pages are built. Register, login and sign out work with the accounts API; the citizen report form, list and detail use the live APIs (T-08). The protected officer pages use the merged T-06 API. Confirmation actions use the merged T-07 API and are browser-verified. Citizen form, list, status timeline, confirmation actions and officer task list/detail have a development-only simulated preview with no database writes.
- **Docs:** README, conventions, API design (Increment 1), progress list, this file, pull request template.

### T-09 permission evidence (WBS 5.3, related WBS 4.8, NFR-02)

DONE on `feature/5.3-permission-tests`. All 201 backend tests passed on isolated PostgreSQL on 2 Jan. New methods are in `backend/accounts/test_permissions.py`. Existing module tests are in each app's `tests.py`.

| WBS | Requirement | Evidence | Result |
|---|---|---|---|
| 5.3.1 | Protected requests without authentication return 401 | Existing accounts, configuration, reports, tasks and incidents token tests plus `test_only_the_agreed_routes_are_public`, `test_missing_token_for_valid_action_states` and `test_rejected_tokens` | Passed |
| 5.3.2 | UC-08 and UC-09 restrict task reads and actions to the current department | `test_department_pages_with_mixed_tasks`, `test_reassignment_with_same_token`, `test_foreign_actions_even_with_overrides` | Passed |
| 5.3.3 | UC-04, UC-06 and UC-07 protect report ownership and incident responses | Reports `test_extra_fields_cannot_change_the_report`, `test_report_of_another_citizen_is_refused`, new `test_owner_pages_ignore_forged_filters` and `test_foreign_response_preserves_prior_confirmation` | Passed |
| 5.3.4 | Nearby search and join privacy (UC-05) | Deferred under T-20. No join endpoint tested. | Deferred |

`test_system_administrator_permission` checks that only the administrator role passes IsSystemAdministrator. `test_shared_incident_and_action_responses` checks the existing task, report and history responses. `test_public_health_exact_response` verifies the contract Jafar approved in DEC-032.

## 4. Files still to be created

| When | File or folder | Purpose |
|---|---|---|
| Increment 1 | Code inside `accounts/services.py`, `serializers.py`, `views.py`, `urls.py`, and the new `accounts/throttles.py` | Built: register, login, token refresh, current user, login attempt limit. Tests in `accounts/tests.py`. Request flows in `docs/HOW_IT_WORKS.md` |
| Increment 1 | `frontend/src/types/index.ts` | Built: CurrentUser and Role API types |
| Increment 1 | `frontend/src/auth/AuthContext.tsx`, `frontend/src/auth/roleHome.ts`, `frontend/src/components/ProtectedRoute.tsx`, `PortalLayout.tsx`, portal landing pages and `frontend/src/api/client.ts` | Built: login state, refresh, logout, guarded role routing; connected to the accounts API; frontend unit checks in `frontend/tests/auth.test.mjs` |
| Increment 1 | `frontend/src/pages/LoginPage.tsx`, `RegisterPage.tsx`, `frontend/src/components/AuthLayout.tsx`, `frontend/src/api/auth.ts` | Built: forms, validation and typed API calls; connected to the accounts API; frontend unit checks in `frontend/tests/auth.test.mjs` |
| Increment 3 | Code inside `configuration/services.py` (`find_department`), `reports/services.py` (`submit_report`), `reports/serializers.py`, `views.py`, `urls.py`, `incidents/services.py` (`record_status_change`) and `tasks/services.py` (`create_task`) | Built (T-04): submit report, routing, one-transaction save, status history. Tests in `reports/tests.py` and `configuration/tests.py`. Request flow in `docs/HOW_IT_WORKS.md` |
| Increment 3 | Code inside `reports/services.py` (`get_my_reports`, `get_report`), `reports/permissions.py` (`IsReportOwner`), `reports/serializers.py`, `views.py`, `urls.py`, `incidents/services.py` (`get_citizen_history`, `can_respond`) and `incidents/serializers.py` (`HistoryEntrySerializer`) | Built (T-05): my reports list and report detail with tasks and history. Tests in `reports/tests.py`. Request flow in `docs/HOW_IT_WORKS.md` |
| Increment 3 | `pages/citizen/ReportFormPage.tsx`, `MyReportsPage.tsx`, `ReportDetailPage.tsx`, `components/StatusTimeline.tsx` | Built: UI preview, live categories (`frontend/src/api/categories.ts`, `frontend/src/validation/report.ts`, PR #6), FR-09, typed submit and tracking adapters in `frontend/src/api/reports.ts`. T-04 protected form browser-verified on feature/4.9-report-integration. T-05 backend merged and protected tracking list/detail connected and browser-verified on feature/4.9-report-integration |
| Increment 4 | Code inside `tasks/services.py` (`get_department_tasks`, `get_task`, `get_officer_history`, `get_other_departments`, `accept_task`, `start_task`, `resolve_task`), `tasks/permissions.py` (`IsTaskDepartment`), `tasks/serializers.py`, `views.py` and `urls.py` | Built (T-06): department task list, task detail, accept, start or resume, and resolve. Tests in `tasks/tests.py`. Request flow in `docs/HOW_IT_WORKS.md` |
| Increment 4 | `pages/officer/TaskListPage.tsx`, `TaskDetailPage.tsx` | Built and verified: officer UI and typed adapters in `frontend/src/api/tasks.ts`; protected pages connected to T-06 on feature/4.10-officer-integration |
| Increment 5 | Code inside `incidents/services.py` (`get_incident`, `respond_to_resolution`), `incidents/permissions.py` (`IsLinkedCitizen`), `incidents/serializers.py` (`RespondSerializer`, `RespondResultSerializer`), `views.py` (`RespondView`) and `urls.py` | Built (T-07): confirm or reopen for UC-07. Tests in `incidents/tests.py`. Request flow in `docs/HOW_IT_WORKS.md` |
| Increment 5 | `incidents/management/commands/close_resolved_incidents.py` | Daily closing after seven days |
| Stretch | Password reset code and email text in `accounts/`, `pages/ForgotPasswordPage.tsx`, `ResetPasswordPage.tsx` | UC-03 |
| Stretch | Photo upload code in `reports/`, `backend/media/` (created automatically) | Photographs |
| Stretch | `components/NotificationList.tsx` | In-app notifications |
| Increment 6 | `ai/train.py`, `ai/data/` (training descriptions), trained model file | AI category suggestion |
| Next semester | `frontend/src/pages/admin/` pages | React admin portal replacing the Django admin |
| Testing (WBS 5.8) | `docs/testing/test_plan.md`, `docs/testing/test_cases.md` | Test plan and test cases for Chapter 6 |
| Deployment | Production settings and server setup | Demo server |

## 5. Design decisions and changes

| Date | Decision | Effect on the report | Status |
|---|---|---|---|
| 15 Dec 2026 | The category is stored on the incident, not on each report | Matches Figures 4.17 and 4.18 | Approved |
| 16 Dec 2026 | Password reset links are sent by email. Email is used for nothing else | Add one sentence to the scope section | Approved |
| 24 Dec 2026 | MVP this semester: core workflow only. Remaining use cases next semester | Increments table stays valid | Approved |
| 25 Dec 2026 | Django admin is used for configuration in the MVP. React admin screens next semester. Priority this semester is working core logic, not polished screens | None, the API, logic and data follow the design | Approved |
| 25 Dec 2026 | Demo data finalised by the team: three Rawalpindi Cantonment areas and two Islamabad sectors near Golra Mor, six departments, 22 rules. Replaces the earlier Rawalpindi-only plan, to show routing across authorities at a real boundary | Update the demo data description in the report if it names areas | Approved |
| 25 Dec 2026 | RCB demo departments renamed to RCB's own section names: RCB Roads becomes RCB Engineering, RCB Lighting becomes RCB Electrical. Routing is unchanged. I-14 garbage under CDA confirmed by a July 2026 source | None | Approved |
| 25 Dec 2026 | Class diagram operations are built as functions in each module's `services.py`, the usual Django practice | Explain this mapping in Chapter 5 when code is shown | Approved (DEC-016) |
| 25 Dec 2026 | Frontend development preview with simulated data, left out of production builds (DEC-025) | None | Approved |
| 27 Dec 2026 | Accounts API rules: lowercase emails, department as id and name in the current user response, Django password validators kept, and at most 10 login attempts per minute for the same IP address and email (DEC-026) | Mention the login limit under NFR-02 if security measures are listed | Approved |
| 27 Dec 2026 | The work note is required to resolve a task (DEC-027) | Correct FR-32 and UC-09, which make it optional | Approved |
| 1 Jan 2027 | API contract for reports, incidents and tasks (T-03, WBS 2.5): number format, history entries, null fields (DEC-024, DEC-028) | None. The user of each change is recorded (FR-26), but names are not shown | Approved |
| 1 Jan 2027 | Only Resolved tasks are reopened, and the incident closes when all linked citizens confirm (DEC-029) | Correct FR-16, UC-07, section 4.5.3 and the term "Reopened", which say all tasks | Approved |
| 1 Jan 2027 | A rule with an inactive department counts as no rule (DEC-030) | Add to FR-24 and UC-04 step 6B | Approved |
| 1 Jan 2027 | Notification records start with T-23 (DEC-031) | None. FR-04 is built after the MVP | Approved |

Development preview: `frontend/src/preview/`, `components/WorkflowLayout.tsx`, `types/workflow.ts` and `frontend/tests/workflow.test.mjs` illustrate the core workflow without authentication or database writes. Production routes remain role-protected; the protected form uses the merged T-04 submit API and was browser-verified on the integration branch. The T-05 list/detail APIs are merged and the protected tracking pages are connected and browser-verified on the integration branch. The T-06 task APIs are merged, and the live officer pages are connected and verified in T-08. The T-07 answer API is merged and its live buttons are connected and verified in T-08. Notification and 7-day closing remain stretch T-23 and T-24.

Frontend demo instructions: `docs/demo_frontend.md`. Frontend validation and planned integration checks: `docs/testing/frontend_test_cases.md`.

### Hamza Shahid, 25 December 2026
[WBS 2.6 wireframes](wireframes.md) map to pages/citizen, pages/officer and pages/admin under frontend/src. UC-01/02 use api/client.ts and auth/AuthContext.tsx with mocked adapter checks in frontend/tests/client.test.mjs. UC-04/06/07/08/09 share preview/WorkflowPreviewContext.tsx and preview/workflow.ts. WorkflowGateway in types/workflow.ts describes UI needs only. No server payloads or new URLs have been agreed. See [test evidence](testing/frontend_test_cases.md), [UAT](testing/user_acceptance_checklist.md) and [WBS 6.5](demo_frontend.md).

WBS 4.7 offline research: `backend/ai/train.py`, `data/category_samples.csv` and `data/baseline_metrics.json` record a synthetic TF-IDF/logistic-regression baseline. This is not real-data evaluation or a deployed AI service; runtime integration and related-report ranking remain later work.

### Hamza Shahid, 27 December 2026
UC-07 and UC-09: preview requires officer work note before resolving; citizen sees the note before deciding, reopening preserves the same task and prior notes, resume sets InProgress. UC-04 and UC-06: pending administrative review still has an Open incident in the model, no task and no department card, Pending Admin Review is the primary citizen status. See updated preview workflow and tests. The APIs are built (T-06, T-07), and the live pages were connected and browser-verified in T-08 (PR #14). Second reopen admin escalation is deferred.

### Hamza Shahid, 31 December 2026

FR-09 / UC-04: `frontend/src/validation/geolocation.ts`, `components/MapView.tsx` and `pages/citizen/ReportFormPage.tsx` separate the approximate device location from the citizen's selected issue pin. `tests/geolocation.test.mjs` and an isolated browser verify synthetic location, permission denial and delayed results. T-08 / UC-04 request preparation: `src/api/reports.ts` and `tests/reports.test.mjs` exercise the proposed T-04 contract through the shared client using mocked transport only. T-04 persistence and routing were later verified independently on 1 January in a disposable database; the protected form connection was subsequently implemented and verified on 1 January.

UC-06 / T-08 tracking preparation (1 January 2027): proposed list and detail adapters, pagination, request states, shared display and history are implemented locally and tested against synthetic API responses. Pending admin review displays the report status and no task card. At the time of preparation, protected routes were disabled. T-05 is now merged and the protected list/detail pages are connected and browser-verified. The UC-07 answer API is built (T-07), and the live buttons were connected and browser-verified in T-08 (PR #14). Notifications (T-23) and 7-day closing (T-24) remain stretch work.

UC-08 and UC-09 / T-08 officer preparation (1 January 2027): proposed department task read and action adapters, task ID, optional start/resume inputs, required resolution note, request states, and safe mutation handling verified locally against synthetic responses. The preview preserves task ID and prior work notes after reopen. T-06 subsequently verified persistence and department permissions through live HTTP. The officer UI used mocks during preparation. On 2 January, real browser verification demonstrated the department list, detail, accept, start and resolve, note persistence and citizen readback on feature/4.10-officer-integration. The later T-08 full-cycle browser run verified actual citizen reopen and same-task resume.

UC-04 / T-08 live submission (1 January 2027): the protected ReportFormPage.tsx uses createReportSubmitter() and prepareReportSubmission() in api/reports.ts to send the selected category, description and numeric issue coordinates to T-04 through client.ts. The actual 201 receipt was shown in a browser and the saved records were checked independently for CDA routing and Other pending review. That submission-only run did not test the live list, officer actions or citizen response. See UI-16 and UI-40 to UI-43 in the frontend test cases.

UC-06 / T-08 live tracking (1 January 2027): MyReportsPage.tsx and ReportDetailPage.tsx call getMyReports() and getReport() through api/reports.ts and the shared authenticated client. A separate database and real browser verified two receipt-to-list-to-detail flows, persisted references after reload, CDA and pending-review presentation, an empty list and 403 without rendering private data. See UI-47 to UI-51. The later T-08 integration connected the officer task and citizen response APIs.

UC-07 / T-08 live citizen answers (2 January 2027): api/reports.ts and ReportDetailPage.tsx use the agreed T-07 endpoint, server eligibility, valid response shapes and safe duplicate-action handling. The real browser verified direct close, reopen without new task, same-task resume, subsequent resolution and final close, preserving work notes and history. This follows the incident and task state diagrams (Figures 4.14 to 4.16), DEC-027 to DEC-029 and NFR-02/NFR-03. The technical demo used a disposable database; formal UAT is not claimed.
