# How CivSync works

One entry for each finished feature: the request flow, the files and functions, and the rules it enforces. Addresses, fields and errors are in `docs/api.md`.

## T-01 Accounts API (WBS 4.1, UC-01, UC-02)

All four addresses start in `civsync/urls.py`, which sends `/api/` to `accounts/urls.py`. All files below are in `backend/accounts`.

**The email rule:** `UserManager.normalize_email()` in `models.py` removes outer spaces and changes the email to lowercase. Registration, login, the login limit, the admin user form (`UserAdminForm.clean_email()` in `admin.py`) and `create_user()` all use it (DEC-026). Migration `0002_normalize_existing_emails.py` applies the same rule once to accounts saved earlier. It keeps their ids and passwords, and it stops without changing anything if two accounts would get the same email.

### Register: `POST /api/auth/register/`

1. `urls.py` sends the request to `RegisterView` in `views.py`. No login is needed.
2. `RegisterSerializer` checks that name, email and password are present and valid. It ignores every other field, such as role.
3. The view calls `register_citizen()` in `services.py`, which cleans the email.
4. `email_is_taken()` looks for the same email, ignoring capitals.
5. `password_problems()` rejects a password of only spaces, runs Django's password validators and compares the password with the name and email.
6. `User.objects.create_user()` in `models.py` stores the password as a hash and saves the user. The role is always Citizen.
7. If another request saved the same email a moment earlier, the database refuses the second one and the service returns the normal 400 `email` error.
8. `RegisteredUserSerializer` returns id, name, email and role with status 201.

### Login: `POST /api/auth/login/`

1. `urls.py` sends the request to `LoginView`, which extends the simplejwt login view.
2. `LoginRateThrottle` in `throttles.py` counts the attempt first. After 10 attempts in one minute for the same IP address and email, the answer is 429.
3. The counter is kept per server process, so a shared cache is needed when several server workers run.
4. `LoginSerializer` cleans the email and keeps the password exactly as typed.
5. simplejwt asks Django to find the `User` and check the password hash. There is no function of ours in `services.py` for this step.
6. Wrong details and inactive accounts both give 401 with the same message.
7. The answer holds an access token (30 minutes) and a refresh token (1 day).

### Refresh: `POST /api/auth/refresh/`

1. `urls.py` sends the request to `RefreshView`, which extends the simplejwt refresh view.
2. `RefreshSerializer` lets simplejwt check the signature, the type and the expiry time of the refresh token.
3. simplejwt then loads the `User` and checks that the account is active. No function in `services.py` is needed.
4. An invalid or expired token, or an inactive or deleted account, gives 401.
5. The answer holds a new access token. The refresh token stays the same.

### Current user: `GET /api/auth/me/`

1. The frontend sends the access token in the `Authorization: Bearer` header.
2. `JWTAuthentication` (set in `settings.py`) checks the token and loads the `User`. No token or an invalid token gives 401.
3. `urls.py` sends the request to `CurrentUserView`, which allows only logged-in users.
4. `CurrentUserSerializer` shapes the answer: id, name, email, role and department. No function in `services.py` is needed, because the view only returns the logged-in user.
5. Department is the id and name for an officer, and null for everyone else.

## T-02 Category list API (WBS 4.2, Increment 2, FR-06, UC-04)

1. `civsync/urls.py` passes GET `/api/configuration/categories/` to `configuration/urls.py` and its `category-list` route.
2. JWT authentication and `IsAuthenticated` in `configuration/views.py` allow all three active user roles. Missing, invalid or expired tokens and inactive accounts receive 401.
3. `CategoryListView.get()` calls `get_active_categories()` in `configuration/services.py`.
4. In one query, the service filters `Category` by `is_active=True` and uses `Case` and `When` to put Other last. All other names sort A to Z.
5. `CategorySerializer` in `configuration/serializers.py` exposes only id, name and description.
6. The view uses `many=True` and returns 200 with one array of any length. Authenticated writes receive 405.
7. `CategoryListTests` in `configuration/tests.py` checks access, results and unchanged records. The report form uses this API (T-08 part 1 below).

## T-08 part 1: live categories on the report form (WBS 4.9, FR-06, UC-04)

