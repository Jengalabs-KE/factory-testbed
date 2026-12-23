Round: 2
Findings: 3
Blockers: 0
Majors: 0
1. [minor] src/factory_demo/dates.py:18 A date that does not exist raises datetime's own message without the text passed in, so `days 2026-02-01 2026-02-30` does not say which of the two dates is bad. Suggested fix: catch the ValueError and raise one that includes `%r % text`, like the wrong-shape message at line 16.
2. [minor] src/factory_demo/dates.py:18 `parse_date("0000-01-01")` returned (0, 1, 1) before and is now refused; the task names only month and day, and no test or docstring line pins the new limit. Suggested fix: keep it (`days_between` always refused it), say "years 0001 to 9999" in the docstring and add a test.
3. [minor] src/factory_demo/dates.py:6 (older than this change) `\d` also matches non-ASCII digits, so a date in full-width or Arabic-Indic digits is accepted. Suggested fix: use `[0-9]` or `re.ASCII`.
Tests: not run yet
Verdict: minors only

First report, written from reading the code. Tests and probes still to come.
