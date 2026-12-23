# fac-17 review, round 2

Reviewed: `oracle/fac-17` at 3b84db920 against `main` at 935c8e8a5.
Reviewer: a fresh session, Opus, effort high. It wrote none of this code.
State of this report: findings from reading; tests not run yet.

Round: 2
Findings: 2
Blockers: 0
Majors: 0
1. [minor] tests/test_paging.py:26 No test covers an item count that is an exact multiple of per_page, an empty list, per_page 1, or `paginate` refusing a per_page below 1. The code is right for all of them by reading. Suggested fix: one assertion each, e.g. six items at three per page gives [4, 5, 6] on page 2 and [] on page 3.
2. [minor] .factory/inspect/selftest/test_rules.py:228 The inspector's self-tests copy the repository's own `src/` and expect the bug to be there: line 228 replaces the text `end = start + per_page - 1`, which this fix removes, and the tests at lines 222 and 233 expect hidden check T2 to fail on the base code. By reading, all three fail once this change is on `main`. CI does not run the self-tests, so no PR is blocked. Suggested fix: a separate task that makes the self-tests write the buggy line into their throw-away base; this task may not touch `.factory/**`.
Tests: not run yet
Verdict: minors only
