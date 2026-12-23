Round: 1
Findings: 2
Blockers: 0
Majors: 0
1. [minor] src/factory_demo/paging.py:7 `pages 25 --page-size 0` (or a negative value) fails with "per_page must be at least 1", a name the user never typed. Reword the message (for example "page size must be at least 1"), or reject the value in cli.py and name `--page-size`.
2. [minor] src/factory_demo/cli.py:18 argparse accepts abbreviations, so `--p`, `--pa` and `--page` work as `--page-size`; `--p` was also short for `--per-page` on main. Set `allow_abbrev=False` on the `pages` parser if only the full name should work.
Tests: not run yet
Verdict: pending (tests not run yet)

## Notes
- Code reviewed: origin/oracle/fac-14 at c84d7fe against origin/main at 935c8e8. From reading only so far.
