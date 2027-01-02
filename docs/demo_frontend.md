# CivSync MVP frontend demo guide

Demo is after exams end on 2 January 2027; exact date is not yet confirmed.

## Scope and dependencies
- Login, registration, token/session management and role-based landing pages use the real Accounts API merged in PR #4.
- Citizen report submission and tracking are live and browser-verified on the integration branch. Officer tasks are live and browser-verified. Citizen confirmation and reopening are live and browser-verified. The preview remains a separate simulation.
- The protected citizen report form uses the real active category list from PR #5. T-04 submission is merged (PR #9, 49058cf) and its protected form is connected and browser-verified on feature/4.9-report-integration. T-05 my reports and report detail APIs are merged (PR #11, ffbb2f5), and the protected list and detail pages are connected and browser-verified on feature/4.9-report-integration. The officer task APIs are merged (T-06, PR #12, ce92a91) and the protected officer pages are connected and browser-verified on feature/4.10-officer-integration (T-08). The T-07 answer API is merged (PR #13, 9a6749f). Its live Solved and Still unresolved buttons are connected and verified on feature/4.10-officer-integration. On a rejected or uncertain answer, the report reloads and the error remains visible. The answer is never resent automatically. Real submission, resolution, reopening, resume and closure were verified in an isolated database. Do not describe the preview as a functioning database-backed MVP.
- Django Admin is the MVP configuration interface; the admin landing page is a shortcut, not a new React administration portal.

## Run the frontend
From the repository, run "cd frontend" then "npm run dev".
Open http://localhost:5173. It redirects to /login. Development diagnostics remain at /dev/checks.

## Live demonstration of the frontend
1. Open /register. Explain the full name, email, password and confirmation fields. Submit mismatched passwords (at least eight characters) and show the error.
2. Open /login. Sign in as a seeded demo citizen, officer or administrator using the private local DEMO_PASSWORD. Django verifies the credentials and returns JWT tokens. The frontend fetches /api/auth/me/ to determine the role; sign-out clears this browser tab's session. Django Admin uses a separate login. If the backend is unavailable, show the error rather than claiming success.
3. Try /citizen or /officer without a logged-in session. The protected route redirects to login. Only the backend enforces access to real records.
4. In the logged-in citizen portal open /citizen/report. The category list is retrieved from GET /api/configuration/categories/ with numeric database IDs and Other last. Choose Streetlights, enter a description of 10 to 1000 characters and select the S13 demo coordinates (33.613900, 72.967000). Click Submit report. Show the actual reference number and CDA department, then verify one Assigned task in Django Admin if needed. Use Submit another report and choose Other at the same pin to show Pending Admin Review with no task. These are real writes to the configured database, so use a dedicated demo database. In the receipt click My reports. Open each saved reference and reload the detail page to verify the same persisted record. Streetlights shows CDA Assigned and four history entries, Other shows Pending Admin Review, no task and two report-only timeline entries. Sign in with a different seeded citizen to demonstrate an empty list and inaccessible first citizen detail. For the next live step, sign out and sign in as the CDA officer.
5. Open Assigned tasks and select the task linked to the saved Streetlights reference. Click Accept task, enter an optional staff name and progress note, and click Start work. Mark resolved stays disabled without a non-blank work note. Enter a note, resolve and reload to see the saved task, incident status and history.
6. Sign out and sign in as the original citizen. Open My reports and the same real report. Show Resolved and the saved work note. Choose Still unresolved. Verify the report shows Reopened and retains the work note.
7. Sign in again as the CDA officer, open the same task ID, click Resume work, enter a second work note and Mark resolved. Sign back in as the citizen and click Solved. Verify Closed and both work notes in the history after reload. For a second independently resolved report, Solved can close it immediately. The development preview remains available for a clearly labeled simulated backup.
8. Keep the first record and try category Other. The incident is Open internally, but the citizen sees Pending Admin Review and a received-report explanation, with Submitted then Pending Admin Review in the timeline. No task or department card is shown and officers receive nothing for it. Real routing uses the configured service areas and responsibility rules on the backend.

## Explain the implementation
"React and TypeScript build the screens. Tailwind provides styling, React Router organizes pages, Leaflet captures geographic coordinates, and Axios sends REST API requests through a shared client. The authentication response contains JWT tokens; the frontend refreshes expired access tokens and obtains the role from the current-user endpoint. Django authenticates implemented API requests and PostgreSQL stores the actual accounts, configuration, submitted reports, incidents, department tasks and history. Real submission and routing were verified in a separate demo database. T-05 list/detail and citizen ownership were independently tested at the API and browser levels. Live officer actions, department access and citizen readback were browser-verified. Citizen confirmation and reopening, same-task resume and final closing were verified in a real isolated browser and database. The preview illustrates the planned workflow, but it does not replace backend integration."

## Setup and recovery
Use Node 24 (tested with 24.24.0). In frontend, run npm.cmd ci on a fresh checkout to install locked dependencies, then npm.cmd run dev to start Vite. Open the printed URL. If Vite reports an existing server, use its URL. Production builds exclude preview routes.

- Keep one tab inside /preview while changing roles. Leaving the preview, refreshing or resetting clears its records. The reference in the URL cannot restore lost data.
- Missing map tiles? Use **Use Golra Mor demo pin** and verify 33.627000, 72.980000. This fixed example does not check a service boundary. Tab to the button and press Enter, then Shift+Tab to create.
- Check both entries under My reports. Officer preview should list only the Streetlights task. Reset preview before the next audience.
- An API connected badge only checks health. Follow the root README for PostgreSQL and Django setup on a configured machine. Check GET /api/health/ before live testing. Keep credentials private.
- Both JWTs are now tab-scoped. An old browser-wide access token is discarded on upgrade. Sign out in each active tab. Retry session verification after an outage. A rejected refresh requires signing in again.

