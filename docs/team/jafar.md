# Jafar: working state and log

Only Jafar (or an assistant working for Jafar) edits this file.

## Current work

| Field | Value |
|---|---|
| Updated | 2 Jan 2027 |
| Active task | None in progress. T-07 is done on `feature/4.6-confirm-reopen` |
| Done | T-07 confirm or reopen: `get_incident()`, `respond_to_resolution()`, `IsLinkedCitizen`, `POST /api/incidents/{id}/respond/`, 12 Postman requests. Reviewed T-06 (merged in PR #12, ce92a91) and made the review corrections. T-05 my reports and report detail: `get_my_reports()`, `get_report()`, `get_citizen_history()`, `can_respond()`, `IsReportOwner`, `GET /api/reports/`, `GET /api/reports/{id}/`, Postman report requests. T-04 merged (PR #9, 49058cf). T-03 merged (PR #8, ba09b4f). T-01 merged (PR #4, ad48394). Reviewed and merged Ziafat's T-02 (PR #5, 32798c1) and Hamza's live category list (PR #6, 8512c0f). Status docs updated |
| Verified | With T-07: 179 backend tests pass, no missing migrations, all 44 Postman requests pass on a local server with the demo data (2 Jan). With T-06: 151 backend tests pass, no missing migrations (1 Jan). With T-05: 107 backend tests pass, no missing migrations (1 Jan). All 19 Postman requests pass on a local server with the demo data (1 Jan). On develop 8512c0f: 21 frontend tests and the build pass (29 Dec) |
| Next step | Review the live officer pages and answer buttons (T-08, Hamza), then the demo run (T-10) |

## Log (newest first)

| Date | Task | What happened | Commit |
|---|---|---|---|
| 2 Jan 2027 | T-07 | Confirm or reopen API built with 28 new tests. Postman confirmation requests added | branch `feature/4.6-confirm-reopen` |
| 1 Jan 2027 | T-06 | Reviewed PR #12 and made the review corrections: one department check for all task addresses, a query count test for the list, Postman folder 04 and the status docs. DEC-020 approved | ce92a91 (PR #12) |
| 1 Jan 2027 | T-05 | My reports and report detail API built with 23 new tests. Postman report requests added | branch `feature/4.3-track-reports` |
| 1 Jan 2027 | T-04 | Submit report API built with 21 new tests, then merged | 49058cf (PR #9) |
| 1 Jan 2027 | T-03 | Report, incident and task API contract agreed with Hamza and written in `docs/api.md`. DEC-024 confirmed, DEC-027 to DEC-031 added | ba09b4f (PR #8) |
| 29 Dec 2026 | T-08 | Reviewed, approved and merged PR #6 (live category list, Hamza) | 8512c0f |
| 29 Dec 2026 | T-02 | Reviewed PR #5, asked for Other to be last in the list, then approved and merged it | 32798c1 |
| 28 Dec 2026 | T-01 | PR #4 approved and merged into develop by Hamza | ad48394 |
| 28 Dec 2026 | T-01 | Fixed Hamza's two review findings: passwords of only spaces, and old emails with capitals (migration `accounts/0002`) | 35bef5e |
| 27 Dec 2026 | T-01 | Accounts API built, covering Ziafat's backend work. PR #4 opened | 2c5a4ee |
| 27 Dec 2026 | T-00 | Hamza's frontend work merged (PR #3) | c18a7e5 |
| 26 Dec 2026 | none | Shared working docs created (state, tasks, decisions, team, recovery, context) | 537b78e (PR #2) |
| 25 Dec 2026 | 3.1 | Laptop setup done: Python 3.14, Node 24, PostgreSQL. migrate, seed_demo, admin login and "API connected" all worked | none |
| 25 Dec 2026 | 1.6 | Demo data version 6 merged (PR #1) | eaa72e5 |
| 24 Dec 2026 | 3.2, 3.3 | Repository and foundation pushed | 46dcc69, c1b09a8 |
