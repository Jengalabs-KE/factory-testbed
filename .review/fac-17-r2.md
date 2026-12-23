# fac-17 review, round 2

Reviewed: `oracle/fac-17` at 3b84db920 against `main` at 935c8e8a5.
Reviewer: a fresh session, Opus, effort high. It wrote none of this code.

Round: 2
Findings: 3
Blockers: 0
Majors: 0
1. [minor] tests/test_paging.py:26 No test covers an item count that is an exact multiple of per_page, an empty list, per_page 1, or `paginate` refusing a per_page below 1. The code is right in all four (run, see below), but the tests still pass if the per_page check is deleted from `paginate`. Suggested fix: one assertion each, e.g. six items at three per page gives [4, 5, 6] on page 2 and [] on page 3.
2. [minor] .factory/inspect/selftest/test_rules.py:228 The inspector's self-tests copy the repository's own `src/` and expect the bug to be there. Line 228 replaces the text `end = start + per_page - 1`, which this fix removes, and the tests at lines 223 and 233 expect hidden check T2 to fail on code that is now fixed. By reading, all three fail once this change is on `main`; I did not run them, because they run the hidden check. CI does not run the self-tests, so no PR is blocked. Suggested fix: a separate task that makes these self-tests put the buggy line into their throw-away base. This task could not do it: `.factory/**` is protected.
3. [minor] .handover/fac-17-build.md:17 Round 1's major, lowered: the build brief's "Done when" named no special cases and no test for each. Suggested fix: name them in the "Done when" of later build briefs; for this task, finding 1 holds what is still missing.
Tests: pass
Verdict: minors only

## Does round 1's major stand
The fact stands, the severity does not. A major needs a real case that gives a wrong or unsafe result, or a promised
rule that can be got round in normal use.
- No case gives a wrong result: I ran every special case round 1 named, and all are right.
- The strongest argument for major is that the build passed without the test-per-case list that decision 144 (6) asks
  for, so a rule was got round. I do not follow it, because the harm that rule guards against did not happen: the
  builder added a test that fails on the old code (I ran it), so done can be told from not done. What remains is a gap
  in a work order and three untested cases that work.
- Decision 144 itself is not in this repository. I judged from the brief's and round 1's description of it.

## The definition of done, line by line
| Line | Test | Exists, asserts its case, passes |
|---|---|---|
| Full pages hold per_page items, a short last page holds the rest | `PaginateTest.test_pages_hold_per_page_items_and_last_holds_the_rest` | yes: 7 items, 3 per page, all three pages |
| A page past the end is empty | `PaginateTest.test_past_the_end_is_empty` | yes: 3 items, page 5, 2 per page |
| A page below one is refused | `PaginateTest.test_page_below_one_refused` | yes: page 0 gives ValueError |
| Exact multiple of per_page | none | I ran 6 items, 3 per page: [1, 2, 3], [4, 5, 6], then [] |
| Empty list | none | I ran pages 1 and 2: [] and [] |
| per_page 1 | none | I ran 3 items: [1], [2], [3], then [] |

## Tests run
`PYTHONPATH=src timeout 900 python3 -B -P -m unittest discover -s tests -t . -p test_paging.py -v`, on the branch as it is:

    Ran 6 tests in 0.000s
    OK

My own throw-away script (not committed):
- `paginate` against `page_count`, for 0 to 40 items and per_page 1 to 45 (1845 combinations): pages 1 to `page_count`
  hold every item once and in order, every page but the last is full, and the next page is empty.
- The same six tests on the old `paging.py`: only the new test fails. So it would have caught the bug.
- The same six tests with the per_page check deleted from `paginate`: all pass (finding 1).

Not run: the full suite and `scripts/check.sh` (the brief forbids the full suite), the inspector's self-tests (finding 2),
and the kit tests (this repository has no `orchestrator/tests`, so os-core was not attached). Nothing under
`factory/hidden/` was opened or run.

## The change and the rules
- The code change is one line, `src/factory_demo/paging.py:20`, plus one test. It does what the goal says and nothing extra.
- `cli.py` calls only `page_count`, which did not change. Nothing else in `src/` calls `paginate`.
- The other files in the diff are the hand-overs and round 1's report. No protected path changed. No secrets, client
  data or hard-coded paths.
- `main` has moved to 416d2a8 since (fac-11, `textutil` only). A trial merge with the branch has no conflicts.
