# Review fac-12, round 1 (in progress: tests not run yet)

Scope: `git diff origin/main...origin/oracle/fac-12` (main at 935c8e8, oracle/fac-12 at 1cd0c97).

Round: 1
Findings: 2
Blockers: 0
Majors: 1
1. [major] .handover/fac-12-build.md:14 Round 1 was not fully earned: the build brief's "Done when" (as pasted to the reviewer) has no test per edge case. Its only test is "the check command passes", which names no case and does not by itself show the bug is fixed. This is a gap in the brief, not a defect in the code. Suggested fix: list each case with its test in "Done when" (full page, short last page, page past the end, per_page 1, empty list).
2. [low] tests/test_paging.py:18 No test covers per_page=1 or an empty list. Both read correct from the code. Suggested fix: assert `paginate([1, 2], 2, 1) == [2]` and `paginate([], 1, 3) == []`.
Tests: not run yet
Verdict: fix needed
