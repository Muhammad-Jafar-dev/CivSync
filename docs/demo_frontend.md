# CivSync MVP frontend demo guide (26 December 2026)

## Scope and dependencies
- Login, registration, token/session management and role-based landing pages are built on the frontend against the planned accounts API.
- Citizen reporting, tracking, confirmation and officer task screens are built as UI, with development-only simulated workflow.
- On this checkout, account routes are empty; report and task API contracts are still to be designed in docs/api.md. No live end-to-end workflow has been verified. Do not describe the preview as a functioning database-backed MVP.
- Django Admin is the MVP configuration interface; the admin landing page is a shortcut, not a new React administration portal.

## Run the frontend
From the repository, run "cd frontend" then "npm run dev".
Open http://localhost:5173.

## Live demonstration of the frontend
1. Open /register. Explain the full name, email, password and confirmation fields. Submit mismatched passwords (at least eight characters) and show the error.
2. Open /login. Explain that a real successful sign-in needs Django to verify credentials and return JWT tokens. The frontend fetches /auth/me/ to determine the role. If the backend is unavailable, show the error rather than claiming success.
3. Try /citizen or /officer without a logged-in session. The protected route redirects to login. Only the backend enforces access to real records.
4. Open /preview/report from the home page's "MVP UI preview" link. The amber banner identifies a local simulation.
5. Choose Streetlights, type "Streetlight is not working near the road", and select a map pin. Click Create simulated report.
6. Open Officer preview, then the task. Accept task, Start work, Mark resolved. The simulated incident moves through the status timeline.
7. Open View citizen status. Confirm resolved, or choose Still unresolved to demonstrate reopening, then resolve again. The preview uses one fictional report and task, doesn't determine a department from geography, and writes nothing to the backend.
8. Reset preview; try category Other to show pending administrator review without a task. Real routing uses the configured service areas and responsibility rules on the backend.

## Explain the implementation
"React and TypeScript build the screens. Tailwind provides styling, React Router organizes pages, Leaflet captures geographic coordinates, and Axios sends REST API requests through a shared client. The authentication response contains JWT tokens; the frontend refreshes expired access tokens and obtains the role from the current-user endpoint. Django authorizes every request and PostgreSQL stores the actual records. The preview illustrates the planned workflow, but it does not replace backend integration."

## Repeatable checks
From frontend: "node --test tests/*.test.mjs" and "npm run build".
The tests check the frontend validation, API-response shapes, role paths and allowed simulated status transitions.
Do not claim database, security enforcement or production end-to-end tests based on these checks. Oxlint may fail to start on this Windows machine because Application Control blocks the native module; do not disable Windows security.

## Next integration work
- Ziafat: accounts API endpoints, expected token/current-user fields, password validation and role assignment.
- Jafar/team: agree report/task endpoint contracts, pagination, IDs, status history, permission errors and resolution actions.
- Hamza: replace pending list/form/detail handlers with typed API calls, connect server-backed categories, exercise auth/refresh with demo accounts, confirm real routing and permission enforcement, and update actual results in the test report.
