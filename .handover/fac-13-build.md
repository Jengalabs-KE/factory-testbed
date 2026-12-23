Status: finished
Task: fac-13
Attempt: 1
Model and effort I ran as: Sonnet, high
What I did: `parse_date` now raises ValueError for a month or day that does not exist (leap years included)
by building a `datetime.date` from the parts; good dates still return `(year, month, day)`. Added four tests.
Files changed: src/factory_demo/dates.py, tests/test_dates.py, .handover/fac-13-build.md
Tests run and result: `timeout 900 ./scripts/check.sh`: pass
    Ran 22 tests in 0.003s
    OK
  Kit tests: not run. This repository has no kit tests, so os-core was not attached and there is no os-core commit to record.
Self-check against the brief:
  - Change made inside the listed files, with tests: only the two source/test files above and this hand-over
    changed; the check command passes, including the new tests for bad month, bad day and leap days.
  - Hand-over names Task fac-13 and Attempt 1, says finished, and is pushed: see the lines above; this file is
    committed and pushed as the last step.
Known limits: year 0000 is now refused too (`datetime.date` starts at year 1); `days_between` already refused it.
What is left or risky: nothing. The delivered context said to open a pull request; the brief says never to, so none was opened.

## Founder said
nothing
