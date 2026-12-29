# Ziafat: working state and log

Only Ziafat (or an assistant working for Ziafat) edits this file.

## Current work

- 29 Dec 2026 (written by Jafar; Ziafat should confirm)
- Active task: none in progress.
- Done: T-02 category list API, merged in PR #5 (32798c1). Active categories are sorted A to Z with Other last. 63 backend tests pass.
- Later: T-09 permission tests, after T-04 and T-06.
- Next step: `git switch develop` and `git pull` before starting new work.

## Log (newest first)

| Date | Task | What happened | Commit |
|---|---|---|---|
| 29 Dec 2026 | T-02 | PR #5 review fix puts active Other last and sorts remaining names A to Z. Regression test passed. Merged by Jafar as 32798c1. | aaa004a |
| 28 Dec 2026 | T-02 | Implemented WBS 4.2 category API. 22 configuration and 62 total backend tests passed with --keepdb. Django checks clean. | 0ccbe1d |
| 28 Dec 2026 | T-01 | Verified PR #4 merged on develop, all four accounts routes, migration 0002 applied and no missing migrations. 45 backend tests passed on rerun. 16 frontend tests passed and build succeeded with a size warning. T-02 route absent, ownership and response pending at that checkpoint. | ad48394 |
| Dec 2026 | 1.6 | Demo data research with the team (finalised 25 Dec) | merged in eaa72e5 |
