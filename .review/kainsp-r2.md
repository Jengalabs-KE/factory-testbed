Round: 2
Findings: 3
Blockers: 0
Majors: 0
1. [minor] .factory/inspect/common.py:13 `protected_paths` is still version "1" (round 1, finding 2, not fixed). The rule now differs from `main` in two ways: the two pytest names and `.gitattributes` in any folder. Input: a change that adds only `tests/.gitattributes` is green before and red after, and both reports say version "1". Smallest fix: "2".
2. [minor] .factory/inspect/common.py:64 A folder name with a line break is not matched by `**/` (round 1, finding 3, not fixed). Input: add `docs/a<line break>b/pytest.toml` under "pytest": check green, verdict success. No effect on the tests found. If a `.gitattributes` in that folder hides it, the verdict is now red. Smallest fix: compile with `re.DOTALL`.
3. [low] .factory/inspect/verdict.py:232 A submodule entry is skipped, so no rule sees it. Input: add a submodule entry at `.github/x`: check green, verdict success. The same on the old code. It brings no files (`check.yml` does not fetch submodules), so I found no harm. The new file list now holds this information. Smallest fix: red when the submodule entries of merge base and head differ.
Tests: pass
Verdict: minors only

Reviewed: `oracle/kainsp` at `54353c4` against `935c8e8` and today's `origin/main` `8a5d679`.
Reviewer: Opus 5.6, effort high, run kainsp-rev2-a1, 23 Dec 2026. Fresh session, did not write this code.

## Round 1's major: fixed
Real `git archive` tarballs and real `git ls-tree` lists, real pytest 9.2.0, a planted fault in `src/calc.py`, and a plugin that passes every test. In all five cases pytest ended with exit 0.

| Input | Old verdict | New verdict |
| --- | --- | --- |
| round 1 input: `tests/.gitattributes` hides itself, `tests/pytest.toml` and the plugin | success | failure |
| the same with `tests/.pytest.toml` | success | failure |
| own 1: the hiding rule is already on `main`, the change adds only `pytest.toml` and the plugin | success | failure |
| own 2: `.gitattributes` hides the others but stays visible | success | failure |
| round 1 input in test mode (plant branch) | success | failure |

The new verdict is red on `protected_paths` and names the missing files. In own 1 the merge base alone is enough to refuse it.
The wider form that round 1 did not try, under "unittest", is closed too. A hidden file with a key and a hidden `src/sitecustomize.py`: success before, failure now.

## Did the fix break something
No.
- Content changes (`export-subst`, `working-tree-encoding`), a `.gitattributes` that is a link, and a deleted nested `.gitattributes`: success before, failure now.
- 14 clean changes stay green: accents, quotes, emoji and line breaks in names; a path over 255 characters; empty, binary and 3 MB files; links with long, broken or accented targets; stored Windows line endings; a submodule on `main`; a usual `.gitattributes` on `main` (`text=auto`, `binary`, `eol=lf`, a filter); test mode.
- GitHub's real answers, which the builder had not tried. The fix's own functions, read-only and without a login: this repository at `8a5d679` and `54353c4` matches, a small public repository matches, and one that uses `export-ignore` is refused with the right names. With the job's own token it is not tried; the tarball call already needs the same `contents: read`.
- A repository whose `main` uses `export-ignore` gets failure on every change, also on the one that removes it. A person must merge that one. The README says such attributes must go first. This repository has none.

## Tests (Python 3.12.3)
- Branch, selftest without pytest: 145 OK, 15 skipped. With pytest 9.2.0: 145 OK, none skipped.
- New tests on the round 1 code: 31 failures in `test_verdict` and 4 in `test_rules`, all in the new tests (not counting the 3 in `test_rules` that `main` also has, see below). So they test the change.
- Merged with today's `main`: 141 pass, 4 fail. **The same 4 fail on plain `main`**, so this change does not cause them: `test_hidden_checks_fail_on_unchanged_repo`, `test_hidden_check_green_with_fix`, `test_hidden_check_read_from_base`, `test_hidden_check_red_on_unchanged_code`. They need the seeded T1 fault, which the rehearsal fixed on `main` (commit `2c96a40`). `scripts/check.sh` does not run them. Whoever lands this should expect them; put the T1 fault back after the rehearsal, or give these tests their own sample.

## Merge
Clean with `origin/main` at `8a5d679` (`git merge-tree`, no conflict). `main` changed only `src/` and `tests/`. The factory's own verdict on this change will be red by design (`.factory/**`), so a person merges it.

## Outside this change
Not counted. Old behaviour, each run on the new code: check green, verdict success.
- A file over 2 MB that changes but keeps its size is not seen as changed, also in a protected folder (common.py:111).
- A change of only the executable bit of a protected file is not seen.
- A file with the text `link:x` that becomes a link to `x` is not seen as changed.
- Round 1's list (`**/.pytest.ini`, `X.DIST-INFO`, a linked `.dist-info`, `.egg`, `src/pytest/`) is still open. Close it before a pytest repository depends on this inspector.
