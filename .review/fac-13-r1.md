Round: 1
Findings: 4
Blockers: 0
Majors: 1
1. [major] .handover/fac-13-build.md:12 Round-1 gate (decision 144 (6)): the build brief's "Done when" has no test per edge case; its only test is "the check command passes", and bad month, bad day, leap day and unchanged good dates are not listed with a test. This is a fault in the brief, not in the code. Suggested fix: the orchestrator lists each edge case in "Done when" with its test in tests/test_dates.py.
2. [minor] src/factory_demo/dates.py:18 A date that does not exist raises datetime's own message, without the text passed in, so a `days` call with two dates does not say which one is bad. Suggested fix: catch the ValueError and raise one that includes `%r % text`, like the wrong-shape message.
3. [minor] src/factory_demo/dates.py:18 Year 0000 was accepted by `parse_date` and is now refused; the task asks only about month and day, and no test pins the choice. Suggested fix: keep it (`days_between` already refused it) and say so in the docstring with a test.
4. [minor] src/factory_demo/dates.py:6 (older than this change) `\d` matches non-ASCII digits, so full-width or Arabic-Indic digits are accepted as a date. Suggested fix: use `[0-9]` or `re.ASCII`.
Tests: not run yet
Verdict: fix needed
