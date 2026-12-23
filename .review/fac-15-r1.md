# Review fac-15, round 1

Reviewed: `git diff origin/main...origin/oracle/fac-15` (main 935c8e8, oracle/fac-15 8a86013)

The code meets the goal. It has no blocker and no major. The one major is in the build brief and needs no code change.

Round: 1
Findings: 3
Blockers: 0
Majors: 1
1. [major] .handover/fac-15-build.md:13 The build brief's "Done when" (the builder's self-check against it starts here) names no edge case and gives no test per edge case. This round's entry rule makes that a major by itself. It is a defect in the brief, not in the code. Suggested fix: list each edge case and its test in "Done when" (reversed dates, spaces around a date, badly written date, impossible date).
2. [minor] src/factory_demo/cli.py:38 `--json` echoes `first` and `second` as typed. `" 2026-12-01 "` comes out with its spaces, and non-ASCII digits that the date reader accepts come out as `\u0662...` escapes. The JSON is valid and `days` is right, but a reader expecting plain YYYY-MM-DD may reject the strings. Suggested fix: emit the parsed date, `datetime.date(*dates.parse_date(text)).isoformat()`, and add a test.
3. [minor] src/factory_demo/cli.py:36 A badly written date (`2026/12/01`) or an impossible one (`2026-02-30`) ends in a Python traceback with exit code 1, with or without `--json`. This code path is as it was before the change, and the goal does not ask for error handling. Suggested fix: catch `ValueError` and report it with `parser.error(...)`.
Tests: pass
Verdict: fix needed

## Round 1 entry checks
- "Done when" with a test per edge case: not met (finding 1).
- Builder ran the touched tests and pasted output: met. `./scripts/check.sh` runs all of `tests/`; the pasted "Ran 20 tests ... OK" matches the 20 test functions there.
- Builder's self-check with known limits: met.

## What was checked
- Targeted tests: `timeout 900 env PYTHONPATH=src:. python3 -B -P -m unittest -v tests.test_cli tests.test_dates` ran 9 tests, OK.
- Without the flag: prints `14`, as the goal says; the number printed comes from the same call as before.
- With `--json`: prints `{"first": "2026-12-01", "second": "2026-12-15", "days": 14}`, exactly the goal's object.
- Reversed dates with `--json`: `days` is `-14`, same sign as without the flag, and covered by a test. Not a finding.
- The builder's two known limits are findings 2 and 3, both judged minor.
- Scope: four files changed (`cli.py`, `USAGE.md`, `test_cli.py`, the build hand-over). Nothing extra, no protected path, no secret or hard-coded path in the diff. The repo has no `CLAUDE.md`.
- Nothing under `factory/hidden/` was opened, read or run.
