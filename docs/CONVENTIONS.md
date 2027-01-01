# CivSync team conventions

Every member follows these rules. They keep the code consistent with the project report (Chapters 3 and 4) and prevent Git conflicts. If a rule seems wrong, discuss it with the team first. Do not work around it.

## 1. Architecture: where code goes

The system is a layered modular monolith (report Figure 4.1). Each Django app is one module and keeps its layers in separate files:

| File | Layer | What goes in it |
|---|---|---|
| `views.py`, `serializers.py`, `permissions.py`, `urls.py` | API layer | Receive the request, check permissions, validate input, call a service, return JSON |
| `services.py` | Business logic layer | All workflow rules: routing, status changes, nearby search, transactions |
| `models.py` | Data access layer | Tables through the Django ORM |
| `admin.py` | Admin pages | Configuration screens for the System Administrator (MVP) |
| `tests.py` | Tests | Tests for this module |

Rules:
- **Views stay thin.** A view validates input, calls one service function and returns the result. No business rules in views or serializers.
- **Services never import views.** Other modules call a module through its `services.py`.
- **Role checks** come from `accounts/permissions.py` (`IsCitizen`, `IsDepartmentOfficer`, `IsSystemAdministrator`). Object-level checks go in each module's `permissions.py`.
- **The frontend never talks to the database.** Every request goes through `frontend/src/api/client.ts`.

## 2. Ownership (to avoid conflicts)

| Area | Owner | Other members |
|---|---|---|
| `backend/reports`, `backend/incidents` | Jafar | Change only through a pull request reviewed by Jafar |
| `backend/accounts`, `backend/configuration`, `backend/tasks` | Ziafat | Change only through a pull request reviewed by Ziafat |
| `backend/ai` | Hamza | Change only through a pull request reviewed by Hamza |
| `frontend/` | Hamza | Change only through a pull request reviewed by Hamza |
| `backend/civsync/settings.py`, `backend/civsync/urls.py`, `backend/requirements.txt` | Jafar | Ask before changing |
| `frontend/package.json` | Hamza | Ask before adding a package |

**Models and migrations:** the models already match the class diagram (Figure 4.17) and the ERD (Figure 4.18). Changing a model is a design change. Announce it to the team first, make it in its own small pull request, and only the owner of that app creates the migration. Never edit a migration that is already merged.

## 3. Statuses (from the state diagrams, Figures 4.14 to 4.16)

Use only these values, through the model classes (for example `Report.Status.PENDING_ADMIN_REVIEW`), never as typed strings.

**Report:** Submitted, PendingAdminReview, LinkedToIncident, Closed
- Submitted to LinkedToIncident: a rule matches, or the citizen joins an existing incident
- Submitted to PendingAdminReview: no rule matches, or the category is Other
- PendingAdminReview to LinkedToIncident: the Administrator assigns a department, the corrected category is routed, or the report is moved by a merge
- LinkedToIncident to PendingAdminReview: task returned, or the corrected or unlinked report matches no rule
- LinkedToIncident to Closed: its incident is Closed

**Incident:** Open, InProgress, Resolved, Reopened, Closed, Merged
- Open to InProgress: a task is accepted
- InProgress to Open: no task remains accepted or in progress after a task is returned or cancelled. Resolving one task never does this: the incident stays InProgress while other tasks are active (UC-09, 6B)
- InProgress to Resolved: all tasks that are not cancelled are resolved
- Resolved to Closed: all linked citizens confirm, or 7 days pass without an unresolved response
- Resolved to Reopened: a linked citizen reports it unresolved
- Reopened to InProgress: a department sets its task to In Progress
- Reopened to Open: all its tasks are cancelled
- Open, InProgress or Reopened to Merged: its reports are moved to another incident

