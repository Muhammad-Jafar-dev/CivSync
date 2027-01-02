# CivSync system reference

How the code is built and where things are. Last updated on 2 Jan 2027 with T-00 to T-08 done, including live submission, tracking, officer pages and citizen answer buttons. All core APIs are connected. Where the code and this file disagree, the code wins: fix this file.

## 1. Architecture (report Figure 4.1, DEC-005)

```mermaid
flowchart TB
  B[Browser: React SPA<br/>citizen, officer, admin pages + Leaflet map] <-->|HTTPS, REST, JSON, JWT| API
  subgraph Django backend
    API[API layer: views.py, serializers.py,<br/>permissions.py, urls.py]
    BL[Business logic: services.py<br/>accounts, configuration, reports,<br/>incidents, tasks, ai]
    DA[Data access: models.py, Django ORM,<br/>atomic transactions]
    API <--> BL <--> DA
  end
  DA <--> DB[(PostgreSQL)]
  DA <--> FS[(Media files: photos)]
  B -.->|map tiles| OSM[OpenStreetMap]
```

**A request's path:** the React page calls `src/api/client.ts`, which adds the JWT `Authorization: Bearer` header. Django's URL routing sends it to the module's view. DRF checks the JWT and the permission classes. The view validates input with a serializer and calls **one** service function. The service applies the rules, using `transaction.atomic()` where needed, through the models. The view returns JSON.

**Rules:**
- Views stay thin.
- Business rules live only in `services.py`.
- Modules call each other through `services.py`, never through views.
- Role checks come from `accounts/permissions.py`.

## 2. Technology (versions from the lock files and `requirements.txt`)

| Part | Technology | Version |
|---|---|---|
| Backend language | Python | 3.14 on laptops (DEC-023). The tests also pass on 3.13 |
| Web framework | Django, Django REST Framework | 5.2.20, 3.18.3 |
| Login tokens | djangorestframework-simplejwt | 5.5.1 (access 30 min, refresh 1 day) |
| Cross-origin | django-cors-headers | 4.9.0 (allows `localhost:5173`) |
| Database driver | psycopg[binary] | 3.3.11 |
| Settings from `.env` | python-dotenv | 1.2.4 |
| Geometry | shapely | 2.2.0 |
| Database | PostgreSQL | 17 recommended (16 to 18 work) |
| Frontend | React, React Router, TypeScript | 19.3, 7.18, 7.1 |
| Build tool | Vite with @vitejs/plugin-react | 8.4 |
| Styling | Tailwind CSS (@tailwindcss/vite) | 4.3 |
| Map | Leaflet, react-leaflet, OpenStreetMap tiles | 1.9, 5.0 |
| HTTP client | axios | 1.23 |
| Lint | oxlint | 1.98 |
| Node.js | | 24 LTS (Hamza tested 24.24.0) |
| AI experiment | scikit-learn (separate `backend/ai/requirements-experiment.txt`, not in the app yet) | see that file |

Don't upgrade anything before the demo.

**Setup:** `README.md` sections 3 to 5 for Windows. The environment variable **names** are in `backend/.env.example`: DJANGO_SECRET_KEY, DJANGO_DEBUG, DB_NAME, DB_USER, DB_PASSWORD, DB_HOST, DB_PORT, DEMO_PASSWORD, EMAIL_BACKEND, EMAIL_USER, EMAIL_APP_PASSWORD and FRONTEND_URL. `frontend/.env.example` has VITE_API_URL. Never commit a `.env` file.

## 3. Where things are

