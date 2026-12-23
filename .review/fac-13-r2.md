Round: 2
Findings: 4
Blockers: 0
Majors: 0
1. [minor] src/factory_demo/dates.py:18 A date that does not exist raises datetime's own message ("day is out of range for month") without the text passed in, so `days 2026-02-01 2026-02-30` does not say which of the two dates is bad. The command printed the same message before this change; for direct callers of `parse_date` it is new. Suggested fix: catch the ValueError and raise one that includes `%r % text`, like the wrong-shape message at line 16.
2. [minor] src/factory_demo/dates.py:18 `parse_date("0000-01-01")` returned (0, 1, 1) before and is now refused; the task names only month and day, and no test or docstring line pins the new limit. Suggested fix: keep it (`days_between` always refused it), say "years 0001 to 9999" in the docstring and add a test.
3. [minor] src/factory_demo/dates.py:6 (older than this change) `\d` also matches non-ASCII digits, so a date in full-width or Arabic-Indic digits is accepted. Suggested fix: use `[0-9]` or `re.ASCII`.
4. [low] tests/test_dates.py:8 The only good dates tested are 15 December and two leap days, so a wrong rule that refused the 31st would still pass the tests. The code itself is right on every such date (see the probe). Suggested fix: add 31 January, 30 April and 31 December to the good-date test.
Tests: pass
Verdict: minors only

Round 1's major does not stand:
- By the severity meanings a major is a real case with a wrong or unsafe result, or a promised rule that can be got round in normal use. Round 1's finding was about the work order's wording, and round 1 itself said the code was not at fault.
- The gap it named is closed: the round 2 brief lists one test per case, and all five were checked on the branch. Each test exists, asserts its case and passes:
  - month 00 and 13 refused: `test_missing_month_refused`
  - day 00, 32, 30 Feb, 31 Apr refused: `test_missing_day_refused`
  - 29 Feb 2024 and 2000 accepted: `test_leap_day_in_leap_year`
  - 29 Feb 2026 and 1900 refused: `test_leap_day_in_common_year_refused`
  - good dates give the same parts: `test_reads_parts` (one date only, see finding 4)

Round 1's three minors still stand as findings 1 to 3 (nothing was built between the rounds). Finding 4 is new.

Checks run:
- The brief's test command word for word does not start: "No module named 'tests'". `-P` keeps the current folder off the import path. This is a fault in the command, not in the branch.
- Same command with `PYTHONPATH=src:.`, on tests.test_dates and tests.test_cli: 11 tests, OK. `Tests: pass` rests on this run.
- The branch's tests/test_dates.py against main's code (935c8e8): 8 subtest failures, in the bad-month, bad-day and common-year leap-day tests. So the new tests do test the fix.
- Probe: every month and day from 00 to 99 in 12 years (1, 4, 100, 400, 1900, 2000, 2023, 2024, 2026, 2100, 2400, 9999), 120,000 texts, against a separately written calendar rule: 0 mismatches.
- Whitespace and newlines around a date are still stripped and accepted, as before; a newline inside the text is refused.
- Callers: `days_between` and `cli.py` only. `days` with a bad date ends in the same traceback and message on main and on the branch.
- Full suite: not run. Kit tests: not run, this repository has none.

Rules: the code change touches only src/factory_demo/dates.py and tests/test_dates.py; the rest of the diff is review and hand-over files. No protected path, secret, client data or hard-coded path. `datetime` was already imported in dates.py. Nothing under factory/hidden/ was opened or run.
