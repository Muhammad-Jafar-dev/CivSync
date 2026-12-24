# CivSync API design

Endpoints are designed here at the start of each increment, before they are built. All URLs start with `/api/`. "Anyone" means no login is needed.

## Available now

| Method | URL | Who | Returns |
|---|---|---|---|
| GET | `/api/health/` | Anyone | `{"status": "ok"}` |

## Increment 1: accounts (planned)

| Method | URL | Who | Sends | Returns |
|---|---|---|---|---|
| POST | `/api/auth/register/` | Anyone | name, email, password | 201: id, name, email, role (always Citizen) |
| POST | `/api/auth/login/` | Anyone | email, password | access token, refresh token |
| POST | `/api/auth/refresh/` | Anyone | refresh token | new access token |
| GET | `/api/auth/me/` | Logged-in user | nothing | id, name, email, role, department |
| POST | `/api/auth/password-reset/` | Anyone | email | 200 with the same message whether or not the email exists (stretch) |
| POST | `/api/auth/password-reset/confirm/` | Anyone | uid, token, new password | 200, or 400 if the link is invalid or expired (stretch) |
| GET | `/api/notifications/` | Logged-in user | nothing | the user's own notifications, paginated (stretch) |
| PATCH | `/api/notifications/{id}/read/` | Owner only | nothing | 200, marked as read (stretch) |

There is no logout endpoint. The frontend deletes the token.

## Increment 3: reports (to be designed)

## Increment 4: tasks (to be designed)
