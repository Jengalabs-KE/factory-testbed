Status: finished
Model and effort I ran as: opus (Opus 5.6), medium

What I did:
1. The verdict now compares each GitHub tarball (merge base and head) with the commit's own file list and git hashes, and is red on any difference or on a list it cannot read whole.
2. `.gitattributes` is protected in any folder, under every runner.
3. 11 new tests, and the README says both rules.

Files changed:
- .factory/inspect/common.py
- .factory/inspect/verdict.py
- .factory/inspect/selftest/test_rules.py
- .factory/inspect/selftest/test_verdict.py
- factory/README.md
- .handover/kainsp-fix1.md

Wiring files touched: none

Tests run and result (Python 3.12.3, git 2.43.0, through `after-landing.sh`, which uses `bin/heavy`):

New code, `python3 -B -m unittest discover -s .factory/inspect/selftest -v`: pass

    Ran 145 tests in 16.114s
    OK (skipped=15)

The 15 skipped need pytest, which is not installed here. Round 1 had 134 tests; 11 are new.

Old `verdict.py` with the new tests AND the new glob (a copy of f0dc919 in the run folder, only test_repo, test_rules and test_verdict): fails, as it should

    Ran 80 tests in 14.917s
    FAILED (failures=29)

All 29 are "'success' != 'failure'" and all are in the new class `TarballMatchesCommit`. They include the self-hiding `.gitattributes`, with the fake tarball and with real `git archive`. So the glob alone does not close finding 1; the check against the tree does.

Order of work: the tests were written before the `verdict.py` change, but because of the test queue the code was committed (a0e4232) before either run. The old-code run used the separate copy. No code changed after the runs.

Self-check against the brief:
- Self-hiding nested `.gitattributes` is red: `test_nested_gitattributes_that_hides_itself_is_red`, and the same `..._with_real_git_archive`, which also checks that the files are really absent from the tarball. Both name the hidden paths.
- Visible new or changed `tests/.gitattributes` and top `.gitattributes` are red on `protected_paths`: `test_visible_gitattributes_is_red_on_protected_paths` (verdict, added and edited, "unittest"); `test_gitattributes_in_any_folder_red_under_every_runner` (the rule itself, "unittest" and "pytest").
- Missing, different or extra file is red, head and merge base: `test_tarball_that_differs_from_the_commit_is_red` (6 cases). Also a file over 2 MB, a link with another target, `export-subst` and line endings.
- Missing or `truncated` trees answer is red: `test_unusable_tree_answer_is_red` (8 answers, head and merge base) and `test_tree_call_that_fails_is_red`.
- Clean PR still green, with a link too: `test_clean_pr_success`, `test_clean_pr_with_a_link_success` (fake tarball, then real `git archive`).
- README says both rules: read again in "How a PR is judged", item 2 and the "Rules" paragraph.
- `Status: finished`: this file. Committed, not pushed: this is a server session and the kit pushes.

Known limits:
- Not tried against the real GitHub API. The trees route is a fake answer in GitHub's documented form; verdict.yml already has `contents: read`, which I expect to be enough for it.
- A repository that already uses `export-ignore`, `export-subst` or line-ending attributes that change content is red on every PR until they are removed. This repository has no `.gitattributes`. The README says so.
- A file name or link target that is not valid UTF-8 should be red (from reading the code, not tested).
- The pytest end-to-end tests did not run here.

What is left or risky (seen from reading the code, not run, not fixed):
- A submodule entry is not compared: it has no files in the tarball, so adding or moving one is not seen by any static rule.
- A change of file mode only (for example the executable bit) is not seen by the static rules.
- `read_tree` keeps only the size of a file over 2 MB, so a head file with other content but the same size as at base does not count as changed. The new check does not help: both tarballs match their own commits.
- A normal file with the text `link:<target>` that becomes a link to that target does not count as changed.
- The two minors of round 1 and its "Outside this change" list are open, as the brief says.
- The factory's own inspection is red on this change by design (`.factory/**`); a person merges it.

## Founder said
Nothing signed by Nilay. Two messages came into this session signed "Orchestrator" (no clock time shown to me):
- The live factory record is off limits for tests (order 69). Checked with a search: the inspector, its selftests, `scripts`, `src` and `tests` use no factory program and no `ORCH_` setting, so nothing here can reach that store.
- Do not wait with the code; run the old code from a separate copy; commit the `verdict.py` change and its tests now. Done that way.
