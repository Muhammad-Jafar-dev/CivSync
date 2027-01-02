# CivSync decision register

Rules for this file:
- Never delete a decision. When one is replaced, mark it SUPERSEDED and name the decision that replaces it.
- Statuses: PROPOSED, ACCEPTED, REJECTED, SUPERSEDED, REQUIRES_REVIEW.
- Changing an ACCEPTED decision needs the team's agreement, and the supervisor's if it changes the report's scope or design.
- The short decision log in `docs/traceability.md` lists the same decisions for the report. This file holds the details.

## Product and scope

| ID | Date | Decision | Reason | Rejected alternatives | Status |
|---|---|---|---|---|---|
| DEC-001 | 28 Oct 2026 | Title: "CivSync – Smart Civic Complaint & Incident Coordination System" | CivSync coordinates civic work. It is not a dispatch service | "...& Emergency Response System" | ACCEPTED |
| DEC-002 | Oct 2026 | Four problem gaps: departmental responsibility uncertainty, fragmented reporting and tracking, separate reports about the same problem, multi-department coordination | Approved problem statement | none | ACCEPTED |
| DEC-003 | Oct 2026 | Core workflow: Citizen → Report → Incident → Departmental tasks → Officer → Resolution → Citizen confirmation. Report, incident and task are three separate entities | Report chapters 3 and 4 | Treating a report as the task | ACCEPTED |
| DEC-004 | Oct 2026 | CivSync does not replace emergency calls or live dispatch. AI may suggest a category and rank related reports. It never decides the department and never certifies that a report is true | Scope and safety | AI routing | ACCEPTED |
| DEC-013 | 24 Dec 2026 | 7th semester MVP: UC-01, 02, 04, 06, 07, 08, 09 and configuration through Django admin. Stretch: UC-05, photos, UC-03, notifications, daily closing. Next semester: UC-10 to 13, UC-19 to 21, React admin portal, AI, Gmail reset, load test | About 3 days of build time | Building everything now | ACCEPTED |
| DEC-014 | 25 Dec 2026 | Django admin is the configuration interface in the MVP (UC-14 to 18). Priority is working core logic, not polished screens | Time | React admin portal now | ACCEPTED |
| DEC-015 | 25 Dec 2026 | Demo data version 6: three Rawalpindi Cantonment areas (Chishtiabad, Naseerabad, Dhoke Gujran) and I-14 (CDA), G-13 (FGEHA), 6 departments, 5 categories plus Other, 22 rules, 10 accounts, 16 sample reports. RCB drainage has no rule on purpose | Shows routing across authorities at a real boundary near Golra Mor | Rawalpindi-only plan (28 Oct, SUPERSEDED) | ACCEPTED |

## Architecture and data

