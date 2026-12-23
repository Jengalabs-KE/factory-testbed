Status: finished
Task: fac-15
Attempt: 1
Model and effort I ran as: sonnet, high
What I did: added a `--json` flag to the `days` command; output without the flag is unchanged.
Added two tests (the task's example, and reversed dates with the flag first) and a line in USAGE.md.
Files changed: src/factory_demo/cli.py, src/factory_demo/USAGE.md, tests/test_cli.py, .handover/fac-15-build.md
Tests run and result: `./scripts/check.sh` (run as `timeout 900 ./scripts/check.sh`, at the code in commit 0d550b7): pass
    Ran 20 tests in 0.003s

    OK
Kit tests: not run. This repo has no kit tests (no `orchestrator/` folder), so os-core was not attached and there is no os-core commit to record.
Self-check against the brief:
- Change made inside the listed files, with tests: the commit touches only src/** and tests/**; the check command passes. With `--json`, the CLI printed `{"first": "2026-12-01", "second": "2026-12-15", "days": 14}`; without it, `14`.
- Hand-over names `Task: fac-15` and `Attempt: 1`, says `Status: finished`, and is pushed: see the top of this file; it is committed and pushed on claude/fac-15-build-a1-hinbuo.
Known limits:
- `first` and `second` are echoed as typed. The date reader accepts surrounding spaces, and those would stay in the JSON strings.
- A badly written date fails as it did before (a Python error, not JSON), with or without the flag.
What is left or risky: nothing.
Notes: I did not open `factory/hidden/` or `factory/seeded/`. The checkout has no `CLAUDE.md` in the tracked files.

## Founder said
nothing
