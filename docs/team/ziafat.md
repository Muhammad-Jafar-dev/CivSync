# Ziafat: working state and log

Only Ziafat (or an assistant working for Ziafat) edits this file.

## Current work

- T-06 Phase 1 on feature/4.5-officer-tasks. Goal is the department-only GET /api/tasks/ list (UC-08).
- Approved order in backend/tasks is services.py, serializers.py, views.py, urls.py and tests.py, checking each part.
- Done: 1 Jan 2027. Phase 1 list API and docs built. All 9 list tests and 116 total tests passed with --keepdb. No migration changes.
- Detail and actions are outside Phase 1. T-06 stays open.
- Live HTTP verified 1 Jan 2027. All 22 T-04 submissions returned 201. Local T06-P1-20270101 labels A01 to A21 have matching report, incident and task IDs 1 to 21 (CDA). B01 has ID 22 for all three (RCB Sanitation). 88 history entries added.
- All six remaining checks passed. Department lists stayed isolated across nine override requests. All 22 items had eight fields, numeric coordinates and one linked report each. CDA returned 20 then 1 newest first, then 404.
- Live data had no equal timestamps or multi-report incidents. Those cases passed in automated tests.
- Next: Ziafat reviews the live results and commits manually. Wait for explicit approval before Phase 2.

## Log (newest first)

| Date | Task | What happened | Commit |
|---|---|---|---|
| 29 Dec 2026 | T-02 | PR #5 review fix puts active Other last and sorts remaining names A to Z. Regression test passed. Merged by Jafar as 32798c1. | aaa004a |
| 28 Dec 2026 | T-02 | Implemented WBS 4.2 category API. 22 configuration and 62 total backend tests passed with --keepdb. Django checks clean. | 0ccbe1d |
| 28 Dec 2026 | T-01 | Verified PR #4 merged on develop, all four accounts routes, migration 0002 applied and no missing migrations. 45 backend tests passed on rerun. 16 frontend tests passed and build succeeded with a size warning. T-02 route absent, ownership and response pending at that checkpoint. | ad48394 |
| Dec 2026 | 1.6 | Demo data research with the team (finalised 25 Dec) | merged in eaa72e5 |
