# Review: kainsp, round 1

Reviewed: `oracle/kainsp` at `14f889bb7026e8415a986b702c3576ca318d5033` against `main` at `935c8e8a51437bfb577d8e69a4ce30121e3732f4`.
Reviewer: Opus 5.6, effort high, run kainsp-rev1-a1, 23 Dec 2026. Fresh session, did not write this code.

Round: 1
Findings: 3
Blockers: 0
Majors: 1
1. [major] .factory/inspect/common.py:33 A `pytest.toml` or `.pytest.toml` in a subfolder can still end GREEN in the verdict, which posts the required status. `verdict.py:261-262` builds its trees from GitHub API tarballs, and those leave out files marked `export-ignore`. `HARD_PROTECTED` covers only the top `.gitattributes`, so a change can add `tests/.gitattributes` that hides both `tests/pytest.toml` and itself. Tried with a planted fault and a hiding plugin: pytest exit 0, `check.yml`'s own inspection red on `protected_paths`, verdict green with no red rule. Suggested fix: add `**/.gitattributes` to `HARD_PROTECTED` (it also matches the top folder), with a test. Old hole, not made by this change; see "About finding 1".
2. [minor] .factory/inspect/common.py:13 `protected_paths` stays "1" although the rule now gives a different answer for the same change. The comment above `RULE_VERSIONS` says the number is there "so a verdict can be tied to the rules that made it"; with "1" before and after, it cannot do that. Suggested fix: raise it to "2". No selftest pins the number.
3. [minor] .factory/inspect/common.py:63 `**/` becomes `(?:.*/)?`, and `.` does not match a line break, so `a<line break>b/pytest.toml` is green although the goal says "any folder". Same for every other `**/` entry; old behaviour. pytest reads such a file only if the check command names that folder, so I found no way to use it. Suggested fix: compile with `re.DOTALL`.
Tests: pass
Verdict: fix needed

## About finding 1
- The change itself is correct. This finding is counted because the brief says to count any `pytest.toml` or `.pytest.toml` case, even one the change did not add.
- It needs a crafted change, so "minor, a forged input" could be argued. I set major because the promised rule fails at the merge control itself, with one extra file and no special access, and the result is a broken change with a green required status.
- It is wider than these two names: a nested `.gitattributes` hides any new file in its folder from every static rule in the verdict (protected paths, secrets, size). It does not work for a file in the top folder, because the top `.gitattributes` is protected.
- F03 knew the risk and protected the top file for this reason (`.handover/fo-f03-build.md:42`); the nested case was missed.
- What was proven: the full run used `git archive` output passed to the real `extract_tarball` and `driver.inspect`. That GitHub's API tarball obeys a nested `.gitattributes` was checked separately, read-only, on a public repository (`laravel/framework` v11.0.0): 33 files marked only by nested files are in the commit and none is in the tarball. No attack was run on GitHub in this repository.
- This repository's policy uses "unittest", so the pytest form does not affect the 24 Dec rehearsal. The wider form (hiding other files) does not depend on the runner; I did not try it.

## Was round 1 earned
Yes.
- The build brief has "Done when", and its step 1 names a test per case (both names, top and subfolder, added and edited).
- The builder ran the inspector's selftest and pasted the lines, before and after. The repository has no typecheck or lint.
- There is no section headed "self-check", but the hand-over answers each step of the brief and states its limits (four paths not run on the old code; gaps tried on one rule only). I count that as present.

## What was checked
Tests, Python 3.12:

    without pytest:      Ran 134 tests in 8.082s    OK (skipped=15)
    with pytest 9.2.0:   Ran 134 tests in 29.187s   OK (none skipped)

pytest 9.2.0 came from PyPI with its sha256 checked, in a virtual environment outside the repository. The four new end-to-end paths did run there.

New tests on the old code (the old `common.py`, same git hash as on `main`): 16 failures, all "green != red": the 12 the builder reported and the 4 end-to-end paths the builder had not run. So all of them test the change.

Planted fault plus a plugin that passes every test, real pytest, whole inspector, then the verdict's tarball route:

| Case | Old code | New code |
| --- | --- | --- |
| add either name, top or `tests/` (4 cases) | green | red |
| edit `pytest.toml`, edit `tests/.pytest.toml` | green | red |
| rename another file to `pytest.toml` | green | red |
| a link named `pytest.toml` or `tests/.pytest.toml` | green | red |
| delete, or rename away | red (tests fail) | red (also `protected_paths`) |
| link to a folder that holds a `pytest.toml` | red (tests fail) | red (also `protected_paths`) |
| `tests/pytest.toml` hidden by `tests/.gitattributes` | green | check red, **verdict green** (finding 1) |

- Runner: "pytest" red for both names. "unittest" and no runner: nothing changes. An unknown runner or no policy: `protected_paths` is green for these names, but the `policy` rule is red, so the whole verdict is red.
- Near names (`xpytest.toml`, `pytest.toml.bak`, `Pytest.toml`, a folder called `pytest.toml`) stay green, which is right: pytest on Linux does not read them.
- `PYTEST_PROTECTED` against `CONFIG_LOADERS_BY_NAME`: pytest.toml, .pytest.toml, pytest.ini, .pytest.ini, pyproject.toml, tox.ini, setup.cfg. All seven are protected at the top; only `.pytest.ini` is not in subfolders.
- Plugin entry points: pytest loads the group `pytest11` from installed package metadata; the list covers it except for the gaps below.
- Nothing extra in the change: one line of code, two test edits, one hand-over. No secret, client data, hard-coded path or AI credit in code or commit messages.

## Outside this change
Not counted in Findings. All were there before. Each was tried end to end with a planted fault; "green" means both the check and the verdict.

1. `.pytest.ini` in a subfolder: real, green with `pytest tests`. Bad (major in my view): same hole as this task, one more name. Fix: `**/.pytest.ini`.
2. Upper-case `X.DIST-INFO/entry_points.txt` in `src`: real, green. Bad (major): works with a `check.sh` that puts `src` on the path. `X.EGG-INFO` is real too; the builder had only read it, I ran it.
3. A `.dist-info` that is a link to a folder: real, green. Bad (major), same reach as 2.
4. `x.egg/EGG-INFO/entry_points.txt`: real only when the `.egg` folder itself is on the import path (green then; red when only `src` is). Minor.
5. Open item, a new `pytest/` folder: real. At the top it is green when the check command has no `-P`, and red with `-P`. **`src/pytest/` is green even with `-P`** when `src` is on `PYTHONPATH`, as in this repository's `check.sh`; that is worse than the item says. Bad (major): it replaces the whole test runner. Fix: count `pytest`, `_pytest` and `pluggy` as runner names in `check_shadowing`.

Items 1, 2, 3 and 5 and finding 1 give the same result for the same effort, so closing only one leaves the others open. One follow-up part for all of them, before a pytest repository depends on this inspector, would be sensible.
