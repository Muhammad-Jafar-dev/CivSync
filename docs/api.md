# CivSync API design

Endpoints are designed here at the start of each increment, before they are built. All URLs start with `/api/`. "Anyone" means no login is needed.

## Available now

| Method | URL | Who | Returns |
|---|---|---|---|
| GET | `/api/health/` | Anyone | `{"status": "ok"}` |

## Increment 1: accounts

Built (T-01):

| Method | URL | Who | Sends | Returns |
|---|---|---|---|---|
| POST | `/api/auth/register/` | Anyone | name, email, password | 201: `{id, name, email, role}`. Role is always Citizen. A role or department in the request is ignored |
| POST | `/api/auth/login/` | Anyone | email, password | 200: `{access, refresh}` |
| POST | `/api/auth/refresh/` | Anyone | refresh | 200: `{access}` |
| GET | `/api/auth/me/` | Logged-in user | nothing | 200: `{id, name, email, role, department}`. Department is `{id, name}` for officers and null for others |

Errors:

| URL | Status | When |
|---|---|---|
| register | 400 | A field is missing or invalid, the email is already used, or the password is weak. Messages are listed under `name`, `email` or `password` |
| login | 400 | A field is missing |
| login | 401 | Wrong details, or the account is inactive |
| login | 429 | More than 10 attempts in one minute for the same IP address and email |
| refresh | 400 | The `refresh` field is missing |
| refresh | 401 | The token is invalid or expired, or its account is inactive or deleted |
| me | 401 | No token, or an invalid token |

Rules:
- Emails are trimmed and lowercased, so capitals never matter. If two registrations with the same email arrive together, the second gets the normal 400 under `email`.
- Passwords are used exactly as typed, including spaces, but a whitespace-only password is rejected. They are never returned.
- After upgrading from pre-Accounts-API data, run `python manage.py migrate` before starting the API. Existing emails are normalized without changing account IDs or passwords. If two existing accounts normalize to the same email, migration stops before changing either account; the project team must resolve the conflict explicitly.
- Every login attempt counts towards the limit, including successful ones. The counter is kept per server process, so a shared cache is needed when several server workers run. The limit uses the connection address, so it must be reviewed if the server runs behind a proxy.

Planned (stretch):

| Method | URL | Who | Sends | Returns |
|---|---|---|---|---|
| POST | `/api/auth/password-reset/` | Anyone | email | 200 with the same message whether or not the email exists |
| POST | `/api/auth/password-reset/confirm/` | Anyone | uid, token, new password | 200, or 400 if the link is invalid or expired |
| GET | `/api/notifications/` | Logged-in user | nothing | the user's own notifications, paginated |
| PATCH | `/api/notifications/{id}/read/` | Owner only | nothing | 200, marked as read |

There is no logout endpoint. The frontend deletes the token.

## Increment 2: configuration (T-02, WBS 4.2)

Implemented on `feature/4.2-categories-api`. Approved contract for FR-06 and UC-04 action 1.1, related to FR-42 and UC-16.

`GET /api/configuration/categories/` accepts a JWT Bearer access token from any active
Citizen, DepartmentOfficer or SystemAdministrator. No body or query parameters are required.

- 200 returns one JSON array of all active categories ordered by name, including Other only when active.
- Each object contains exactly `id` (integer), `name` and `description` (strings) from the database.
- The array is unpaginated even above 20 records. An empty result is `[]`.
- 401 covers missing, invalid or expired tokens and inactive accounts.
- 405 applies to authenticated POST, PUT, PATCH and DELETE. No request changes category records.

## Increment 3: reports (to be designed)

## Increment 4: tasks (to be designed)