1. A logged-in citizen opens `/citizen/report`. `ProtectedRoute` checks the role and `ReportFormPage.tsx` opens.
2. The page calls `getCategories()` in `src/api/categories.ts`, which sends GET `/api/configuration/categories/` through `client.ts` with the login token.
3. `parseCategoryList()` checks the answer: a list with a unique positive id, a name and a description. Anything else shows an error.
4. The form shows the categories in the server's order and uses the database id as the value.
5. While loading, after an error or with an empty list, the category list and the Submit report button are disabled. Retry loads the list again and keeps the typed text. If the chosen category is no longer active, the choice is cleared.
6. `validateLiveDraft()` in `src/validation/report.ts` checks the category, a description of 10 to 1000 characters and the pin.
7. The form submits through the T-04 API. The `/preview` pages keep their own simulated categories.

## T-04 Submit report (WBS 4.3, UC-04)

Merged in PR #9 at 49058cf.

1. `civsync/urls.py` passes POST `/api/reports/` to `reports/urls.py` and its `report-list` route. `IsCitizen` on `ReportListView` gives 401 without a token and 403 to officers and administrators.
2. `SubmitReportSerializer` checks the four fields: an active category, a description of 10 to 1000 characters after trimming, and the limits of the pin. Wrong input gives 400 under the field name. Extra fields are ignored.
3. `ReportListView.post()` calls `submit_report()` in `reports/services.py` once. It rounds the pin to 6 decimals and uses the same pin for routing and saving (DEC-028).
4. Inside one `transaction.atomic()`, it creates the `Incident` (Open) and the `Report` (Submitted). If any step fails, nothing is saved (NFR-03).
5. `find_department()` in `configuration/services.py` takes the first active service area that contains the pin, where the border counts as inside, and returns the department of the rule for that category and area.
6. With a department, `create_task()` in `tasks/services.py` creates the Assigned task and the report becomes LinkedToIncident.
7. The category Other, a pin outside every area, no rule or an inactive department gives no department. The report becomes PendingAdminReview without a task (DEC-011, DEC-030).
8. `record_status_change()` in `incidents/services.py` saves each history entry, in the order of `docs/api.md`, with the citizen as the person who made the change.
9. `new_reference_number()` in `reports/models.py` uses the date in Pakistan. `SubmittedReportSerializer` returns the answer with status 201.
10. Tests: `SubmitReportTests` and `ReferenceNumberTests` in `reports/tests.py`, and `FindDepartmentTests` in `configuration/tests.py`.

## T-05 My reports and report detail (WBS 4.3, UC-06)

Merged in PR #11 at ffbb2f5.

1. `civsync/urls.py` passes GET `/api/reports/` and GET `/api/reports/{id}/` to `reports/urls.py` and its `report-list` and `report-detail` routes. `IsCitizen` gives 401 without a token and 403 to officers and administrators.
2. List: `ReportListView.get()` calls `get_my_reports()` in `reports/services.py`. It returns only the citizen's own reports, newest first. Reports with the same time are ordered by id, so the pages stay stable.
3. `PageNumberPagination` gives 20 reports per page, and a page that does not exist gives 404. `ReportListSerializer` shapes each item.
4. Detail: `ReportDetailView.get()` calls `get_report()`. No report gives 404. Then `IsReportOwner` in `reports/permissions.py` checks the owner, so another citizen's report gives 403 without any data (NFR-02).
5. `ReportDetailSerializer` shapes the answer. The location is returned as numbers. Each task shows only its department, status and work note.
6. `get_citizen_history()` in `incidents/services.py` returns the entries of this report, its incident and the incident's tasks, ordered by time and then id. Entries of other reports on the same incident are left out.
7. The report's own entries are found by report and not by incident, because a merge can move a report to another incident.
8. `can_respond()` in `incidents/services.py` is true only when the incident is Resolved and the citizen has not confirmed yet. T-07 uses the same function.
9. `HistoryEntrySerializer` in `incidents/serializers.py` never returns who made a change. T-06 task detail uses the same serializer.
10. Tests: `MyReportsTests`, `ReportDetailTests` and `TrackReportAccessTests` in `reports/tests.py`. They set the officer's status changes directly to isolate the citizen response tests.

