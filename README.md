# CivSync

**Smart Civic Complaint and Incident Coordination System**

CivSync lets citizens report civic problems (garbage, drainage, water supply, road damage, streetlights) with a map pin. The system routes each report to the responsible department using configured responsibility rules, links related reports to one shared incident, and lets department officers update their departmental tasks until the citizen confirms the problem is solved.

Final Year Project, BS Software Engineering, Riphah International University.

## Structure

```
civsync/
├── backend/            Django + Django REST Framework (API, business logic, data access)
│   ├── civsync/        project settings and root URLs
│   ├── accounts/       users, roles, login, notifications
│   ├── configuration/  departments, categories, service areas, responsibility rules
│   ├── reports/        report submission, photos, tracking
│   ├── incidents/      shared incidents, linking, status history
│   ├── tasks/          departmental tasks and department requests
│   └── ai/             category suggestion (Increment 6)
├── frontend/           React + TypeScript + Vite + Tailwind CSS + Leaflet
└── docs/               team conventions, API design and progress
```

## Architecture

CivSync is a layered modular monolith with a stateless REST API (project report, Figure 4.1). The backend is split into six modules, and every module keeps each layer in its own file:

| Layer (Figure 4.1) | Where it is in the code |
|---|---|
| 1. Presentation | `frontend/src/pages` (Citizen, Officer and Admin portals), `frontend/src/components` (map) |
| 2. API | `views.py`, `serializers.py`, `permissions.py`, `urls.py` in each module, JWT and permission settings in `backend/civsync/settings.py`, root routes in `backend/civsync/urls.py` |
| 3. Business logic | `services.py` in each module |
| 4. Data access | `models.py` and `migrations/` in each module (Django ORM) |
| 5. Data | PostgreSQL, and `backend/media/` for photographs |

A request always moves through the layers in order: the React app calls the API through `frontend/src/api/client.ts`, a view checks the token, role and input, a service applies the business rules, and the models read and write PostgreSQL. The response returns the same way.

| Module | Responsibility | Use cases |
|---|---|---|
| `accounts` | Users, roles, login, password reset, notifications | UC-01 to UC-03 |
| `configuration` | Departments, officer accounts, categories, service areas, responsibility rules | UC-14 to UC-18 |
| `reports` | Report submission, nearby search, joining, routing, tracking | UC-04 to UC-06 |
| `incidents` | Shared incidents, linking, unlinking, review, confirmation, closing, status history | UC-07, UC-10, UC-11, UC-19, UC-21 |
| `tasks` | Departmental tasks, task return, department requests | UC-08, UC-09, UC-12, UC-13, UC-20 |
| `ai` | Category suggestion | AI part of UC-04 |

See [docs/CONVENTIONS.md](docs/CONVENTIONS.md) before writing code.

## Setup on your laptop (Windows)

You need Git, Python 3.12 or newer, Node.js (LTS) and PostgreSQL installed.

### 1. Get the code

```
git clone https://github.com/Muhammad-Jafar-dev/civsync.git
cd civsync
git checkout develop
```

### 2. Create the database

Open **pgAdmin**, connect with your `postgres` password, right-click **Databases**, choose **Create > Database**, name it `civsync` and save.

### 3. Run the backend

Open a terminal (Command Prompt) in the `civsync` folder:

```
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Open `backend\.env` in VS Code and set `DB_PASSWORD` (your PostgreSQL password), `DEMO_PASSWORD` (any password for the demo accounts) and `DJANGO_SECRET_KEY` (any long random text). Then:

```
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Check: open http://localhost:8000/api/health/ and you should see `"status": "ok"`.

The admin site is at http://localhost:8000/admin/. Log in with `admin@example.com` and your `DEMO_PASSWORD`.

If PowerShell refuses to run `venv\Scripts\activate`, use Command Prompt instead, or run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once in PowerShell.

### 4. Run the frontend

Open a **second** terminal in the `civsync` folder:

```
cd frontend
npm install
copy .env.example .env
npm run dev
```

Open http://localhost:5173 to sign in or create an account. For development diagnostics, open http://localhost:5173/dev/checks to see the API connection status and map.

### 5. Run the tests

```
cd backend
venv\Scripts\activate
python manage.py test
```

## Demo accounts

Created by `python manage.py seed_demo`, all with the password in `DEMO_PASSWORD`:

| Role | Email |
|---|---|
| System Administrator | admin@example.com |
| Department Officers | officer.sanitation@example.com, officer.water@example.com, officer.engineering@example.com, officer.electrical@example.com (RCB), officer.cda@example.com (CDA), officer.fgeha@example.com (FGEHA) |
| Citizens | citizen1@example.com, citizen2@example.com, citizen3@example.com |

The demo service areas, departments and rules are in `backend/configuration/fixtures/demo_data.json`: five areas near Golra Mor (Chishtiabad, Naseerabad and Dhoke Gujran in Rawalpindi Cantonment, Sectors I-14 and G-13 in Islamabad), six departments and 22 responsibility rules. The file also lists 16 sample reports with the department each one should reach, for testing routing. Boundaries are approximate and for demonstration only.

## Team workflow

Read [docs/CONVENTIONS.md](docs/CONVENTIONS.md). In short: one branch per task, every change through a pull request into `develop`, reviewed by another member. Progress is tracked in [docs/progress.md](docs/progress.md), and [docs/traceability.md](docs/traceability.md) shows how the code follows the report's design.
