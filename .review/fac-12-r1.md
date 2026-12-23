# Review fac-12, round 1

Scope: `git diff origin/main...origin/oracle/fac-12` (main at 935c8e8, oracle/fac-12 at 1cd0c97).

Round: 1
Findings: 2
Blockers: 0
Majors: 1
1. [major] .handover/fac-12-build.md:14 Round 1 was not fully earned: the build brief's "Done when" (as pasted to the reviewer) has no test per edge case. Its only test is "the check command passes", which names no case and does not by itself show the bug is fixed. This is a gap in the brief, not a defect in the code. Suggested fix: list each case with its test in "Done when" (full page, short last page, page past the end, per_page 1, empty list).
2. [low] tests/test_paging.py:18 No test covers per_page=1 or an empty list. Both behave correctly (probed). Suggested fix: assert `paginate([1, 2], 2, 1) == [2]` and `paginate([], 1, 3) == []`.
Tests: pass
Verdict: fix needed

## The code change
- No code defect found. `end = start + per_page` fixes the off-by-one and the diff does nothing extra (paging.py one line, two tests, the build hand-over).
- Probed on the branch: full page, short last page `[7]`, last page of an exact multiple `[4, 5, 6]`, past the end `[]`, per_page 1, empty list `[]`, tuple and string input. All correct.
- No other caller: `cli.py` uses only `page_count`, and `USAGE.md` does not mention `paginate`.
- No protected path, `main` change, secret or hard-coded path in the diff.
- `factory/hidden/` was not opened, read or run.

## The one major
It rests only on the brief's round-1 rule ("a test per edge case", a missing one is a major). The delivered tests do cover the two cases the task text names. If the orchestrator counts "test: the check command passes" as meeting that rule, finding 1 drops and the verdict is `minors only`.

## Other round-1 checks: present
- Builder ran the tests the diff touches and pasted the output (summary lines, and the failure before the fix).
- Self-check against the brief is there, with known limits.

## Checks run
- The brief's command as written, `PYTHONPATH=src python3 -B -P -m unittest -v tests.test_paging`, fails to import (`No module named 'tests'`, Python 3.13, `-P` drops the current folder). This is in the command, not the branch.
- `timeout 900 env PYTHONPATH=src:. python3 -B -P -m unittest -v tests.test_paging tests.test_cli` on the branch: 10 tests, OK.
- The branch's `tests/test_paging.py` against main's `paging.py` (scratch checkout): 7 tests, 1 failure, `test_full_page_holds_per_page_items` (`[1, 2] != [1, 2, 3]`). The new test catches the bug. The last-page test also passes without the fix, as the builder said.
- Full suite: not run. Kit tests: not run.