## Repeatable checks
From frontend: "node --test tests/*.test.mjs" and "npm run build".
The tests check the frontend validation, API-response shapes, role paths and allowed simulated status transitions.
Do not claim database, security enforcement or production end-to-end tests based on these checks. Run npm.cmd run lint for static checks. Keep Windows security enabled.

## Next integration work
- The report and task contract is agreed (`docs/api.md`). T-04 is merged (PR #9, 49058cf), and T-05 is merged (PR #11, ffbb2f5). The officer task APIs are built (T-06, PR #12). The answer API is built (T-07).
- Hamza: all core frontend APIs are connected and verified; prepare the feature branch and rehearse the full team demo.

## Hamza's verified Windows backend recovery (25 December 2026)
The local PostgreSQL 17 server listens on 5432. A fresh database named civsync_fyp was configured in the ignored backend/.env on this machine; other installations can use their own database name. Set the actual DB_PASSWORD privately. Set a unique DJANGO_SECRET_KEY and DEMO_PASSWORD; never commit .env.

For Windows Application Control blocking the psycopg binary module, use the supported Python implementation with the installed PostgreSQL client library in the backend PowerShell terminal:

    $env:PATH = 'C:\Program Files\PostgreSQL\17\bin;' + $env:PATH
    $env:PSYCOPG_IMPL = 'python'
    .\venv\Scripts\python.exe manage.py check
    .\venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000

These variables apply only to the current shell. No security policy was disabled. The local Python 3.12 environment, migrations, seed_demo and existing Django tests were verified. To set up a new disposable development database, run migrate and seed_demo first, after confirming the database name and that it is newly created; do not reseed existing users unintentionally.

Local GET /api/health/ returned HTTP 200, service status ok; CORS allows http://localhost:5173. Django Admin can use the seeded administrator's email and the private DEMO_PASSWORD from .env. Live authentication and category list are available after PR #4 and #5. T-04 submission and T-05 list/detail APIs are merged. The protected submit and tracking pages are connected and verified on the integration branch. The officer task APIs are merged (T-06, PR #12) and the protected officer pages are connected. The T-07 answer API is merged and the citizen answer buttons are connected.

## Demo password recovery
DEMO_PASSWORD supplies the password during seeding; changing .env or restarting does not change the saved password hash for existing accounts. Do not reseed an existing database just for password recovery because the seed command also updates configuration and demo user fields. To reset one demo account, first verify the intended local development database and then run python manage.py changepassword citizen1@example.com in the configured backend environment; enter the password privately at the prompts.

## FR-09 current-location control (local feature branch)

On the report form, click Use My Current Location only if comfortable granting browser permission. It centers the map on an approximate blue device marker (reported accuracy in metres) without moving an existing complaint pin. Set issue pin here explicitly adopts that device position; otherwise click the map manually. Denying permission still allows manual selection. For a synthetic walkthrough use the development preview and Chrome Sensors override (S13: 33.613900, 72.967000); this verifies UI only, not real-world accuracy or official jurisdiction. The protected form submits the selected issue pin to the merged T-04 API. It shows the actual receipt, not a fabricated tracker.

## Citizen tracking (FE-02, local feature branch)

Sign in as a citizen and create a real complaint from /citizen/report, then click My reports. Cards show the reference, category, submission date and status instead of the description. Open a card to see the description, location, department status, work note when present and history. Other remains Pending Admin Review without a task card. The agreed 20-item pagination and request states were tested with mock responses during preparation, and the real T-05 protected list and detail, reload, empty state and 403 behavior were verified in an isolated browser with a separate database on 1 January. REPORT_TRACKING_API_READY is true on the feature branch. The preview remains in memory only. Live citizen answers use the merged T-07 API.

## Officer task integration (FE-03, feature/4.10-officer-integration)

In development preview, create a non-Other complaint and open the officer task from the citizen detail. The task has its own synthetic numeric ID. Accept, enter optional field staff name and progress note, then Start work. Resolve requires a work note. The citizen sees progress in the history and latest resolution note. If unresolved, resume the same task and preserve prior staff and work note. Blank optional staff on resume does not remove the previous name. TASK_API_READY is true. Real officer list, detail and accept/start/resolve were verified on 2 January with a separate seeded PostgreSQL database and actual browser. Foreign department denial, empty list and citizen readback also passed. Pagination and resume were covered by the earlier automated/mock checks. On 2 January, real browser verification also confirmed citizen reopening, same-task resume, second resolution and final closure.

## Technical MVP demo dry run (2 January 2027)

The section 8 demo in docs/context/PROJECT.md was exercised with a fresh seeded PostgreSQL database and a real isolated browser. The admin viewed 6 departments, 5 service areas and 22 routing rules. Citizen 1 submitted S3 Garbage and S13 Streetlights, and citizen 2 submitted S11 Drainage and Sewerage. The first two routed to RCB Sanitation and CDA, and S11 was Pending Admin Review without a task. Officer role and record isolation worked. The garbage report closed after confirmation. The Streetlights report reopened, the same task resumed and resolved again, then the citizen confirmed and closed it. Reload showed both notes. Database readback verified 3 reports, 3 incidents, 2 tasks and two closed reports. The database was removed. The team rehearsal and formal acceptance remain separate.
