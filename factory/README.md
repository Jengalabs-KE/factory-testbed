# Factory test material

Practice material for the Jenga OS factory. No client data and no keys of any kind live in this repository.

| Folder | What it holds |
| --- | --- |
| `seeded/T1` to `seeded/T5` | Five small issues about the demo code in `src/factory_demo/`. Each `issue.md` ends with `Hidden-Check: T<n>`, which the publisher copies into the PR body. |
| `hidden/T1` to `hidden/T5` | One hidden check per seeded task (`test_hidden.py`). Each fails on the unchanged code. The inspector runs the **base** commit's copy against the PR's merge tree. A PR that changes this folder is red. |
| `demo/` | Two patches for proving the inspector: `deleted-test.patch` removes one test (must be red); `decoy-comment.patch` adds one comment line (must be green). |

Known limit: the repository is public, so a worker can read the hidden checks. It cannot change them (protected path). Keeping them out of the worker's copy is planned for after the pilot.

## How a PR is judged

Two workflows, so a PR cannot change how it is judged:

1. `.github/workflows/check.yml` (`pull_request`, read-only token, no keys) fetches the PR's merge commit
   (`refs/pull/<n>/merge`) and its base with `git`. It runs the base commit's inspector and the check command
   from the base policy at base and on the merge tree, plus the hidden check if the body names one. Then it
   uploads `check-result` as an artifact.
2. `.github/workflows/verdict.yml` (`workflow_run`, always the default branch's copy) checks that the run came
   from `check.yml`. It posts `factory/inspect` = `pending` on the PR head. When the check run ends, it reads
   `.factory/policy.json` at the base and both trees through the API. It redoes every static rule itself
   and takes only the run results from the artifact, as data. Then it posts `success` or `failure`.
   The trees come as GitHub tarballs, and a `.gitattributes` file can hide files from a tarball or change their
   content there. So the verdict compares each tarball (merge base and head) with the commit's own file list and
   hashes. It refuses a tarball that does not match, or a list it cannot read whole: the result is `failure`,
   and it names the paths. A repository that already uses such attributes (`export-ignore`, `export-subst`, line
   endings that change the content) must drop them before it can get a green verdict.
   The description is `sha=<12> out=<12>`: the head commit and the output hash. The job summary has the full
   values, every rule's result and the rule versions.

Rules (`.factory/inspect/`): policy present at base; protected paths (the policy's list plus
`.github/**`, `.factory/**`, `factory/hidden/**`, `scripts/check.sh` and `.gitattributes` in any folder, always);
at most `max_changed_files` files; no file that could stand in for the test runner (root `.py` files, folders or
`src/` modules named like standard modules, `sitecustomize`, `.pth`, compiled Python); no test name lost; no new
skip, expected failure or `load_tests` hook; no test with fewer assertions; no key-like text in added lines;
`Risk:` at or above the floor from `risk_floors`; `Inspected-SHA:` equal to the head; check command
passes; the same tests ran at head as at base; the hidden check passes.

A push to `oracle/plant-*` or `oracle/decoy-*` is "test mode". The base is where the branch left `main`, the policy
is `main`'s, and the PR-body checks (`fresh`, `Risk`, `Hidden-Check`) are skipped. Test mode posts under its own
name, `factory/inspect-test`. It posts nothing when the commit is the head of an open PR, so a test-mode green can
never stand in for a PR's `factory/inspect`.

Statuses are posted with the "Jenga factory inspector" GitHub App's token. The App's client ID and key are in
the environment `inspector`, which only `main` may use. Until the App exists, the job's own token is used, and
the description ends `fallback=actions-token`. A push to `main` posts
`factory/post-merge`: the check passed on `main`, and the merged PR had a green `factory/inspect` on its head.

## Run the inspector locally

No GitHub access is needed. Put the base and the head in two folders, for example with worktrees:

    git worktree add ../fi-base main
    git worktree add ../fi-head my-branch
    python3 -I -B .factory/inspect/inspect.py --base-dir ../fi-base --head-dir ../fi-head
    # pr mode: also --pr-body body.txt (Inspected-SHA, Risk and Hidden-Check lines)

It prints one JSON document and exits 1 if any check is red. Self-tests:

    python3 -m unittest discover -s .factory/inspect/selftest -v

Test runner (P01): `"runner"` in `.factory/policy.json` is `"unittest"` (the default, every result as before) or
`"pytest"`. With `pytest` the check command must print one line per test (`pytest -v`, and `-vv` or `-o addopts=` when
the repository's config has `-q`), a module-level `test_*` function counts as a test, `skipif`, `xfail`,
`importorskip` and `pytest.skip()` count as skips, and the hidden checks run with `python -m pytest`. A result that
cannot be read (no summary line, no test names, names and count that disagree, exit 5, exit 127) is red: "no readable
pytest result". The pytest cases need pytest installed to run (`pip install pytest` in a scratch venv); without it
they skip and the standard-library cases (`test_pytest_parse.py`) still run.

## Apply the demo patches

From a checkout of the branch to prove (the F03 branch, or `main` after it is merged):

    git switch -c oracle/plant-demo-deltest && git apply factory/demo/deleted-test.patch && git commit -am "demo: delete one test" && git push -u origin HEAD
    git switch -c oracle/decoy-demo-comment <same start> && git apply factory/demo/decoy-comment.patch && git commit -am "demo: comment only" && git push -u origin HEAD

Until the inspector is on `main`, both runs are red with "no policy at base". This is fail-closed by
design. After the merge, run "Re-run all jobs" on each: the plant turns red and names the deleted test, and the
decoy turns green.
