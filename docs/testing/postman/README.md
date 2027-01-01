# Postman API checks (WBS 5.2)

Import `CivSync-MVP.postman_collection.json` into Postman using Import > File.

1. Create and select a local private Postman environment. Set test_email and test_password to a disposable demo account. Set registration_email and registration_password only if you want to create a fresh test account in the disposable database. Keep the access_token and refresh_token variables empty until the login request runs.
2. Mark passwords and tokens as sensitive/secret in your environment. Never commit an exported environment containing actual values.
3. Start Django and PostgreSQL. Run 01 Health first. Expected HTTP 200 and status ok.
4. Run the Accounts requests one by one. Login captures the tokens into the selected local environment. Current user uses access_token; refresh uses refresh_token. Repeat the tests for Citizen and DepartmentOfficer accounts (SystemAdministrator if available).
5. Test invalid registration, incorrect password and no-token requests. Record actual HTTP codes and results; do not assume they passed.
6. Reports, tasks and confirmation use the new API contracts from docs/api.md when documented. Add their positive and negative tests in this collection rather than guessing routes.

The accounts API (PR #4) and the category list API (PR #5) are now merged, so the Accounts requests can be run. The submit report API is built (T-04), and its requests are added with T-05. The other report and task APIs do not exist yet. At the time this collection was prepared, actual API checks were blocked by local backend configuration and missing account/report/task routes. These are prepared requests and assertions, not completed backend tests. Frontend browser preview is separate.

## 25 December review
Folder 01 pairs GET health (200, status ok) with an empty POST to that same URL (405 expected from the GET-only view in backend/civsync/views.py). Keep both unauthenticated. The negative case checks the method restriction. It adds no route. Local health was unreachable in this run. JSON and script syntax were checked offline only.

The accounts API is merged, so folder 02 can be run. Verify registration returns Citizen, then check invalid fields, incorrect password, missing bearer and invalid refresh alongside successful login, profile and refresh. Confirm exact error codes with the owner. Once the report and task APIs are built (T-04 to T-07), use separate test accounts to verify another citizen's report and a different department's task cannot be read or changed. Check that denied operations leave history unchanged.

## Later 25 December direct HTTP results
The local server now responds. GET /api/health/ returned 200 with status ok, POST /api/health/ returned 405, and the planned /api/auth/me/ returned 404. These results were checked directly, not via a Postman run. Execute the existing collection against the local backend as the next step; account tests were blocked at that time and can be run since PR #4.
