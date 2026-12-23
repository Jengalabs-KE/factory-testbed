# Review fac-15, round 1 (in progress: targeted tests not run yet)

Reviewed: `git diff origin/main...origin/oracle/fac-15` (main 935c8e8, oracle/fac-15 8a86013)

Round: 1
Findings: 3
Blockers: 0
Majors: 1
1. [major] .handover/fac-15-build.md:13 The build brief's "Done when" (the builder's self-check against it starts here) names no edge case and gives no test per edge case; this round's entry rule makes that a major by itself. It is a defect in the brief, not in the code. Suggested fix: list each edge case with its test in "Done when" (reversed dates, spaces around a date, badly written date, impossible date).
2. [minor] src/factory_demo/cli.py:38 `--json` echoes `first` and `second` as typed, so anything the date reader accepts but that is not plain YYYY-MM-DD stays in the JSON strings. Suggested fix: emit the parsed date, `datetime.date(*dates.parse_date(text)).isoformat()`.
3. [minor] src/factory_demo/cli.py:36 A badly written or impossible date ends in a Python traceback, not a short error (same with and without `--json`, and the same as before this change). Suggested fix: catch `ValueError` and report it with `parser.error(...)`.
Tests: not run yet
Verdict: fix needed
