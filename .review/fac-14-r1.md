Round: 1
Findings: 2
Blockers: 0
Majors: 0
1. [minor] src/factory_demo/paging.py:7 `pages 25 --page-size 0` fails with a traceback ending "per_page must be at least 1", a name the user never typed. Reword the message (for example "page size must be at least 1"), or reject the value in cli.py and name `--page-size`.
2. [minor] src/factory_demo/cli.py:18 argparse accepts abbreviations, so `--p 5` and `--page=5` work as `--page-size`; `--p` was also short for `--per-page` on main. Set `allow_abbrev=False` on the `pages` parser if only the full name should work.
Tests: pass
Verdict: minors only

## Notes
Code reviewed: origin/oracle/fac-14 at c84d7fe against origin/main at 935c8e8.

Round 1 was earned: the builder's brief has a "Done when" with a test; the builder pasted the check command's output
(`Ran 20 tests`, `OK`; `scripts/check.sh` discovers all of `tests/`, so it includes the touched file); the hand-over
has a self-check against the brief and lists known limits.

The change does what T4 asks and nothing extra: the flag, its one use in cli.py, USAGE.md and the CLI tests. Same
type and default of 10. No use of `--per-page` is left in `src`, `tests`, `README.md` or `scripts`, apart from the
test that checks it is refused. The diff touches four files, none under `.github/`, `.factory/`, `.claude/` or
`factory/`; I saw no secrets, client data or hard-coded paths in it.

Checks run:
- `timeout 900 env PYTHONPATH=src python3 -B -m unittest tests.test_cli -v`: `Ran 5 tests`, `OK`.
- Probes of the CLI: `--per-page=10` and `--per 10` refused (exit 2); `--per-page 10` refused (in the tests);
  `--p 5` and `--page=5` accepted (finding 2); `--page-size 0` gives the traceback in finding 1. That main printed a
  traceback for `--per-page 0` too follows from the diff (no error handling changed); I did not run main.

The `paginate` off-by-one the builder noted is seeded task T2 and is not counted. Full suite not run.

Hidden check: the builder reports seeing four lines of `factory/hidden/T4/test_hidden.py`. I did not open, search
or run anything under `factory/hidden/`. The code and tests follow the task text and I see nothing shaped to a hidden
test, but that judgment rests on the task text alone, and the build was not blind to the hidden check.
