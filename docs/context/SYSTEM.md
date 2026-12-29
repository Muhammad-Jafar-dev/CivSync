# CivSync system reference

How the code is built and where things are. Last updated on 29 Dec 2026 for develop 8512c0f (T-00, T-01, T-02 and T-08 part 1 merged). Where the code and this file disagree, the code wins: fix this file.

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
| `backend/<module>/services.py` | Business logic. Built: `accounts/services.py` (`register_citizen()`, `email_is_taken()`, `password_problems()`) and `configuration/services.py` (`get_active_categories()`, `validate_boundary()`, `find_overlapping_area()`). The others are empty shells | Module owner |
| `backend/<module>/views.py`, `serializers.py`, `urls.py` | API layer. Built in accounts (T-01) and configuration (T-02). Empty in the other modules (`urlpatterns = []`) | Module owner |
| `backend/accounts/throttles.py` | `LoginRateThrottle`: 10 login attempts per minute for each IP address and email | Ziafat |
| `backend/accounts/permissions.py` | `HasRole`, `IsCitizen`, `IsDepartmentOfficer`, `IsSystemAdministrator` | Ziafat |
| `backend/*/admin.py` | Django admin pages. The service area form checks GeoJSON and overlaps. The user form requires a department for officers | Module owner |
| `backend/configuration/management/commands/seed_demo.py` | Loads `fixtures/demo_data.json`. Safe to re-run. Resets demo passwords to `DEMO_PASSWORD` | Ziafat |
| `backend/*/tests.py` | 63 tests (configuration, accounts, reports) | Module owner |
| `backend/ai/` | Empty module shell, plus an offline experiment (`train.py`, `data/`, `EXPERIMENT.md`) that is not connected to the app | Hamza (DEC-020) |
| `frontend/src/api/client.ts` | axios instance with base URL `VITE_API_URL` (default `http://localhost:8000/api`). Keeps tokens in sessionStorage and refreshes them automatically | Hamza |
| `frontend/src/api/categories.ts`, `frontend/src/validation/report.ts` | Loads and checks the category list. Checks the category, description and pin of a report | Hamza |
| `frontend/src/App.tsx` | Routes (section 7) | Hamza |
| `frontend/src/auth/`, `components/ProtectedRoute.tsx` | Session, role checks, role home pages | Hamza |
| `frontend/src/pages/citizen`, `officer`, `admin` | Portal pages | Hamza |
| `frontend/src/preview/` | Simulated workflow for the development preview only | Hamza |
| `frontend/tests/*.test.mjs` | 21 frontend checks, run with `node --test` | Hamza |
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
| backend (venv active) | `python manage.py test` | 63 tests OK on develop 8512c0f, 29 Dec [RUN] |
| backend | `python manage.py makemigrations --check --dry-run` | No changes on develop 8512c0f, 29 Dec [RUN] |
| frontend | `node --test tests/*.test.mjs` | 21 pass on develop 8512c0f, 29 Dec [RUN] |
| frontend | `npm run build` | Passes on develop 8512c0f with a bundle size warning, 29 Dec [RUN] |
| frontend | `npm run lint` | 3 warnings, 0 errors on develop 8512c0f, 29 Dec [RUN] |
| browser | http://localhost:8000/api/health/ | `{"status":"ok"}` on Jafar's laptop, 25 Dec [TEAM] |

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

### 6.3 Reports, incidents and tasks: PROPOSAL for T-03 (not agreed, not built)

This matches the operations in Hamza's `WorkflowGateway` (`src/types/workflow.ts`): categories, submit, myReports, report, respond, departmentTasks, task, act.

| Method | URL | Who | Sends | Returns |
|---|---|---|---|---|
| POST | `/api/reports/` | Citizen | `category` (id), `description`, `latitude`, `longitude` | 201: `id`, `reference_number`, `status`, `incident {id, status, category}`, `departments` (names, empty if pending review) |
| GET | `/api/reports/` | Citizen | `?page=` | Own reports, paginated: `id`, `reference_number`, `category`, `status`, `incident_status`, `submitted_at` |
| GET | `/api/reports/{id}/` | Owner only | none | Report fields, `incident {id, status, category}`, `tasks [{department, status}]`, `history [{from_status, to_status, note, changed_at}]`, `can_respond` (true when the incident is Resolved) |
| POST | `/api/incidents/{id}/respond/` | Citizen with a report on it | `resolved` (true or false) | 200: `incident_status`, `report_status`. 400 if the incident is not Resolved |
| GET | `/api/tasks/` | Officer | `?page=` | Own department's tasks: `id`, `status`, `category`, `latitude`, `longitude`, `report_count`, `created_at` |
| GET | `/api/tasks/{id}/` | Officer of that department | none | Task fields, `incident {id, status, category, latitude, longitude}`, `reports [{reference_number, description, submitted_at}]` (no citizen names), `history` |
| POST | `/api/tasks/{id}/accept/`, `/start/`, `/resolve/` | Officer of that department | optional `note`, `field_staff_name` | 200: the updated task. 400 if the move isn't allowed from the current status. 403 or 404 for another department |

Errors follow `docs/CONVENTIONS.md` section 5. Once agreed, copy the final version into `docs/api.md` and remove "PROPOSAL" here.

## 7. Frontend routes

| Route | Who | Page | Data source today |
|---|---|---|---|
| `/` | anyone | HomePage: health badge and links | `/api/health/` |
| `/login`, `/register` | anyone | LoginPage, RegisterPage | Accounts API (T-01, tested together with these pages) |
| `/citizen`, `/citizen/report`, `/citizen/reports`, `/citizen/reports/:id` | Citizen | Home, report form with map, my reports, report detail with timeline | The report form loads real categories (PR #6). The rest needs T-04, T-05 (T-08) |
| `/officer`, `/officer/tasks`, `/officer/tasks/:id` | Officer | Home, task list, task detail | Needs T-06 (T-08) |
| `/admin` | Administrator | Shortcut page. Configuration is Django admin | n/a |
| `/preview/...` | development only | The same screens with simulated data. Left out of production builds | Local memory, nothing saved |

**Look and feel:** Tailwind utility classes, shared layouts `AuthLayout`, `PortalLayout` and `WorkflowLayout`, and the shared `StatusTimeline`. The preview shows an amber banner. A new page should copy the structure of an existing page in the same folder, use these layouts, and call the API through a module file in `src/api/`.