| Path | What it holds | Owner |
|---|---|---|
| `backend/civsync/settings.py` | Settings read from `.env`, DRF, JWT, CORS, time zone Asia/Karachi, 20 items per page | Jafar |
| `backend/civsync/urls.py` | Module prefixes: `api/` for accounts, `api/configuration/`, `api/reports/`, `api/incidents/`, `api/tasks/`, `api/ai/`, and `api/health/` | Jafar |
| `backend/<module>/models.py` | The tables (section 4) | Module owner |
| `backend/<module>/services.py` | Business logic. Built: `reports/services.py` (`submit_report()`, `round_coordinate()`, `get_my_reports()`, `get_report()`), `incidents/services.py` (`get_incident()`, `record_status_change()`, `get_citizen_history()`, `can_respond()`, `respond_to_resolution()`), `tasks/services.py` (`create_task()`, `get_department_tasks()`, `get_task()`, `get_officer_history()`, `get_other_departments()`, `accept_task()`, `start_task()`, `resolve_task()`), `accounts/services.py` (`register_citizen()`, `email_is_taken()`, `password_problems()`) and `configuration/services.py` (`get_active_categories()`, `validate_boundary()`, `find_overlapping_area()`, `find_department()`). `ai/services.py` is an empty shell | Module owner |
| `backend/<module>/views.py`, `serializers.py`, `urls.py` | API layer. Built in accounts (T-01), configuration (T-02), reports (T-04 submit, T-05 list and detail), tasks (T-06 list, detail and actions) and incidents (T-07 answer). `incidents/serializers.py` also has the shared `HistoryEntrySerializer`. The ai module has no routes yet (`urlpatterns = []`) | Module owner |
| `backend/accounts/throttles.py` | `LoginRateThrottle`: 10 login attempts per minute for each IP address and email | Ziafat |
| `backend/accounts/permissions.py` | `HasRole`, `IsCitizen`, `IsDepartmentOfficer`, `IsSystemAdministrator` | Ziafat |
| `backend/reports/permissions.py` | `IsReportOwner`: a citizen opens only their own report (T-05) | Jafar |
| `backend/incidents/permissions.py` | `IsLinkedCitizen`: only a citizen with a report on the incident may answer (T-07) | Jafar |
| `backend/*/admin.py` | Django admin pages. The service area form checks GeoJSON and overlaps. The user form requires a department for officers | Module owner |
| `backend/configuration/management/commands/seed_demo.py` | Loads `fixtures/demo_data.json`. Safe to re-run. Resets demo passwords to `DEMO_PASSWORD` | Ziafat |
| `backend/*/tests.py` and `backend/accounts/test_permissions.py` | 201 tests (configuration, accounts, reports, tasks, incidents) | Module owner |
| `backend/ai/` | Empty module shell, plus an offline experiment (`train.py`, `data/`, `EXPERIMENT.md`) that is not connected to the app | Hamza (DEC-020) |
| `frontend/src/api/client.ts` | axios instance with base URL `VITE_API_URL` (default `http://localhost:8000/api`). Keeps tokens in sessionStorage and refreshes them automatically | Hamza |
| `frontend/src/api/categories.ts`, `frontend/src/validation/report.ts` | Loads and checks the category list. Checks the category, description and pin of a report | Hamza |
| `frontend/src/App.tsx` | Routes (section 7) | Hamza |
| `frontend/src/auth/`, `components/ProtectedRoute.tsx` | Session, role checks, role home pages | Hamza |
| `frontend/src/pages/citizen`, `officer`, `admin` | Portal pages | Hamza |
| `frontend/src/preview/` | Simulated workflow for the development preview only | Hamza |
| `frontend/tests/*.test.mjs` | 49 frontend checks on the integration branch, run with `node --test` | Hamza |
| `docs/` | Conventions, API contract, progress, traceability, and these working docs | See `docs/TEAM.md` |

**Where to start reading for a task:**

| Task | Read first |
|---|---|
| A backend feature | `docs/CONVENTIONS.md`, the module's `models.py`, `docs/api.md` |
| A frontend page | `src/App.tsx`, `src/api/client.ts`, an existing page in the same folder |
| Routing logic | `configuration/models.py`, `configuration/services.py`, `demo_data.json` sample reports |

## 4. Database (13 models, matching the ERD, Figure 4.18)

| Model (table) | Key fields | Notes |
|---|---|---|
| User (`users`) | name, email (login, unique), password (`password_hash` column), role, department (officers only), is_active | Custom user. Staff access only for an active SystemAdministrator |
| Notification (`notifications`) | user, message, is_read, created_at | In-app only |
| Department (`departments`) | name (unique), is_active | |
| Category (`categories`) | name (unique), description, is_active | 5 plus Other |
| ServiceArea (`service_areas`) | name, boundary (GeoJSON JSON), is_active | No overlaps, checked in admin and seed |
| ResponsibilityRule (`responsibility_rules`) | category, service_area, department | Unique per (category, service_area) |
| Incident (`incidents`) | category, latitude, longitude, status, merged_into, created_at, resolved_at | Indexes on (category, status) and (lat, lng). `supporter_count` = number of reports |
| StatusHistory (`status_history`) | incident, report, task, changed_by, from_status, to_status, note, changed_at | One row per status change |
| Report (`reports`) | reference_number (`CS-YYMMDD-XXXXXX`), citizen, **incident (required)**, description (max 1000), latitude, longitude, status, is_confirmed, submitted_at | |
| Photo (`photos`) | report **or** task (exactly one), file_path, uploaded_at | Check constraint |
| DepartmentalTask (`departmental_tasks`) | incident, department, status, field_staff_name, work_note, created_at | |
| DepartmentRequest (`department_requests`) | incident, department, requested_by, reason, status | Next semester |

The status values are the model `TextChoices`, the same as `docs/CONVENTIONS.md` section 3. The migrations are `0001` in each app, plus `incidents/0002` and `accounts/0002` (cleans old emails, changes no table). **Changing a model is a design change** (see `docs/TEAM.md`).

## 5. Verification commands

| Where | Command | Last result |
|---|---|---|
| backend (venv active) | `python manage.py test` | T-09 DONE (feature/5.3-permission-tests). 201 passed with a unique PostgreSQL test database name set in memory, 2 Jan [RUN] |
| backend | `python manage.py makemigrations --check --dry-run` | No changes detected with T-09, 2 Jan [RUN] |
| backend | `python manage.py check` | No issues with T-09, 2 Jan [RUN] |
| frontend | `node --test tests/*.test.mjs` | 49 pass on feature/4.10-officer-integration, 2 Jan [RUN] |
| frontend | `npm run build` | Passes on feature/4.10-officer-integration with a bundle size warning, 2 Jan [RUN] |
| frontend | `npm run lint` | 3 existing warnings, 0 errors on feature/4.10-officer-integration, 2 Jan [RUN] |
| browser | http://localhost:8000/api/health/ | `{"status":"ok"}` on Jafar's laptop, 25 Dec [TEAM] |