| ID | Date | Decision | Reason | Rejected alternatives | Status |
|---|---|---|---|---|---|
| DEC-005 | 14 Dec 2026 | Layered modular monolith with a stateless REST API (report Figure 4.1). Modules: accounts, configuration, reports, incidents, tasks, ai. One Django app per module | One transaction across modules (NFR-03), team size | Microservices | ACCEPTED |
| DEC-006 | Dec 2026 | Stack: React + TypeScript + Vite + Tailwind + Leaflet/OpenStreetMap; Django + DRF + simplejwt; PostgreSQL; scikit-learn later | Approved in report chapter 4 | PostGIS, Sentence Transformers | ACCEPTED |
| DEC-007 | Dec 2026 | Flat RBAC: one `users` table with a `role` field (Citizen, DepartmentOfficer, SystemAdministrator). `department` is set only for officers | Simple and matches the class diagram | A separate table per role | ACCEPTED |
| DEC-008 | Dec 2026 | JWT login: access token 30 minutes, refresh token 1 day. No logout endpoint, because the frontend deletes the tokens | Stateless API for spike handling | Session login (the early prototype) | ACCEPTED |
| DEC-009 | 15 Dec 2026 | The category is stored on the Incident, not on each Report | All reports of one incident share it | Category per report | ACCEPTED |
| DEC-010 | 16 Dec 2026 | Email is used only for password reset links (project Gmail, app password in environment variables). All other notifications are in-app | Simplicity | Email for every notification, password recovery by mobile number | ACCEPTED |
| DEC-011 | Dec 2026 | Routing uses only rules: the category plus the service area that contains the pin. Other, outside every area, or no rule gives PendingAdminReview with no task | Problem gap 1, predictable behaviour | AI or free-text routing | ACCEPTED |
| DEC-012 | Dec 2026 | A new report saves the incident, report, task, status history and notifications in one database transaction (NFR-03). Photos are stored before it and deleted if it fails | Reliability NFR | Saving in steps | ACCEPTED (notifications join with T-23, see DEC-031) |
| DEC-016 | 25 Dec 2026 | Class diagram operations are functions in each module's `services.py`, for example `Report.submit()` becomes `submit_report()`. The class diagram stays unchanged | Keeps the data access and business logic layers separate (Figure 4.1) | Methods inside the model classes | ACCEPTED |
| DEC-017 | Dec 2026 | Service area boundaries are GeoJSON in a JSON field, checked with shapely. Areas must not overlap | No PostGIS needed | PostGIS | ACCEPTED |
| DEC-018 | Dec 2026 | Nearby search: same category, incident status Open, InProgress or Reopened, within 300 m | Report chapter 4 | Text similarity alone | ACCEPTED (stretch T-20) |
| DEC-024 | 26 Dec 2026 | Every report gets an incident, even when it goes to PendingAdminReview with no task, because `Report.incident` is required in the model | The report says so in UC-04, step 6B, and `reports/models.py` requires it | A report without an incident | ACCEPTED (T-03, 1 Jan 2027) |
| DEC-026 | 27 Dec 2026 | Accounts API rules. (1) Emails are trimmed and lowercased everywhere by one rule, `UserManager.normalize_email()`, which registration, login, the login limit, the Django admin user form and `create_user()` (so also `createsuperuser`) all use. (2) `/api/auth/me/` returns `department` as `{id, name}` for officers and null for others. (3) Django's password validators are kept, and the password is also compared with the user's name and email. (4) At most 10 login attempts per minute for the same IP address and email, then 429. The counter is kept per server process, so a shared cache is needed when several server workers run. (5) A password of only spaces is rejected. (6) Migration `accounts/0002` cleans emails saved before this rule and stops if two accounts would get the same email | One account per email, clear errors, protection against password guessing | Emails that differ only by capitals, a department id alone, a limit in `settings.py` | ACCEPTED |
| DEC-027 | 27 Dec 2026 | Work note rule. An officer must write a work note to resolve a task. The progress note at start is optional. Both are in the history and the citizen sees them. After a reopen, the last work note and the field staff name stay until they are replaced. Next semester, a second "still unresolved" goes to the Administrator | The citizen must know what was done before confirming. FR-31, FR-32, UC-09 | An optional work note | ACCEPTED |
| DEC-028 | 1 Jan 2027 | API data rules. The server rounds the pin to 6 decimals and returns locations as numbers. Each history entry has `entity` and `department`, and every action saves its entries in a fixed order. The person who made a change is recorded but never returned | The database keeps 6 decimals and the pages calculate with numbers. "Resolved" alone does not say if it is the task or the incident | Locations as text, history without the entity | ACCEPTED |
| DEC-029 | 1 Jan 2027 | A citizen's answer closes the incident only when all linked citizens have confirmed. The 7-day closing in the report stays and comes with T-24. "Still unresolved" reopens the incident and its Resolved tasks, never Cancelled ones, creates no new task and clears earlier confirmations | UC-07. A cancelled task was not that department's work. After new work, every citizen must be able to answer again | Reopening all tasks, closing after the first confirmation | ACCEPTED |
| DEC-030 | 1 Jan 2027 | A rule whose department is inactive counts as no rule, so the report goes to PendingAdminReview. Assigning a department to such a report is next semester (UC-19, DEC-013) | Otherwise the report goes to a department that is switched off | Creating a task for an inactive department | ACCEPTED |
| DEC-031 | 1 Jan 2027 | T-04 to T-07 do not create notification records. They are added with T-23, inside the same transaction (changes DEC-012) | Notifications are a stretch feature (DEC-013) | Saving records that no page can show | ACCEPTED |
| DEC-032 | 2 Jan 2027 | GET `/api/health/` returns exactly `{"status": "ok", "service": "CivSync API"}` | T-09 exposed a missing field in the documented contract. Keep the existing response and check both fields exactly | Remove the service field from the view | ACCEPTED (Jafar) |