## T-06 Officer task management (WBS 4.5, UC-08 and UC-09)

Merged in PR #12 at ce92a91.

1. `tasks/urls.py` routes GET list and detail and POST accept, start and resolve to `tasks/views.py`. Every view uses `IsDepartmentOfficer` for the role and `IsTaskDepartment` in `tasks/permissions.py` for the department. An officer without a department gets 403 on the list, the detail and the actions.
2. `TaskListView` calls `get_department_tasks()` in `tasks/services.py`, which returns only the tasks of the officer's department. It counts incident reports and returns all department statuses, newest first by creation time then id, 20 per page through `TaskListSerializer`.
3. For the detail and the actions, `TaskObjectView.get_object()` loads the task with `get_task()`, and `IsTaskDepartment` also compares the task's department with the officer's. An unknown task gives 404. A task of another department gives 403.
4. `TaskDetailView` uses `TaskDetailSerializer` in `tasks/serializers.py`. It includes report summaries, `get_other_departments()` and `get_officer_history()`. The shared `HistoryEntrySerializer` omits actors. Report history and citizen identities are excluded.
5. `TaskActionView` validates each request with its action serializer. `_lock_task()` locks the incident before the task and rechecks ownership. Each action runs in one transaction through response serialization.
6. `accept_task()` moves Assigned to Accepted and an Open incident to InProgress. `start_task()` moves Accepted or Reopened to InProgress and resumes a Reopened incident.
7. A blank staff name preserves the previous name. Progress notes go only to history. `resolve_task()` requires a work note and moves InProgress to Resolved without closing citizen reports.
8. Only the last non-cancelled task to finish resolves an InProgress incident and sets `resolved_at`. `_change_task_status()` and `_change_incident_status()` call `record_status_change()` in task-first order.
9. `tasks/tests.py` verifies the `DepartmentalTask` workflow, privacy, validation, rollback and simultaneous PostgreSQL requests.

## T-07 Confirm or reopen (WBS 4.6, UC-07)

1. `civsync/urls.py` passes POST `/api/incidents/{id}/respond/` to `incidents/urls.py` and its `incident-respond` route.
2. `RespondView.post()` in `incidents/views.py` loads the incident with `get_incident()`. An unknown incident gives 404. `IsCitizen` gives 401 without a token and 403 to officers and administrators.
3. `IsLinkedCitizen` in `incidents/permissions.py` allows only a citizen with a report on the incident. Everyone else gets 403 before the data is checked (NFR-02).
4. `RespondSerializer` requires `resolved`. A normal `BooleanField` reads a missing field in form data as false, which would reopen the incident. `RequiredBooleanField` gives 400 instead, for JSON and for form data.
5. `respond_to_resolution()` in `incidents/services.py` does the rest in one transaction. It locks the incident first, then its reports, then its Resolved tasks when it reopens. The officer actions of T-06 also lock the incident first, so an answer and a task action wait for each other (NFR-03).
6. After the locks it checks the link again. `can_respond()` allows an answer only when the incident is Resolved and this citizen has not confirmed yet. Otherwise the answer is 400.
7. Solved saves the confirmation. When all reports of the incident are confirmed, the incident and then its reports become Closed. Until then no status changes (DEC-029).
8. Still unresolved makes the incident Reopened, clears `resolved_at` and all confirmations, and then makes its Resolved tasks Reopened. Cancelled tasks do not change, no new task is created, and the work note and the field staff name stay.
9. `_change_status()` saves each new status with its history entry, with the citizen as the person who made the change. `RespondResultSerializer` returns only the status of the incident and of the citizen's report.
10. Tests: `incidents/tests.py` checks both answers, refused answers, access, rollback, the report detail and simultaneous PostgreSQL requests.

## WBS 4.9 / FR-09: optional device location (UC-04)

1. In the report form, the citizen clicks Use My Current Location to request browser permission using the Geolocation API.
2. The helper in `src/validation/geolocation.ts` requests a fresh location with a 12-second timeout and validates numeric coordinates and reported accuracy.
3. `ReportFormPage.tsx` stores the device fix separately from the selected issue pin.
4. `MapView.tsx` centers/zooms on the device location and displays a blue marker; manual issue-pin clicks remain available.
5. The citizen can select Set issue pin here or pick a different location. A delayed fix or denial does not overwrite the issue pin.
6. The displayed accuracy is approximate. The API-ready report payload uses only the selected issue pin, not the device fix.

