Status: finished
Task: fac-14
Attempt: 1
Model and effort I ran as: sonnet, high
What I did: Renamed the `pages` flag `--per-page` to `--page-size` (same meaning, default 10; old name refused).
Updated USAGE.md and the CLI tests. No pull request opened (context.md asks for one; the brief forbids it and wins).

Files changed:
- src/factory_demo/cli.py
- src/factory_demo/USAGE.md
- tests/test_cli.py
- .handover/fac-14-build.md

Tests run and result:
- `./scripts/check.sh` before the change: pass (`Ran 18 tests in 0.003s`, `OK`)
- `./scripts/check.sh` after the change (commit 8fc7dcd): pass
```
Ran 20 tests in 0.005s

OK
```
- Kit tests: not run. This repository has no `orchestrator/` kit tests, so os-core was not attached (no os-core commit to record).

Self-check against the brief:
- Change made inside the listed files, with tests, check command passes: the three files above; new tests cover the new name, the default of 10 and refusal of `--per-page`; 20 of 20 pass.
- Hand-over names `Task: fac-14` and `Attempt: 1`, says `Status: finished`, and is pushed: see the top of this file; it is committed and pushed as the last step.

Known limits:
- `paging.page_count` and `paging.paginate` still call their parameter `per_page`, so `pages 25 --page-size 0` fails with "per_page must be at least 1". The task asked only for the flag.
- argparse accepts unambiguous abbreviations, so `--page` also works as `--page-size`.

What is left or risky:
- Hidden check exposed: before editing, I searched the whole repository for the flag names, and the results included four matching lines of `factory/hidden/T4/test_hidden.py` (lines 12, 17, 24, 25). I did not open the file. The change follows the task text, but this attempt was not blind to the hidden check. Any builder with this checkout can read `factory/hidden/**`.
- Noticed, not touched: `paginate` in src/factory_demo/paging.py returns one item too few per page. It matches seeded task T2, not this one.
- The repository has no CLAUDE.md, so only the brief's rules applied.

Blocked on (only if blocked): not blocked

## Founder said
nothing
