Status: finished
Task: fac-13
Part: rev1
Attempt: 3
Model and effort I ran as: Sonnet 5.6 (session configured as claude-sonnet-5-6), effort high as given in the brief

What I did: round 1 review of `oracle/fac-13` (81c591d) against `main` (935c8e8). Report: `.review/fac-13-r1.md`.
Branch: claude/fac-13-rev1-a3-yqto3m (the one assigned to this session), based on origin/oracle/fac-13.

Result: 4 findings, 0 blockers, 1 major. Tests: pass. Verdict: fix needed.
The one major is the round-1 gate (the build brief's "Done when" has no test per edge case). The code itself has
only minors.

Tests run:
- `timeout 900 env PYTHONPATH=src python3 -B -P -m unittest -v tests.test_dates` (the brief's command): fails to
  import `tests` ("No module named 'tests'"), because `-P` keeps the current folder off the import path. This is a
  fault in the command, not in the branch. The brief's command needs `PYTHONPATH=src:.`.
- `timeout 900 env PYTHONPATH=src:. python3 -B -P -m unittest -v tests.test_dates tests.test_cli`: 11 tests, OK.
- The branch's tests/test_dates.py on a temporary worktree of main: 8 tests, 8 subtest failures (expected). The
  worktree was removed.
- A scratch probe of edge inputs against parse_date, and one `days` command with a bad date.
- Full suite: not run.
- Kit tests: not run. This repository has no kit tests, so I did not attach os-core; there is no os-core commit to
  record.

Not opened or run: anything under factory/hidden/. No pull request opened.

## Founder said
nothing
