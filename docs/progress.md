# CivSync progress (7th semester MVP)

Status values: Done, In progress, Next, Later. Update this file in the same pull request as the work.

## MVP scope
Core workflow: a citizen submits a report with a map pin, the system routes it by rules to a departmental task, the officer processes and resolves it, and the citizen confirms or reopens it. Configuration is done through the Django admin site in the MVP.

## Foundation (Increment 1, WBS 3)
| WBS | Task | Owner | Status |
|---|---|---|---|
| 3.1 | Development tools installed on each laptop | All | In progress |
| 3.2 | GitHub repository with main and develop branches | Jafar | Done |
| 3.3 | Django project, six apps, models and migrations | Jafar | Done |
| 3.4 | React project with routing, API client and map | Hamza | Done |
| 3.5 | Frontend reaches the API (health check page) | All | Done (Hamza local health and CORS verified; check other laptops) |
| 4.2 | Demo configuration data and seed command | Ziafat | Done |

## MVP features
| WBS | Task | Use case | Owner | Status |
|---|---|---|---|---|
| 4.1 | Register, login, token refresh, current user API | UC-01, UC-02 | Ziafat (covered by Jafar) | Done (PR #4, ad48394) |
| 4.2 | T-02 Configuration category list API, Increment 2 (FR-06, related FR-42) | UC-04 action 1.1, related UC-16 | Ziafat | Done (PR #5, 32798c1). The live form uses it since PR #6 |
| 4.9 | Login and register pages, token handling, role-based pages | UC-01, UC-02 | Hamza | Done for auth UI (local role login, registration smoke and token refresh verified; report/task integration separate) |
| 4.3 | Submit report: routing and one-transaction save | UC-04 | Jafar | Next |
| 4.9 | Report form with map pin, device location and category list | UC-04 | Hamza | In progress (live categories PR #6; FR-09 and proposed T-04 adapter verified on local feature branch; live report POST pending) |
| 4.3 | My reports list and report detail with status history | UC-06 | Jafar | Later |
| 4.9 | My reports page and status timeline | UC-06 | Hamza | In progress (UI preview and timeline; API pending) |
| 4.5 | Officer task list and task actions (accept, start, resolve) | UC-08, UC-09 | Jafar | Later |
| 4.10 | Officer task list and task detail pages | UC-08, UC-09 | Hamza | In progress (UI and simulated actions; task API pending) |
| 4.6 | Confirm resolved or report unresolved (close or reopen) | UC-07 | Jafar | Later |
| 4.9 | Confirmation buttons for the citizen | UC-07 | Hamza | In progress (UI preview only; API pending) |
| 5.3 | Permission tests (401, other department, other citizen) | NFR-02 | Ziafat | Later |

## Hamza Shahid | 25 December 2026

| WBS | Deliverable | Status |
|---|---|---|
| 2.6 | [Citizen, officer and administrator sketches](wireframes.md) | Done |
| 4.7 | [Offline category classifier experiment](../backend/ai/EXPERIMENT.md) | In progress (synthetic starter samples and trained baseline; real data and API pending; excluded from core MVP) |
| 4.9, 4.10 | Tab sessions, multiple preview reports, pin fallback, resume and closure | In progress (simulated workflow verified, live APIs pending) |
| 5.2 | Postman cases reviewed against develop eaa72e5 | In progress (health GET/POST verified directly, accounts planned, remaining contracts absent) |
| 5.4 | [Frontend checks](testing/frontend_test_cases.md) | In progress (13 automated checks and keyboard preview verified, integration pending) |
| 5.9 | [Usability protocol](testing/user_acceptance_checklist.md) | In progress (no participants yet) |
| 6.5 | [Frontend demo and recovery guide](demo_frontend.md) | Done for preview |

## Stretch (only if the MVP works)
Nearby search and join (UC-05), photographs, password reset with console email (UC-03), in-app notifications, daily closing command.

## Next semester
Link and unlink reports, department requests, task return, admin review, monitoring, React admin portal, AI category suggestion, Gmail password reset, load test.

## 27 December 2026 | Hamza's local MVP clarification
WBS 4.9 and 4.10: required resolution work note, citizen note and timeline, same-task resume and explicit Pending Admin Review in development preview. Live API integration still pending. Second unresolved admin escalation and assigning a department from Django admin review are next semester.

## 29 December 2026 | T-08 category slice
Accounts API merged in PR #4 and local authentication verified. Categories API merged in PR #5 at 32798c1. The protected form fetches real active category IDs through Axios, handles loading/error/empty responses and validates membership before checking the description and pin. The preview keeps its string codes and fixed demo pin separately. 21 frontend tests and the production build passed; isolated browser verified live categories, valid draft, load error/retry, stale selection and empty list, plus preview Other. Lint execution was blocked by Windows Application Control; no policy was changed. Real report submission, tracking, tasks and Postman execution remain pending.

## 31 December 2026 | FR-09 and T-08 contract-first preparation

Local `feature/4.9-report-integration` from `aecef69`: device location is optional, and the complaint pin is chosen independently. The proposed T-04 report request/response is typed and tested with mocked transport. 28 frontend tests passed, the production build passed, lint had zero errors and three existing warnings. Isolated Chrome passed synthetic location success, denial and delayed-result/manual-pin preservation. No real device-location request, report submission, database write, or new backend API was verified. T-03 contract agreement and real T-04/T-05 endpoints remain pending.

## 1 January 2027 | T-08 / FE-02 contract-first tracking preparation

Local feature/4.9-report-integration: proposed T-05 list/detail types, response validation, authenticated GET adapters, pagination, request cancellation, errors, retry, report cards and detail timeline prepared. List omits description, pending review shows no department, and the response action is not connected. 33 frontend tests and production build passed. Lint has zero errors and three pre-existing warnings. Browser preview and isolated browser-only mock GETs verified list, pagination, detail, work note, pending review, permission errors, retry and empty state. Protected report tracking remains explicitly disabled pending T-03/T-05 agreement and verification. No backend or database changes.

## 1 January 2027 | T-08 / FE-03 officer task preparation

Local feature/4.9-report-integration: proposed T-06 task list/detail and action adapters, shared preview and protected task UI, optional staff and progress notes, and required work note prepared. Numeric task ID, pagination, linked reports, task/incident states and history use proposed fields. Actions use server responses, reject invalid transitions, prevent duplicate sends and require refresh after unknown outcomes. 41 frontend tests, production build and isolated browser preview and synthetic GET/POST cases passed. Lint zero errors and three existing warnings. Protected task routes stay disabled pending T-06. No actual task persistence or department authorization was verified.
