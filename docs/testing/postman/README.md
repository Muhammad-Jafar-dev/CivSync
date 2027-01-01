# Postman API checks (WBS 5.2)

Import `CivSync-MVP.postman_collection.json` into Postman using Import > File.

1. Create and select a local private Postman environment. Set test_email and test_password to a disposable demo account. Set registration_email and registration_password only if you want to create a fresh test account in the disposable database. Keep the access_token and refresh_token variables empty until the login request runs.
2. Mark passwords and tokens as sensitive/secret in your environment. Never commit an exported environment containing actual values.
3. Start Django and PostgreSQL. Run 01 Health first. Expected HTTP 200 and status ok.
4. Run the Accounts requests one by one. Login captures the tokens into the selected local environment. Current user uses access_token; refresh uses refresh_token. Repeat the tests for Citizen and DepartmentOfficer accounts (SystemAdministrator if available).
5. Test invalid registration, incorrect password and no-token requests. Record actual HTTP codes and results; do not assume they passed.
6. Run folder 03 Reports as described below.
7. Run folder 04 Departmental tasks and confirmation directly after folder 03, as described below.

## Folder 03: reports (T-04 and T-05)
The report requests are ready. Use a local database loaded with seed_demo, because the requests need the demo areas and rules. Submit a report saves a real report each time.

Set these variables in your private environment:

| Variable | Value |
|---|---|
| test_email, test_password | A demo Citizen account. Officers and administrators get 403 |
| other_email, other_password | A second demo Citizen account, different from test_email |

Mark other_password and other_access_token as sensitive too. The requests save these variables themselves, so leave them empty:

| Variable | Saved by |
|---|---|
| access_token, refresh_token | Login (test account) in folder 02 |
| category_id | Category list (with token) |
| report_id | Submit a report |
| other_access_token | Login as a second citizen. It does not change access_token |

Run order:
1. Login (test account) in folder 02. Run Refresh access token if the access token is older than 30 minutes.
2. All requests of folder 03 from top to bottom. My reports expects the newest report to be report_id, and Report detail expects four history entries, so run them directly after Submit a report.

## Folder 04: departmental tasks (T-06) and confirmation (T-07)
The task and confirmation requests are ready. They use the newest Streetlights task of the Capital Development Authority, which Submit a report in folder 03 creates. The actions change the saved task, and the answers change the saved incident and report.

Set these variables in your private environment:

| Variable | Value |
|---|---|
| officer_email, officer_password | The demo officer of the Capital Development Authority, for example officer.cda@example.com |
| other_officer_email, other_officer_password | A demo officer of another department, for example officer.sanitation@example.com |

Mark both passwords and both officer tokens as sensitive too. The requests save these variables themselves, so leave them empty:

| Variable | Saved by |
|---|---|
| officer_access_token | Login as an officer. It does not change access_token |
| other_officer_access_token | Login as an officer of another department |
| task_id | Department tasks |
| incident_id | Report detail before the answer |

Run order:
1. Login (test account) in folder 02, then all requests of folder 03. The citizen requests of folder 04 use the access_token of that login, the report_id and the other_access_token of folder 03.
2. All requests of folder 04 from top to bottom. The incident ends as Closed, so run folder 03 again before the next run of folder 04.

## Status

The accounts API (PR #4) and the category list API (PR #5) are now merged, so the Accounts requests can be run. The submit report, my reports and report detail APIs are built (T-04, T-05), and their requests are in folder 03. The officer task APIs (T-06) and the confirmation API (T-07) are built, and their requests are in folder 04. On 2 Jan 2027, all 44 requests of folders 01 to 04 passed on a local server with a new database and the demo data, run from the command line with Newman. On 1 Jan 2027, all 32 requests of folders 01 to 04 passed on a local server with a new database and the demo data. On 1 Jan 2027, all 19 requests of folders 01 to 03 passed on a local server with a new database and the demo data. At the time this collection was prepared, actual API checks were blocked by local backend configuration and missing account/report/task routes. At that time, these were prepared requests and assertions, not completed backend tests. Frontend browser preview is separate.

## 25 December review
Folder 01 pairs GET health (200, status ok) with an empty POST to that same URL (405 expected from the GET-only view in backend/civsync/views.py). Keep both unauthenticated. The negative case checks the method restriction. It adds no route. Local health was unreachable in this run. JSON and script syntax were checked offline only.

The accounts API is merged, so folder 02 can be run. Verify registration returns Citizen, then check invalid fields, incorrect password, missing bearer and invalid refresh alongside successful login, profile and refresh. Confirm exact error codes with the owner. Folder 03 checks with a second account that another citizen's report cannot be read. Folder 04 checks with separate test accounts that an officer of another department and a citizen cannot read a task. The backend tests check that denied operations leave the task and the history unchanged.

## Later 25 December direct HTTP results
The local server now responds. GET /api/health/ returned 200 with status ok, POST /api/health/ returned 405, and the planned /api/auth/me/ returned 404. These results were checked directly, not via a Postman run. Execute the existing collection against the local backend as the next step; account tests were blocked at that time and can be run since PR #4.
