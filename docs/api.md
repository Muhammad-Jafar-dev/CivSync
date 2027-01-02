# CivSync API design

Endpoints are designed here at the start of each increment, before they are built. All URLs start with `/api/`. "Anyone" means no login is needed.

## Available now

| Method | URL | Who | Returns |
|---|---|---|---|
| GET | `/api/health/` | Anyone | `{"status": "ok", "service": "CivSync API"}` |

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

Built (T-02, PR #5). Approved contract for FR-06 and UC-04 action 1.1, related to FR-42 and UC-16.

`GET /api/configuration/categories/` accepts a JWT Bearer access token from any active
Citizen, DepartmentOfficer or SystemAdministrator. No body or query parameters are required.

- 200 returns one JSON array of active categories ordered A to Z by name, with Other last when active.
- Each object contains exactly `id` (integer), `name` and `description` (strings) from the database.
- The array is unpaginated even above 20 records. An empty result is `[]`.
- 401 covers missing, invalid or expired tokens and inactive accounts.
- 405 applies to authenticated POST, PUT, PATCH and DELETE. No request changes category records.

## Increments 3 to 5: reports, incidents and tasks (T-03, WBS 2.5)

Status: **agreed by Jafar and Hamza on 1 January 2027.** Submit a report (T-04), my reports and report detail (T-05) are **built**. The officer list, detail and actions (T-06, PR #12) are **built**. The citizen's answer (T-07) is **built**. T-08 connects the pages. Decisions: DEC-024 and DEC-027 to DEC-031.

### General rules
- Every request needs the login token.
- Category is sent as an **id** and returned as its **name**. The ids in the examples are only examples.
- `latitude` and `longitude` are returned as **numbers**, never text. Latitude is from -90 to 90 and longitude from -180 to 180. The server rounds them to 6 decimals.
- Times are ISO text with a time zone, for example `2027-01-04T10:15:00+05:00`. They can include fractions of a second.
- Outer spaces are removed from every text. Fields that are not in this contract are ignored.
- Lists have 20 items per page, newest first: `{"count": 42, "next": "address or null", "previous": null, "results": []}`.
- The server checks every rule and permission itself. Page checks only help the user.
- Status values are listed in `docs/CONVENTIONS.md`, section 3.

**Errors**

| Error | When | Body |
|---|---|---|
| 400 | A field is missing or wrong | `{"description": ["message"]}` with the name of each wrong field |
| 400 | The move is not allowed from the current status, or the JSON cannot be read | `{"detail": "message"}` |
| 401 | Not logged in | `{"detail": "message"}` |
| 403 | Wrong role, or a record that is not yours | `{"detail": "message"}` |
| 404 | The record or the list page does not exist | `{"detail": "message"}` |
| 405 | The address does not support this method | `{"detail": "message"}` |

For any other error, or no connection, the page shows a general message and keeps the typed data (UC-04, 6A and 6C).

**Fields that can be null.** Every other field always has a value. Lists can be empty (`[]`) but are never null.

| Field | Null when |
|---|---|
| `next`, `previous` | There is no such page |
| `field_staff_name` | No name has been saved yet |
| `work_note` | The task has never been resolved |
| `history[].department` | The entry is about a report or an incident |
| `history[].from_status` | It is the first entry of that report, incident or task |
| `history[].note` | No note was written |

**History**
- One entry is `{entity, department, from_status, to_status, note, changed_at}`. `entity` is `Report`, `Incident` or `Task`.
- Oldest first. Entries with the same time keep the order in which they were saved (`changed_at`, then `id`).
- The citizen sees the entries of their own report, the incident and its tasks. The officer sees the entries of the incident and its tasks.
- The system records who made each change, but the API never returns the name.

Each action saves its history entries in this order:

| Action | Entries |
|---|---|
| Submit, department found | Report null to Submitted, Incident null to Open, Task null to Assigned, Report Submitted to LinkedToIncident |
| Submit, admin review | Report null to Submitted, Incident null to Open, Report Submitted to PendingAdminReview |
| Accept, start, resolve | The task first, then the incident if its status changes. A note is saved on the task entry |
| Solved, incident closes | The incident, then its reports |
| Still unresolved | The incident, then its reopened tasks |

### Submit a report (T-04, UC-04)
Built (T-04). `POST /api/reports/`, Citizen only.

```json
{ "category": 5, "description": "The streetlights on our street have been off for ten days.", "latitude": 33.6139, "longitude": 72.967 }
```

201 (demo report S13, sector I-14):

```json
{
  "id": 12, "reference_number": "CS-270104-A1B2C3", "category": "Streetlights",
  "status": "LinkedToIncident", "submitted_at": "2027-01-04T10:15:00+05:00",
  "incident": { "id": 9, "status": "Open" },
  "departments": ["Capital Development Authority"]
}
```

- All four fields are required. The description has 10 to 1000 characters after trimming. The category must exist and be active.
- The report goes to **Pending Admin Review** when the category is Other, the pin is outside every active service area, no rule matches, or the rule's department is inactive. Then `status` is `PendingAdminReview`, `incident.status` is `Open` and `departments` is `[]`. There is an incident but no task.
- The incident, the report, the task (if any) and the history are saved in one transaction. If one fails, nothing is saved.

### My reports (T-05, UC-06)
Built (T-05). `GET /api/reports/?page=1`, Citizen only. Only the citizen's own reports. Each item:

```json
{ "id": 12, "reference_number": "CS-270104-A1B2C3", "category": "Streetlights", "status": "LinkedToIncident", "incident_status": "Open", "submitted_at": "2027-01-04T10:15:00+05:00" }
```

### Report detail (T-05, UC-06)
Built (T-05). `GET /api/reports/{id}/`, only the citizen who submitted it. The history in this example is shortened.

```json
{
  "id": 12, "reference_number": "CS-270104-A1B2C3", "category": "Streetlights",
  "description": "The streetlights on our street have been off for ten days.",
  "latitude": 33.6139, "longitude": 72.967,
  "status": "LinkedToIncident", "submitted_at": "2027-01-04T10:15:00+05:00",
  "incident": { "id": 9, "status": "Resolved" },
  "tasks": [ { "department": "Capital Development Authority", "status": "Resolved", "work_note": "Lamp replaced" } ],
  "is_confirmed": false, "can_respond": true,
  "history": [
    { "entity": "Task", "department": "Capital Development Authority", "from_status": "InProgress", "to_status": "Resolved", "note": "Lamp replaced", "changed_at": "2027-01-04T15:00:00+05:00" },
    { "entity": "Incident", "department": null, "from_status": "InProgress", "to_status": "Resolved", "note": null, "changed_at": "2027-01-04T15:00:00+05:00" }
  ]
}
```

- `can_respond` is true only when the incident is Resolved and this citizen has not confirmed yet. The page shows Solved and Still unresolved only then.
- In Pending Admin Review, `incident.status` is `Open`, `tasks` is `[]` and `can_respond` is `false`.
- Officer names, field staff names and other citizens' data are never returned.

### Solved or still unresolved (T-07, UC-07)
Built (T-07). `POST /api/incidents/{incident id}/respond/`, a citizen with a report on that incident. `resolved` is required.

```json
{ "resolved": true }
```

| Sent | Result | Answer (200) |
|---|---|---|
| `true`, all linked citizens have confirmed | The incident and its reports become Closed | `{"incident_status": "Closed", "report_status": "Closed"}` |
| `true`, others have not confirmed yet | Only this confirmation is saved | `{"incident_status": "Resolved", "report_status": "LinkedToIncident"}` |
| `false` | The incident and its Resolved tasks become Reopened. Cancelled tasks do not change. No new task is created. Earlier confirmations are cleared | `{"incident_status": "Reopened", "report_status": "LinkedToIncident"}` |

- In the MVP an incident has one citizen, so `true` closes it at once.
- 400 if the incident is not Resolved, or this citizen already confirmed.
- In the MVP a citizen can reopen more than once. Sending the second reopen to the Administrator is next semester.

### Department tasks (T-06, UC-08)
`GET /api/tasks/?page=1`, Department Officer only. Officers without a department receive 403. All statuses in the officer's department are included. Query parameters cannot change the department. Both created_at and id sort descending, in that order. Each item:

```json
{ "id": 7, "status": "Assigned", "category": "Streetlights", "latitude": 33.6139, "longitude": 72.967, "incident_status": "Open", "report_count": 1, "created_at": "2027-01-04T10:15:00+05:00" }
```

### Task detail (T-06, UC-08)
`GET /api/tasks/{id}/`, an officer of that department. The history in this example is shortened.

```json
{
  "id": 7, "status": "InProgress", "department": "Capital Development Authority", "category": "Streetlights",
  "latitude": 33.6139, "longitude": 72.967,
  "field_staff_name": "Team A", "work_note": null, "created_at": "2027-01-04T10:15:00+05:00",
  "incident": { "id": 9, "status": "InProgress" },
  "reports": [ { "reference_number": "CS-270104-A1B2C3", "description": "The streetlights on our street have been off for ten days.", "submitted_at": "2027-01-04T10:15:00+05:00" } ],
  "other_departments": [],
  "history": [
    { "entity": "Task", "department": "Capital Development Authority", "from_status": "Accepted", "to_status": "InProgress", "note": "Team sent to check the lamps", "changed_at": "2027-01-04T12:00:00+05:00" }
  ]
}
```

- Each item of `other_departments` is `{"department": "name", "status": "Assigned"}`.
- No citizen name or email is returned.

### Task actions (T-06, UC-09)
An officer of that department. Each returns 200 with the full task detail above.

Optional fields can be left out or blank, but null gives 400.

The three text inputs use standard DRF `CharField` validation. Numbers become text. Booleans, arrays and objects give a field error. The required `work_note` also rejects null.

| Address | Allowed from | Sends | Effect on the incident |
|---|---|---|---|
| `POST /api/tasks/{id}/accept/` | Assigned | nothing | Open becomes InProgress. Otherwise no change |
| `POST /api/tasks/{id}/start/` | Accepted or Reopened | `field_staff_name` (optional, up to 100), `note` (optional, up to 1000) | Reopened becomes InProgress. Otherwise no change |
| `POST /api/tasks/{id}/resolve/` | InProgress | `work_note` (**required**, not blank, up to 1000) | Becomes Resolved when all tasks that are not Cancelled are Resolved. Otherwise it stays InProgress |

- Start and Resume use the same `/start/` address.
- The `note` sent with start is saved only in the history, and the citizen sees it. A blank note is saved as null.
- The `work_note` is saved on the task and also as the `note` of its Resolved history entry.
- After a reopen, `work_note` shows the last note until a new one replaces it. The old note stays in the history.
- If `field_staff_name` is not sent or is blank, the saved name stays.
- The task, the incident and the history are saved in one transaction. Each task action and citizen answer locks the incident first, so two people cannot make the same move twice.

Not in this contract: photographs, nearby search and join, notifications, return task, department requests, admin review actions, second reopen to the Administrator, AI suggestion.