**Departmental task:** Assigned, Accepted, InProgress, Resolved, Reopened, Cancelled
- Assigned to Accepted: the officer accepts the task
- Accepted to InProgress: the officer starts the work
- InProgress to Resolved: the officer marks the task as resolved
- Resolved to Reopened: the citizen reports the incident unresolved. Cancelled tasks do not change (DEC-029)
- Reopened to InProgress: the officer resumes the work
- Assigned, Accepted, InProgress or Reopened to Cancelled: returned, merged or category corrected

Every status change creates a `StatusHistory` row with the user, the time and an optional note.

## 4. Business rules that must not change

1. Routing uses only responsibility rules (category plus the service area that contains the pin). The AI never decides the department.
2. The category Other, a pin outside every area, a missing rule, or a rule whose department is inactive (DEC-030) sends the report to PendingAdminReview with no task.
3. A new report saves the incident, report, task and status history in **one database transaction** (NFR-03). Notifications join this transaction with T-23 (DEC-031). Photographs are stored before the transaction and deleted if it fails.
4. Nearby search: incidents of the same category, with status Open, InProgress or Reopened, within 300 metres of the pin.
5. Description: 10 to 1000 characters. Photographs: up to 3, JPG or PNG, up to 5 MB each.
6. A Department Officer sees and changes only tasks of their own department. A Citizen sees only their own reports. Other citizens' names and photographs are never shown (NFR-02).
7. The category is stored on the incident. All reports of one incident share it.
8. Email is used only for password reset links. All other notifications are in-app.
9. An officer must write a work note to resolve a task. The citizen sees it before answering (DEC-027).
10. A citizen's answer closes the incident only when all linked citizens have confirmed. The daily command also closes it after 7 days without an unresolved response (T-24). "Still unresolved" reopens the incident and its Resolved tasks (DEC-029).

## 5. API conventions

- Every endpoint starts with `/api/`. Module prefixes are set in `backend/civsync/urls.py`: accounts uses `/api/auth/` and `/api/notifications/`, the others use `/api/configuration/`, `/api/reports/`, `/api/incidents/`, `/api/tasks/` and `/api/ai/`.
- Requests and responses are JSON. Lists are paginated (20 per page).
- Every endpoint needs a logged-in user unless it is marked `AllowAny` on purpose.
- Errors: 400 invalid input (with field errors) or a status move that is not allowed (with `detail`), 401 not logged in, 403 wrong role or not your record, 404 not found.
- Endpoints are designed in `docs/api.md` before they are built. Update that file if an endpoint changes.

## 6. Frontend conventions

- Pages go in `src/pages/citizen`, `src/pages/officer` or `src/pages/admin`. Shared parts go in `src/components`.
- One page per file, named like `ReportFormPage.tsx`.
- All API calls go through `src/api/client.ts`. Keep the calls of one module together, for example `src/api/reports.ts`.
- Use TypeScript types for API data. Use Tailwind classes for styling.

## 7. Git workflow

- `main` holds stable, tested code only. `develop` holds the joined work of the team.
- Never push directly to `main` or `develop`.
- One branch per task, named with the WBS number: `feature/4.3-submit-report`.
- Before starting: `git checkout develop`, `git pull`, `git checkout -b feature/...`.
- One feature branch has several commits, never one large commit. Commit each changed code file, or a small group of files that belong together, in an order that keeps the project working after every commit. Each message starts with the WBS number: `4.3 add submit report service`.
- Before pushing: `git pull origin develop`, fix any conflicts, run the tests.
- Open a pull request into `develop`. Reviews: Jafar reviews Hamza, Hamza reviews Ziafat, Ziafat reviews Jafar.
- Keep pull requests small (half a day of work at most). Merge two to three times a day.
- Never commit `.env`, passwords or keys.

## 8. Before opening a pull request

- Backend: `python manage.py test` passes.
- Frontend: `npm run build` passes.
- New business logic has tests.
- `docs/progress.md` and `docs/traceability.md` are updated for the task, including any new file.
- You can explain every line you changed.