T-09 also verified the exact public health response in `accounts.test_permissions.PermissionRegressionTests.test_public_health_exact_response` (DEC-032). The 25 Dec browser result above is historical.

## 6. API

### 6.1 Built and agreed

| Method | URL | Status |
|---|---|---|
| GET | `/api/health/` | Built |
| POST | `/api/auth/register/`, `/api/auth/login/`, `/api/auth/refresh/`; GET `/api/auth/me/` | T-01 merged in PR #4 (ad48394). Details in `docs/api.md` |

**What Hamza's frontend checks** (`src/api/auth.ts`, `src/auth/sessionValidation.ts`). The backend must match these exactly:
- `register` → status **201**, body has `id` (positive integer), `name`, `email` and `role` equal to `"Citizen"`. The frontend sends only `name`, `email` and `password`, with a password of at least 8 characters.
- `login` → `{access, refresh}`, both non-empty strings. Wrong credentials → 401.
- `me` → `id`, `name`, `email`, and `role` as one of `Citizen`, `DepartmentOfficer` or `SystemAdministrator`, plus `department`.
- Validation errors → 400 with field keys `name`, `email`, `password`, `non_field_errors` or `detail`.
- The frontend refreshes the access token with `POST /auth/refresh/` and accepts a rotated `refresh` if one is returned.

### 6.2 Configuration (T-02, built, PR #5)

`GET /api/configuration/categories/` (logged in) → `[{id, name, description}]`, active categories only. All three authenticated roles receive one array ordered A to Z by name, with Other last when active. Empty results return []. Global pagination stays at 20.

`CategoryListView.get()` uses `get_active_categories()` and read-only `CategorySerializer` with many=True. See docs/api.md for 401 and 405 responses. Increment 2, WBS 4.2 supports FR-06 and UC-04 action 1.1, with FR-42 and UC-16 related.

### 6.3 Reports, incidents and tasks (T-03 agreed, T-04 to T-07 built)

Fields, errors, null values and history order are in `docs/api.md`, section "Increments 3 to 5". Decisions: DEC-024 and DEC-027 to DEC-031.

| Method | URL | Who | Built in |
|---|---|---|---|
| POST | `/api/reports/` | Citizen | T-04 (built) |
| GET | `/api/reports/`, `/api/reports/{id}/` | Citizen, own reports only | T-05 (built) |
| GET | `/api/tasks/`, `/api/tasks/{id}/` | Officer, own department only | T-06 (built) |
| POST | `/api/tasks/{id}/accept/`, `/start/`, `/resolve/` | Officer, own department only | T-06 (built) |
| POST | `/api/incidents/{id}/respond/` | Citizen with a report on that incident | T-07 (built) |

**T-06 and T-07 lock order (NFR-03).** In a single PostgreSQL transaction, identify the incident, lock it with `select_for_update()`, then lock the relevant task rows. T-07 uses the same incident-first order: the incident, its reports in id order, then its Resolved tasks when it reopens. It checks the citizen's link and `can_respond()` again after locking, and its incident history comes before the report or task history. T-06 rechecks the task association, department and status after locking. In T-06 the task history precedes any incident history. Only an InProgress incident with no outstanding non-cancelled tasks becomes Resolved and receives `resolved_at`. A failure rolls back all writes.

## 7. Frontend routes

| Route | Who | Page | Data source today |
|---|---|---|---|
| `/` | anyone | Redirect to Sign in (signed-in users proceed to their role portal) | Existing Accounts API |
| `/dev/checks` | development only | Health badge, map check and preview link | `/api/health/` |
| `/login`, `/register` | anyone | LoginPage, RegisterPage | Accounts API (T-01, tested together with these pages) |
| `/citizen`, `/citizen/report`, `/citizen/reports`, `/citizen/reports/:id` | Citizen | Home, report form with map, my reports, report detail with timeline | Live categories (PR #6), real submission (T-04) and real My Reports/detail (T-05) connected and browser-verified on the feature branch. The merged T-07 answer API is connected and browser-verified (T-08) |
| `/officer`, `/officer/tasks`, `/officer/tasks/:id` | Officer | Home, task list, task detail | T-06 backend merged. T-08 live officer integration verified |
| `/admin` | Administrator | Shortcut page. Configuration is Django admin | n/a |
| `/preview/...` | development only | The same screens with simulated data. Left out of production builds | Local memory, nothing saved |

**Look and feel:** Tailwind utility classes, shared layouts `AuthLayout`, `PortalLayout` and `WorkflowLayout`, and the shared `StatusTimeline`. The preview shows an amber banner. A new page should copy the structure of an existing page in the same folder, use these layouts, and call the API through a module file in `src/api/`.
