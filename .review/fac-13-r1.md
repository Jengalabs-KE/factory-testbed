Round: 1
Findings: 4
Blockers: 0
Majors: 1
1. [major] .handover/fac-13-build.md:12 Round-1 gate (decision 144 (6)): the build brief's "Done when" has no test per edge case; its only test is "the check command passes", and bad month, bad day, leap day and unchanged good dates are not listed with a test. This is a fault in the brief, not in the code. Suggested fix: the orchestrator lists each edge case in "Done when" with its test in tests/test_dates.py (the tests already exist, so no code change).
2. [minor] src/factory_demo/dates.py:18 A date that does not exist raises datetime's own message ("day is out of range for month", "month must be in 1..12") without the text passed in, so `days 2026-02-01 2026-02-30` does not say which date is bad. Suggested fix: catch the ValueError and raise one that includes `%r % text`, like the wrong-shape message.
3. [minor] src/factory_demo/dates.py:18 `parse_date("0000-01-01")` returned (0, 1, 1) before and now raises "year 0 is out of range"; the task asks only about month and day, the builder names it as a known limit, and no test pins it. Suggested fix: keep it (`days_between` already refused it), say so in the docstring and add a test.
4. [minor] src/factory_demo/dates.py:6 (older than this change) `\d` matches non-ASCII digits, so full-width or Arabic-Indic digits are accepted as a date. Suggested fix: use `[0-9]` or `re.ASCII`.
Tests: pass
Verdict: fix needed

Notes (not findings):
- The code does what the task asks. No bad month or day got through in the probe; 2400-02-29 is accepted, 1900-02-29 and 2100-02-29 are refused. `datetime` was already imported in dates.py.
- Finding 1 alone causes "fix needed". Without it the verdict would be "minors only".
- Targeted tests on the branch: tests.test_dates and tests.test_cli, 11 run, OK. The full suite was not run.
- The new tests with main's dates.py (935c8e8): 8 tests run, 8 subtest failures, all in the bad-month, bad-day and common-year leap-day tests. So they test the fix.
- Surrounding whitespace and newlines are still stripped and accepted, as before; a newline inside the text is refused.
- A bad date on the command line still ends in a traceback (cli.py:34), as it did before this change.
- Round-1 gate, other two items: present. The builder's hand-over shows the check command's output (22 tests, which matches the count of test methods in tests/) and a self-check with known limits.
- Rules: the diff touches only dates.py, test_dates.py and the build hand-over; no protected path, secret or hard-coded path; main is at 935c8e8. Nothing under factory/hidden was opened or run.
