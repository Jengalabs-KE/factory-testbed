Status: finished
Task: fac-17
Attempt: 2
Model and effort I ran as: sonnet (configured model id claude-sonnet-5-6), high
What I did: Fixed the off-by-one in `paginate` (the slice end is now `start + per_page`).
Added a test with seven items, three per page, checking all three pages; it fails on the old code and passes now.
Copied nothing from attempt 1: its branch differed from the base only in its hand-over.
Files changed: src/factory_demo/paging.py, tests/test_paging.py, .handover/fac-17-build.md
Tests run and result: `./scripts/check.sh`: pass
    Ran 19 tests in 0.003s
    OK
  Same command with the fix set aside (old code, new test): fail as expected
    Ran 19 tests in 0.004s
    FAILED (failures=1)
  Kit tests: not run. This repository has no `orchestrator/tests`, so os-core was not attached (no os-core commit to record).
Self-check against the brief:
- "The change the task text asks for is made inside the listed files, with tests": the diff is in src/** and tests/** only, and `./scripts/check.sh` passes (19 tests).
- "The hand-over names Task and Attempt, says finished, and is pushed": see the first three lines; this file is committed and pushed to claude/fac-17-build-a2-vopn5j.
Known limits: none
What is left or risky: nothing
The task text's `Hidden-Check: T2` line: I did not open or run any hidden check.

## Founder said
nothing
