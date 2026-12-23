Status: finished
Run: kainsp-p1-a1, branch `oracle/kainsp-p1-a1`, 23 Dec 2026. Committed, not pushed.
Model and effort I ran as: Opus 5.6 (claude-opus-5-6), effort medium as set by the brief.

**Landing: a person must merge this.** It changes `.factory/**`, a protected path, so the inspector is red on it by design. It lands after the 24 Dec rehearsal.

## What was wrong
pytest 9 reads `pytest.toml` and `.pytest.toml` before every other settings file. `PYTEST_PROTECTED` in `.factory/inspect/common.py` did not name them, so with the runner "pytest" a change could add one, load a small plugin that reports every test as passed, and get a green `protected_paths`.

## What changed
- `.factory/inspect/common.py`: `**/pytest.toml` and `**/.pytest.toml` added to `PYTEST_PROTECTED`. `**/` also matches the top folder, so one entry per name is enough. Nothing else changed in the inspector.
- `selftest/test_pytest_parse.py`: a new test, `test_pytest_toml_files_are_protected_only_under_pytest`. 12 cases: both names; top, `tests/` and `tests/deep/er/`; added and edited. Each must be red with "pytest" and green with "unittest". It needs no pytest, so it also runs in this repository's own check set-up.
- `selftest/test_pytest_e2e.py`: four more paths in `test_a_pytest_config_or_conftest_change_is_red` (whole inspector; runs only where pytest is installed).
- Rule version not raised: `protected_paths` stays "1". The only text on versions is the comment above `RULE_VERSIONS`; it does not say when to raise one, and P01 added this whole list without raising it. So a summary's version number does not show whether a verdict was made before or after this fix; the commit does.

## Tests
Before the fix, `test_pytest_parse.py` with the new test:

    FAIL: test_pytest_toml_files_are_protected_only_under_pytest (...) (path='pytest.toml', how='added')
    AssertionError: 'green' != 'red'
    Ran 43 tests in 0.077s
    FAILED (failures=12)

After the fix, the inspector's selftest folder:

    python3 without pytest:      Ran 134 tests in 7.102s   OK (skipped=15)
    python3.12 + pytest 9.2.0:   Ran 134 tests in 27.937s  OK

The 15 skipped are the cases that need pytest; they ran and passed in the second run. The four end-to-end paths were not run on the old code; the 12 cases above are the before-and-after proof. No other suite was run (order 33).

## Other gaps found, not fixed here
The server has no pytest installed, so I unpacked 9.2.0 (the version in the plan) from PyPI into the run folder and read its own list, `CONFIG_LOADERS_BY_NAME` in `_pytest/config/findpaths.py`: pytest.toml, .pytest.toml, pytest.ini, .pytest.ini, pyproject.toml, tox.ini, setup.cfg. All seven are now protected at the top; one is not in subfolders (gap 1).

Each gap was tried with real pytest, a failing test and a plugin that hides the failure. In each, pytest passed and `protected_paths` stayed green. Only that rule was tried, not the inspector's full verdict.

1. **`.pytest.ini` in a subfolder.** The list has `.pytest.ini` but not `**/.pytest.ini`. pytest reads it when the check command names that folder (`pytest tests`); plain `pytest` from the top did not read it.
2. **`X.DIST-INFO/entry_points.txt` in upper case.** Python ignores the case of `.dist-info`; the list does not. By the same Python code `.egg-info` is affected too (read, not tried).
3. **A `x.dist-info` that is a link to a folder.** The inspector sees the link as one path, `src/x.dist-info`, and the list matches only the `entry_points.txt` inside it.
4. **`x.egg/EGG-INFO/entry_points.txt`.** Works only if the `.egg` folder itself is on the import path, so it is the least likely.

Gaps 2 and 3 work whenever the folder is on the import path, as `src` is in `scripts/check.sh`. Suggested fix, as its own part: add `**/.pytest.ini`, match the metadata folders without regard to case, and protect the folder names themselves as well as the file inside.

Already known, still open (plan section 7, item 1): the inspector does not refuse a new `pytest/` folder.

## What is left
- A person merges this after the rehearsal.
- A decision on the four gaps above.
- Nothing pushed; no pull request, workflow or status. This repository's own policy uses "unittest", so its verdicts do not change.

## Founder said
Nothing so far.
