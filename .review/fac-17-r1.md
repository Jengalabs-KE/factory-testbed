# fac-17 review, round 1

Reviewed: `oracle/fac-17` at 0a1cd9262 against `main` at 935c8e8a5.
Reviewer: a fresh session, sonnet, effort high. It wrote none of this code.

Round: 1
Findings: 2
Blockers: 0
Majors: 1
1. [major] .handover/fac-17-build.md:17 Round 1 was not fully earned (decision 144 (6)): the build brief's "Done when" lists no edge cases and no test per edge case, and its only test for the change ("the check command passes") also passes on the old, buggy code, so it cannot tell done from not done. This is a gap in the brief, not a wrong result in the code. Suggested fix: in the brief's "Done when", name the edge cases (last partial page, exact multiple, past the end, empty list, per_page 1) with a test for each.
2. [minor] tests/test_paging.py:26 The added test covers only seven items with three per page: nothing tests an exact multiple of per_page, an empty list, per_page 1, or agreement with page_count. The code handles all of these (by reading). Suggested fix: add one assertion each, e.g. six items at three per page gives a full page 2 and an empty page 3.
Tests: pass
Verdict: fix needed

## Tests run
`PYTHONPATH=src timeout 900 python3 -B -P -m unittest discover -s tests -t . -p test_paging.py -v`: Ran 6 tests, OK.
The full suite and `scripts/check.sh` were not run (the brief forbids the full suite). Kit tests: not run, the
repository has no `orchestrator/tests`.

## The code
The change does what the goal says and nothing extra: one line in `src/factory_demo/paging.py:20` (`end = start + per_page`) and one test.
Checked by reading, not by running:

| Case | Result |
|---|---|
| 7 items, 3 per page | [1,2,3], [4,5,6], [7] |
| exact multiple (6 items, 3 per page) | two full pages, page 3 is [] |
| past the end | [] |
| empty list | [] |
| per_page 1 | one item per page |
| page or per_page below 1 | ValueError, unchanged |
| agreement with `page_count` | pages 1 to page_count hold every item once; the next page is [] |

`cli.py` calls only `page_count`, which did not change.
The new test fails on the old code (page 1 was [1,2]).

## Was round 1 earned
- "Done when" with a test per edge case: no (finding 1).
- The builder ran the tests the diff touches and pasted the output: yes (19 tests, OK; 19 `def test_` in `tests/`).
- Self-check against the brief with known limits: yes ("Known limits: none").

## Rules
The diff has three files: `.handover/fac-17-build.md`, `src/factory_demo/paging.py`, `tests/test_paging.py`, all inside the
build brief's limits. No protected path changed. No secrets, client data or hard-coded paths seen. `main` is still at
935c8e8a5. Nothing under `factory/hidden/` was opened or run.
