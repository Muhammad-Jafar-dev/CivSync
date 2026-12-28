# Ziafat: working state and log

Only Ziafat (or an assistant working for Ziafat) edits this file.

## Current work

- 29 Dec 2026 | T-02 | PR #5 | feature/4.2-categories-api
- Goal and plan: test the review case, sort active categories A to Z with Other last in one query, then verify and update docs.
- Done: Initial implementation pushed in 0ccbe1d.
- Files: backend/configuration/services.py, tests.py and related documentation.
- Regression test reproduced Other before Roads and Water. Added Case and When in get_active_categories().
- Verified one category query, 23 configuration tests and 63 total tests passed with --keepdb. No migration changes. Docs updated.
- Next step: Review the local diff for PR #5. The fix is uncommitted and T-02 remains IMPLEMENTED.

## Log (newest first)

| Date | Task | What happened | Commit |
|---|---|---|---|
| 29 Dec 2026 | T-02 | PR #5 review fix puts active Other last and sorts remaining names A to Z. Regression test passed. | Uncommitted |
| 28 Dec 2026 | T-02 | Implemented WBS 4.2 category API. 22 configuration and 62 total backend tests passed with --keepdb. Django checks clean. | 0ccbe1d |
| 28 Dec 2026 | T-01 | Verified PR #4 merged on develop, all four accounts routes, migration 0002 applied and no missing migrations. 45 backend tests passed on rerun. 16 frontend tests passed and build succeeded with a size warning. T-02 route absent, ownership and response pending at that checkpoint. | ad48394 |
| Dec 2026 | 1.6 | Demo data research with the team (finalised 25 Dec) | merged in eaa72e5 |
