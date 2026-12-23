# Hand-over: fac-17, part rev2 (review, round 2)

Status: finished
Task: fac-17
Attempt: 2
Model: Opus (configured model id claude-opus-5-6), effort: high

What I did: reviewed `oracle/fac-17` (3b84db920) against `main` (935c8e8a5), round 2. Report: `.review/fac-17-r2.md`.
Result: 0 blockers, 0 majors, 3 minors. Tests: pass. Verdict: minors only.
Round 1's major does not stand as a major; it is kept as a minor, with the reasons in the report.
New since round 1: three of the inspector's own self-tests expect the T2 bug to be in `src/`, so by reading they will fail
once this fix is on `main`. CI does not run them. They need a separate task, because `.factory/**` is protected.

Tests run:
- `PYTHONPATH=src timeout 900 python3 -B -P -m unittest discover -s tests -t . -p test_paging.py -v`: Ran 6 tests, OK.
- A throw-away script of my own (not committed): the special cases and 1845 combinations against `page_count`, all right;
  the new test fails on the old code.

Not run: the full suite and `scripts/check.sh` (the brief forbids the full suite); the inspector's self-tests (they run the
hidden check). Kit tests: not run. This repository has no `orchestrator/tests`, so os-core was not attached (no commit to
record). `factory/hidden/`: not opened or run.

## Founder said
nothing