## T-08 live report submission (UC-04, T-04 agreed contract)

1. The live report form calls `prepareReportSubmission()` in `src/api/reports.ts` to validate the selected active category, trimmed description and issue pin.
2. The function prepares numeric category ID, latitude and longitude rounded to six decimal places, and description.
3. `submitReport()` prepares POST /reports/ via the existing authenticated shared client and parses the agreed 201 response.
4. PendingAdminReview requires an Open incident and an empty departments array; LinkedToIncident requires a department.
5. A per-form submitter prevents concurrent duplicate calls. Transport failure, 5xx or invalid success is an unknown outcome, not evidence that the submission failed; do not automatically retry.
6. The protected form invokes the submitter on Submit report. A synchronous guard and disabled controls prevent repeated submissions. A successful receipt shows the server reference and department or pending-review explanation. No mock data enters protected pages.
7. A definitive validation or permission rejection retains the draft for correction. An ambiguous outcome locks the draft, tells the citizen to wait one minute and check My reports, and advises opening the report form again and submitting if the report is not there. There is no automatic retry or server-side idempotency guarantee. The receipt links to My reports.
8. Isolated browser tests against the real API and PostgreSQL verified Streetlights to CDA with one Assigned task, and Other to PendingAdminReview without a task. See the frontend test cases.

## T-08 live report list and detail (UC-06, T-05 agreed contract)

1. The protected citizen routes call getMyReports(page) or getReport(id) in src/api/reports.ts through the shared authenticated Axios client. T-05 is merged in PR #11 at ffbb2f5.
2. parseReportPage() and parseReportDetail() validate numeric IDs, pagination, known statuses, coordinates, nullable notes, ownership-safe response fields and history shapes. Requests use numeric pages, never follow arbitrary pagination addresses, and cancel on navigation.
3. MyReportsPage.tsx renders reference, category, submission date and primary status without descriptions. It handles loading, empty, errors, retry and page navigation.
4. ReportDetailPage.tsx renders description, selected location, department task statuses, latest work notes and the ordered StatusTimeline. PendingAdminReview is primary and suppresses department cards and citizen actions. Pending review displays report-specific history.
5. Report history retains the server's order, including equal timestamps. The response flag can_respond controls live answer button eligibility through the merged T-07 API.
6. REPORT_TRACKING_API_READY is true on feature/4.9-report-integration. Protected routes show real data, safe errors or an empty list, never simulated records. The development preview still shares visual components but keeps simulated state only.
7. Mock adapter tests and isolated browser-only GET response fixtures verified the contract and request states during preparation. A later real browser run with a separate seeded PostgreSQL database verified both submitted report receipts through My reports and detail after reload. Streetlights had a CDA Assigned task and four history entries. Other had Pending Admin Review, no task and two report-only history entries. A second citizen had an empty list and received HTTP 403 opening the first citizen’s detail, with no private fields displayed. At that time, officer and citizen response actions were disabled. The later T-08 citizen answer entry records the live integration.

## T-08 live officer task management (UC-08 and UC-09, T-06 agreed contract)

1. Agreed T-03 GET /tasks/?page=N and GET /tasks/{id}/ use getTasks() and getTask() in src/api/tasks.ts through the shared authenticated client. Parsers check numbers, task/incident status, page and detail shape, report summaries, nullable notes and ordered history.
2. TaskListPage.tsx displays task ID, category, date, status, location and report count with pagination, loading, empty, error and retry states.
3. TaskDetailPage.tsx displays linked report references and descriptions without citizen identities, task and incident status, location, field staff, work note, other departments and history.
4. prepareTaskAction() allows Assigned to accept, Accepted or Reopened to start, and InProgress to resolve. Start and resume send the same endpoint and optional field_staff_name and note. Resolve requires a trimmed work_note of 1 to 1000 characters.
5. submitTaskAction() sends the agreed POST and validates the returned task, ID and resulting status. A single pending action is allowed, unknown outcomes and invalid state lock further actions until refresh, and denied access hides task details.
6. The development preview stores its own stable synthetic task ID, optional staff and progress notes, and preserved resolution notes. Progress appears in citizen history, while staff name remains officer-side.
7. T-06 merged in PR #12 at ce92a91. TASK_API_READY is true in feature/4.10-officer-integration. Protected screens only receive real task records. GET and POST go from the task adapter to tasks/urls.py, views.py and serializers.py, then services.py, which checks department ownership and records valid status changes through the models.
8. The real browser verified the CDA list, foreign department denial, empty list, accept, start with optional inputs, mandatory work note, resolve and persisted status and history after reload. A citizen opened the actual report and saw the saved note and Resolved status. At that officer-only check the response buttons were unavailable. The later T-08 citizen answer check verified actual reopening and resume.