## Process and team

| ID | Date | Decision | Reason | Rejected alternatives | Status |
|---|---|---|---|---|---|
| DEC-019 | 24 Dec 2026 | Incremental model with 6 increments: 1 setup, auth and roles, 2 configuration, 3 reports, 4 tasks, 5 confirmation, linking, review and closing, 6 AI | Report Table 5.3 | 4 increments (SUPERSEDED) | ACCEPTED |
| DEC-020 | 25 Dec 2026 | New responsibility split (RAM v2): Tasks moves from Jafar to Ziafat, AI moves from Jafar to Hamza | Balanced workload | Tasks and AI stay with Jafar | ACCEPTED (approved by Jafar, 1 Jan 2027) |
| DEC-021 | 25 Dec 2026 | Git: `main` is stable, `develop` is joined work, branches named `feature/<WBS>-<name>`. Every change goes through a PR. Reviews: Jafar reviews Hamza, Hamza reviews Ziafat, Ziafat reviews Jafar. Commit message: `<WBS> <verb> <what>`. Merge with a merge commit, never squash | No conflicts, traceable history | Pushing to develop directly | ACCEPTED |
| DEC-022 | 25 Dec 2026 | Commits and tracked repository files never name an AI tool or carry an AI co-author line. AI instruction files stay local on each laptop | Team preference | Committing AI instruction files | ACCEPTED |
| DEC-023 | 25 Dec 2026 | Laptop versions: Python 3.14, Node.js 24 LTS, PostgreSQL 17 (16 to 18 work). Each person's `.env` holds their own DB password and port. All use the same `DEMO_PASSWORD`, shared privately | Same behaviour on every laptop | Python 3.13 (no new Windows installers), 3.15 (not supported by Django 5.2), Node 26 (too new) | ACCEPTED |
| DEC-025 | 25 Dec 2026 | Frontend development preview with simulated data under `/preview`, left out of production builds. Tokens are kept per browser tab (sessionStorage) | Lets the screens be shown before the APIs exist | none recorded | ACCEPTED (T-00 merged, PR #3) |

## Lessons learned (do not repeat these)

| Problem | What happened | Rule |
|---|---|---|
| "Unverified" commits on GitHub | A tool's own signing key signed the commits | Commit with the member's own identity. Check the commit page after pushing |
| AI shown as a contributor | Some AI tools add a "Co-Authored-By" line to commits | Check every commit message. Turn off commit attribution in the tool's own user settings (kept on the laptop, never in the repository) |
| Squash merge | Squashing develop into main would put everyone's commits under one name | Always "Create a merge commit" |
| A branch made without asking | Members were surprised by branches they didn't create | Nobody, person or assistant, creates branches or pushes without the owner's OK |
| `database "civsync" does not exist` | The database was not created, or was created with capital letters | Create `civsync` in pgAdmin, all lowercase |
| PostgreSQL on port 5433 | The laptop already had an older PostgreSQL on 5432 | Fine. Set `DB_PORT=5433` in that laptop's `.env` |
| `venv\Scripts\activate` refused | PowerShell blocks scripts by default | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once |
| Admin login fails | Demo accounts missing, or `DEMO_PASSWORD` changed after seeding | Run `python manage.py seed_demo` again, which resets all demo passwords |
| `cd %USERPROFILE%` fails | That is Command Prompt syntax, not PowerShell | In PowerShell use `cd ~` |
| Installing Node through fnm | The PATH breaks in new terminals unless the profile is set up | Use the `.msi` installer |
