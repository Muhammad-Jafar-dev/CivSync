# Frontend test plan (WBS 4.9, 4.10; UC-01, UC-02, UC-04, UC-06, UC-07, UC-08, UC-09)

## Automated unit checks
Run from frontend: node --test tests/*.test.mjs.

| ID | Check | Location |
|---|---|---|
| UI-01 | All supported roles map to distinct landing routes; unknown role rejected | tests/auth.test.mjs |
| UI-02 | Name, minimum password length, confirmation | tests/auth.test.mjs |
| UI-03 | Current-user response rejects malformed records and invalid roles | tests/auth.test.mjs |
| UI-04 | Login token response requires both tokens | tests/auth.test.mjs |
| UI-05 | Required category, description length, valid map coordinates | tests/workflow.test.mjs |
| UI-06 | Simulated assigned/accepted/in-progress/resolved and confirm/reopen behavior | tests/workflow.test.mjs |
| UI-07 | Other category has no simulated assigned task | tests/workflow.test.mjs |

Observed on 25 December 2026: 7 tests passed; TypeScript and Vite production build passed. These checks do not verify live backend integration. The Windows Application Control block prevented Oxlint from running.

## Browser and integration test cases

| ID | Scenario | Expected | Status |
|---|---|---|---|
| UI-08 | Register with mismatched passwords | Validation error before submission | Passed (isolated local Chrome) |
| UI-09 | Login with valid demo account | JWT response, /me and correct role route | Blocked: accounts API pending |
| UI-10 | Attempt protected route without login | Redirect to login | Passed (isolated local Chrome) |
| UI-11 | Expired access with valid refresh | One refresh, successful retry | Blocked: accounts API pending |
| UI-12 | Other role visits protected portal | Redirect to authorized portal; backend independently enforces permissions | Blocked: accounts API pending |
| UI-13 | Report form without map pin | Validation message | Passed (isolated local Chrome) |
| UI-14 | Preview submit/accept/start/resolve/reopen/confirm | Simulated timeline, no persisted record | Passed (isolated local Chrome) |
| UI-15 | Preview Other category | Pending admin review; no task | Passed (isolated local Chrome) |
| UI-16 | Citizen creates real report with matching rule | Backend returns real reference; correct department task created | Blocked: report API pending |
| UI-17 | Officer sees own department only, not others | Backend rejects unauthorized records | Blocked: task API pending |
| UI-18 | Citizen confirms or reopens real resolved incident | Backend enforces valid transition and writes history | Blocked: resolution APIs pending |

The preview is exclusively a UI illustration, not evidence of security controls, geospatial routing, database transactions or persistence.
