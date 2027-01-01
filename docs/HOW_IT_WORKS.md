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
5. While loading, after an error or with an empty list, the category list and the Validate button are disabled. Retry loads the list again and keeps the typed text. If the chosen category is no longer active, the choice is cleared.
6. `validateLiveDraft()` in `src/validation/report.ts` checks the category, a description of 10 to 1000 characters and the pin.
7. The form does not submit yet. The report API exists (T-04 below), and the form is connected to it in T-08. The `/preview` pages keep their own simulated categories.

## T-04 Submit report (WBS 4.3, UC-04)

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

1. `civsync/urls.py` passes GET `/api/reports/` and GET `/api/reports/{id}/` to `reports/urls.py` and its `report-list` and `report-detail` routes. `IsCitizen` gives 401 without a token and 403 to officers and administrators.
2. List: `ReportListView.get()` calls `get_my_reports()` in `reports/services.py`. It returns only the citizen's own reports, newest first. Reports with the same time are ordered by id, so the pages stay stable.
3. `PageNumberPagination` gives 20 reports per page, and a page that does not exist gives 404. `ReportListSerializer` shapes each item.
4. Detail: `ReportDetailView.get()` calls `get_report()`. No report gives 404. Then `IsReportOwner` in `reports/permissions.py` checks the owner, so another citizen's report gives 403 without any data (NFR-02).
5. `ReportDetailSerializer` shapes the answer. The location is returned as numbers. Each task shows only its department, status and work note.
6. `get_citizen_history()` in `incidents/services.py` returns the entries of this report, its incident and the incident's tasks, ordered by time and then id. Entries of other reports on the same incident are left out.
7. The report's own entries are found by report and not by incident, because a merge can move a report to another incident.
8. `can_respond()` in `incidents/services.py` is true only when the incident is Resolved and the citizen has not confirmed yet. T-07 uses the same function.
9. `HistoryEntrySerializer` in `incidents/serializers.py` never returns who made a change. T-06 uses the same serializer.
10. Tests: `MyReportsTests`, `ReportDetailTests` and `TrackReportAccessTests` in `reports/tests.py`. They set the officer's status changes directly, because task actions are not built.

## T-06 Phase 1. Officer task list (WBS 4.5, UC-08)

1. The existing prefix in `civsync/urls.py` sends GET `/api/tasks/?page=1` to the `task-list` route in `tasks/urls.py`.
2. `TaskListView` in `tasks/views.py` uses `IsDepartmentOfficer` from `accounts/permissions.py`. Missing or invalid tokens give 401 and wrong roles give 403.
3. `get_department_tasks()` in `tasks/services.py` rejects officers without a department with 403. Only the authenticated officer supplies the department id.
4. The query reads all statuses of `DepartmentalTask` in `tasks/models.py`, joins the incident and category and counts reports linked to each incident.
5. Tasks are ordered by creation time and then id, both descending. `TaskListView.get()` uses `PageNumberPagination` for pages of 20. Missing pages give 404.
6. `TaskListSerializer` in `tasks/serializers.py` returns the eight agreed fields with numeric coordinates and no citizen details.
7. `TaskListTests` in `tasks/tests.py` checks access, isolation, counts, JSON fields, ordering, pagination, empty results and unsupported writes.
