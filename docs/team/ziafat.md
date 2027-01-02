# Ziafat: working state and log

Only Ziafat (or an assistant working for Ziafat) edits this file.

## Current work

- T-09 DONE (feature/5.3-permission-tests). Added 22 tests in backend/accounts/test_permissions.py and updated T-09 evidence.
- Jafar approved DEC-032. docs/api.md and the exact health test now include the existing service field. No production changes.
- Focused health test passed. All 179 original and 22 new tests passed on isolated PostgreSQL. No migration changes or Django check issues.
- Jafar's two review tests caught both temporary permission changes. Both production files were restored byte for byte.
- Next step: T-10 team demo rehearsal (all). WBS 5.3.4 remains deferred with UC-05 under T-20.

## Log (newest first)

| Date | Task | What happened | Commit |
|---|---|---|---|
| 2 Jan 2027 | T-09 review | Jafar requested route and administrator tests. Removing category permissions caused five expected failures, including anonymous GET 200 instead of 401. Using the officer role for administrators caused two expected failures. Both files restored. All 201 tests passed on isolated PostgreSQL. | feature/5.3-permission-tests |
| 2 Jan 2027 | T-09 | Added JWT, role, isolation, privacy and regression tests. Initial run passed 198 of 199. Jafar approved the health contract correction (DEC-032). Focused check and full rerun passed, 199 of 199. | feature/5.3-permission-tests |
| 1 Jan 2027 | T-06 | Built by Ziafat (PR #12). Review corrections by Jafar. | PR #12 |
| 1 Jan 2027 | T-06 | Applied Hamza's approved validation in tasks/serializers.py and verified conversion in tasks/tests.py. All 150 backend tests passed, including 43 task tests and nine transaction and concurrency checks. Three isolated live workflows passed. Temporary server stopped and databases removed. | feature/4.5-officer-tasks |
| 1 Jan 2027 | T-06 | Phases 2 to 6 after 002a5ff. Detail, accept, start/resume and resolve. All 148 tests passed. The nine focused tests covered locks, rollback and concurrent actions. Live T06-LIVE-20270101-A01 and B01 have matching report, incident and task IDs 23 and 24 respectively. Both resolved. History IDs 89 to 106. | feature/4.5-officer-tasks |
| 1 Jan 2027 | T-06 | Phase 1 passed 116 backend tests. Live T06-P1-20270101-A01 to A21 and B01 have matching report, incident and task IDs 1 to 22. All 22 tasks remain Assigned. | bba2bb9 |
| 29 Dec 2026 | T-02 | PR #5 review fix puts active Other last and sorts remaining names A to Z. Regression test passed. Merged by Jafar as 32798c1. | aaa004a |
| 28 Dec 2026 | T-02 | Implemented WBS 4.2 category API. 22 configuration and 62 total backend tests passed with --keepdb. Django checks clean. | 0ccbe1d |
| 28 Dec 2026 | T-01 | Verified PR #4 merged on develop, all four accounts routes, migration 0002 applied and no missing migrations. 45 backend tests passed on rerun. 16 frontend tests passed and build succeeded with a size warning. T-02 route absent, ownership and response pending at that checkpoint. | ad48394 |
| Dec 2026 | 1.6 | Demo data research with the team (finalised 25 Dec) | merged in eaa72e5 |