## WBS 4.9: Sign in as the website entry point

1. App.tsx redirects the root route to /login with Navigate and replace, keeping browser history free of the technical landing route.
2. LoginPage.tsx continues to perform the existing authenticated sign-in flow and routes signed-in users to their role portal.
3. AuthLayout.tsx links the CivSync brand to /login and removes the redundant Back to home link. Create account remains available.
4. HomePage.tsx is available at /dev/checks only in development, alongside the existing development-only preview routes.
5. Citizen report map, authentication, role protection and the existing API endpoints are unchanged.
6. Isolated browser checks verified the new initial screen, register link, developer checks, real seeded citizen login, signed-in root redirect and report form map. No complaint was submitted for this check.

## T-08 live citizen answers (UC-07, T-07 agreed contract)

1. ReportDetailPage.tsx displays the latest work notes and shows Solved and Still unresolved only when the server returns can_respond.
2. respondToResolution() in src/api/reports.ts sends POST /incidents/{incident id}/respond/ through the shared authenticated client with a JSON resolved boolean.
3. The backend incidents/urls.py routes to RespondView, which checks citizen ownership, validates RespondSerializer and calls respond_to_resolution() in incidents/services.py. Its transaction locks the incident and saves the report, task, incident and history changes through their models.
4. parseResolutionResult() validates the three agreed response shapes: Closed/Closed, Resolved/LinkedToIncident when other citizens have not confirmed, or Reopened/LinkedToIncident.
5. A synchronous UI guard and createResolutionSubmitter() block duplicate answers. submitResolutionAndReload() sends the answer once and calls getReport() for current statuses, task notes, history and eligibility after success, HTTP 400 or an uncertain outcome. No simulated transition or automatic answer resend is used.
6. An HTTP 400 displays the server detail when supplied and refreshes in place. A lost reply may already be saved. The page reads the report again and keeps an eligible answer locked until a deliberate refresh if the result is uncertain. Failed reads leave actions locked, with a distinct message if the write succeeded. Permission errors hide the record.
7. Reopening retains the original task ID and prior notes, and Resume uses the existing start endpoint. No new task or second-reopen escalation is introduced.
8. Real browser and PostgreSQL verified the full close and reopen/resume/resolve/close flows, with both work notes retained, department and citizen access limits, and persisted status after reload. See UI-58 to UI-64.

## T-09 Permission and regression tests (WBS 5.3, NFR-02)

1. backend/accounts/test_permissions.py extends tests.py in accounts, configuration, reports, tasks and incidents. PermissionCase.login_as sends a real JWT through the Django test client.
2. Module URLs route requests to views. JWT authentication loads the current user. Permissions check role, department, report owner or incident link before protected input is parsed.
3. Views use serializers for input and output. The services get_my_reports and get_department_tasks filter Report and DepartmentalTask rows before pagination.
4. check_pages compares both pages with expected IDs. Tests reuse tokens after role changes and transfers to verify that previous access ends.
5. TaskActionView calls accept_task, start_task or resolve_task. RespondView calls respond_to_resolution. For rejected writes, denied compares snapshot results for Report, Incident, DepartmentalTask and StatusHistory.
6. check_task and check_history verify approved department summaries and notes while checking actor and field staff privacy.
7. WBS 5.3.4 is deferred under T-20. Shared incidents exercise existing APIs only.
8. api_routes reads every address from Django's URL list, so a new address is checked automatically. A new public address must be added to EveryRouteTests.PUBLIC on purpose.
