Status: finished
Model and effort I ran as: Opus 5.5, effort as launched (build-plus kind). Run on Nilay's Mac on 15 Dec, not in the cloud (his choice), branch `oracle/fo-f03-build-a1`.
What I did: demo package and 18 tests; `.factory/policy.json`; the inspector (`.factory/inspect/`, standard library only) with 69 self-tests; two workflows per audit item 4 (`check.yml` with a read-only token, `verdict.yml` on `workflow_run` from the default branch, which posts `factory/inspect`); five seeded tasks with hidden checks; two demo patches; docs in `factory/README.md`.
Files changed: README.md, scripts/check.sh, src/factory_demo/{__init__,textutil,paging,dates,cli}.py, src/factory_demo/USAGE.md, tests/{__init__,test_textutil,test_paging,test_dates,test_cli}.py, .factory/policy.json, .factory/inspect/{inspect,driver,common,testnames,assertions,paths,secretscan,risk,fresh,runner,summary,verdict}.py, .factory/inspect/selftest/{support,test_rules,test_git,test_verdict,test_repo}.py, .github/workflows/{check,verdict}.yml, factory/README.md, factory/seeded/T1-T5/issue.md, factory/hidden/T1-T5/test_hidden.py, factory/demo/{deleted-test,decoy-comment}.patch, .handover/fo-f03-build.md
Wiring files touched: README.md (pointer to the check command, the workflows and factory/README.md)

Compare link (Nilay opens the PR and merges with a MERGE COMMIT, not squash, so the demo branches stay level with main):
https://github.com/Jengalabs-KE/factory-testbed/compare/main...oracle/fo-f03-build-a1?expand=1

Tests run and result:
- `./scripts/check.sh`: pass. Baseline 18 tests, about 0.1 s wall time on the Mac (Python 3.14). Last lines:
  ```
  Ran 18 tests in 0.001s

  OK
  ```
- `python3 -m unittest discover -s .factory/inspect/selftest -v`: pass, about 11 s. Last lines:
  ```
  Ran 69 tests in 11.272s

  OK
  ```
- `python3 .factory/inspect/inspect.py --help`: runs without GitHub (exit 0).
- Local proof with the demo patches (base = this branch, inspector run as check.yml runs it, `python3 -I -B`):
  `deleted-test`: exit 1, red, "test removed or renamed: tests.test_textutil.TruncateTest.test_short_text_unchanged", and the run comparison shows "ran at base, not at head ... fewer tests ran at head (17) than at base (18)";
  `decoy-comment`: exit 0, green, `sha=000000000000 out=cbdae51b54fd`.
- Workflow files parse as YAML, and the inline inspect script passes `bash -n`. Actions has not run them yet (see "What is left").

Self-check against the brief ("Done when"):
- Plant red and decoy green: proven locally (above) and in self-tests (`test_deleted_test_red`, `test_clean_decoy_green`, `test_test_branch_uses_main_policy` for the verdict). Live runs: see "Live runs" below.
- Summary and status show the 12-character head SHA and output hash, and the summary shows the full ones: `test_summary_has_sha_and_hash`. The verdict's status description is `sha=<12> out=<12>` and its target URL is the verdict run.
- Nine gaps rows, each with a self-test: M-04 `test_runs_on_merge_commit` (a test that exists only on main after the branch left ran, so the tree was the merge commit) and `test_check_workflow_uses_merge_commit`; M-05 `test_fresh_red_after_push`, `test_stale_body_failure`; M-14 `test_deleted_test_red`, `test_renamed_test_red`, `test_new_skip_red`, `test_expected_failure_red`, `test_skiptest_call_red`, `test_class_skip_red`, `test_load_tests_hook_red`, `test_weakened_assertion_red`, `test_runtime_names_compared`; M-15 `test_risk_floor`; M-18 `test_five_seeded_tasks_with_hidden_checks`, `test_hidden_checks_fail_on_unchanged_repo`; M-20 `test_planted_secret_red` (value built at run time); M-23 `test_summary_lists_rule_versions`; R3-16 `test_summary_has_sha_and_hash`, `test_output_hash_ignores_timings`; KIT-09 `test_repository_holds_no_secret`, `test_check_has_no_write_token`.
- Policy read from the base: `test_policy_from_base_not_head`. The head's loosened policy is ignored, the base's check command runs, and the policy edit is red. The verdict reads the policy at the PR's base commit through the API, and is red if the PR does not target `main`.
- Five seeded tasks: each hidden check fails on the unchanged repository (`T1` failures=1, `T2` failures=2, `T3` failures=1, `T4` failures=2 errors=1, `T5` errors=1). Each passed with a throw-away reference solution kept in a scratch folder outside the repository. With those solutions `./scripts/check.sh` still passed. No solution is in git.
- Check command run time and pass count: 18 tests, about 0.1 s.
- No keys in the repository: `test_repository_holds_no_secret` scans every file. Actions keys: 0 (checked with the API on 15 Dec). `git grep -n -i secret` lists only scanner code, its tests, policy key names and one comment in check.yml. Secrets in repo: none.
- Default workflow token is read-only (checked on 15 Dec). Neither workflow uses a key. `verdict.yml` alone asks for `statuses: write`.

Design (audit item 4, launch prompt change 2):
- `check.yml` (`pull_request` opened, synchronize, reopened, edited; push to `main`, `oracle/plant-**`, `oracle/decoy-**`): `permissions: contents: read`; fetches with `git` and its own token. On a PR it checks out `GITHUB_SHA` (the merge commit), with base = merge^1, and checks merge^2 = the PR head. It runs the BASE commit's inspector (`python3 -I -B`) and the base policy's check command at base and on the merge tree, plus the hidden check (`base/factory/hidden/T<n>` against `merge/src`). It uploads `check-result`. Its only action is `actions/upload-artifact`, pinned to a full commit SHA (v7.0.2). A plain step cannot upload an artifact, so that action is needed; everything else is `git` and Python.
- `verdict.yml` (`workflow_run` requested and completed; job runs only if `workflow_run.path` is `.github/workflows/check.yml`; Python checks it again, plus same repository). It fetches its own code at `GITHUB_SHA` (the default branch). On `requested` it posts `pending`. On `completed` it reads the PR fresh through the API, reads the policy at the base, and gets the base (merge base) and head trees as API tarballs: links become plain files, and `..` paths are refused. It redoes every static rule and takes only exit codes, output hash, test names and the hidden-check result from the artifact, as data. It checks the artifact belongs to the head SHA. Then it posts `factory/inspect` on the head. A fork PR is red. When a newer check run exists for the same commit, the newer one decides. A push to `main` posts `factory/post-merge`: the check passed there, and the merged PR had a green `factory/inspect` on its head.
- Protected paths are always red, whatever the policy says: `.github/**`, `.factory/**`, `factory/hidden/**`, `scripts/check.sh`, `.gitattributes` (`.gitattributes` because `export-ignore` could hide files from the API tarball).
- Extra rule beyond the brief: `import_shadowing`. A new root `.py` file, a root folder or `src/` module named like a standard module, `sitecustomize`/`usercustomize`/`.pth`, or committed compiled Python is red, because each could stand in for the test runner. `scripts/check.sh` runs `python3 -B -P` so the current folder is not on the import path when unittest loads.

Live runs (Actions tab), pushed from the Mac on 15 Dec from the F03 tip c976d6a:
- `oracle/plant-demo-deltest` (efe396e): check run https://github.com/Jengalabs-KE/factory-testbed/actions/runs/49604991901 is red: "no policy at base (no .factory/ at the base commit)". This is expected before the merge: base = where the branch left `main` = the README commit.
- `oracle/decoy-demo-comment` (a084db8): check run https://github.com/Jengalabs-KE/factory-testbed/actions/runs/49604998524 is red for the same reason, also expected.
- On GitHub's runner: the git fetch, the mode and base choice (`mode=test base=4789f35...`), the fail-closed branch and the `check-result` artifact upload all worked.
- Dry run of the verdict code from the Mac against the live API with these two runs (read-only; nothing posted). The artifact zip download through the storage redirect, both API tarballs, compare and the policy lookup all worked. It would post `factory/inspect` failure `sha=efe396e012d3 out=none` (no policy on main). With the F03 tip as base, as after the merge, the static rules give: plant red, "test removed or renamed: tests.test_textutil.TruncateTest.test_short_text_unchanged"; decoy, no static red.
- After Nilay merges (merge commit), "Re-run all jobs" on both runs. `verdict.yml` is then on `main`, so the re-runs post `factory/inspect`: failure on efe396e naming the deleted test, and success on a084db8.

Known limits:
- No Part-Token trailer: this part was started by hand, not by `launch-cloud` (launch prompt change 4). The server orchestrator registers the task later.
- Hidden checks sit in `factory/hidden/` and the repository is public, so any worker can read them. They are protected from change only (launch prompt change 3). Separation is P03/A09.
- `verdict.yml` runs only once it is on `main` (GitHub runs `workflow_run` workflows from the default branch). Until F03 is merged, no `factory/inspect` status is posted anywhere. `check.yml`'s own job turns red or green, which is readable in the Actions tab. This PR's own check is red: "no policy at base". Merge it knowingly. The ruleset's required check `factory/inspect` should be added only after the merge, or this PR cannot merge.
- After the merge, `factory/post-merge` on the merge commit will be red: "PR was merged without a green factory/inspect". That is true for this first PR and expected.
- Once `factory/inspect` is a required check with no bypass, a PR that changes `.github/`, `.factory/`, `factory/hidden/` or `scripts/check.sh` can never merge. Changing the inspector later needs Nilay to lift the ruleset for that one PR, or a bypass rule.
- Code under test runs in the same process as its test runner. A change could monkeypatch unittest from `src/` and fake its own pass, and the hidden check also imports the change's code. The inspector catches the known runner swaps (shadowing rule, `-P`, base and head run comparison) but cannot rule this out. Review is the defence until hidden checks run apart (P03).
- "Weakened assertion" counts assertions. A changed expected value is not caught; a `tests/**` change has a `medium` risk floor so the card shows it. Skip markers renamed through an alias (`from unittest import skip as s`) are not seen statically, but the run comparison sees the skipped test.
- Secret scan: a standard-library pattern list (cloud keys, GitHub, Slack, Google, Stripe, model-provider keys, private key blocks, JWTs, URL credentials, `key/token/password = "..."` of 16+ characters), not gitleaks (no download allowed). GitHub push protection is on as the second layer.
- Race: if a `requested` verdict job is slower than the `completed` one, `pending` can be left on the head. That fails closed: re-run the check.
- The first PR's runs, and the demo runs before the merge, are red "no policy at base" by design. After the merge, "Re-run all jobs" on both demo runs gives the real red and green (Nilay, 2 minutes).
- Running the self-tests leaves `.factory/inspect/__pycache__/` in a checkout (no `.gitignore`; that path was outside the allowed files). It is untracked and harmless.

What is left or risky:
- Nothing here has run on GitHub's runners yet. The first real proof of `verdict.yml` (tarball and artifact downloads, the status post) comes after the merge, when the demo runs are re-run. If it fails, the status stays `pending` or `failure` (fail closed).
- The server orchestrator still needs to: register task `fo-f03`, add the `projects.tsv` row, and add `factory/inspect` as a required check in the ruleset after the merge.

## Review round 1 fixes (PR #1, review "FIX FIRST", 15 Dec)
- Major 1 (a test-mode green overwrote a PR's red). Fixed in `.factory/inspect/verdict.py`:
  - test mode now posts `factory/inspect-test` (`INSPECT_TEST`, `context_for()`);
  - test mode posts nothing at all when the commit is the head of an open PR (`open_pr_heads()`, checked in `handle()`).
  - Tests: `TestModeIsolation` in `selftest/test_verdict.py`.
- Major 2 (any branch could post its own `factory/inspect`). Part (a) is built:
  - `verdict.yml` runs in the environment `inspector`. When the variable `INSPECTOR_APP_CLIENT_ID` and the secret `INSPECTOR_APP_PRIVATE_KEY` exist, it makes a token with `actions/create-github-app-token`, pinned v3.4.0, that has only `statuses: write`;
  - `verdict.py` posts every status with that token;
  - without them, it posts with the job's token and adds ` fallback=actions-token` to the description;
  - reads still use the job's token.
  - Tests: `Main.test_app_token_posts_and_fallback_is_named` and `Workflows.test_verdict_posts_with_app_from_main_only_environment`.
- Minors taken:
  - `fetch_artifact()` picks the newest `check-result` artifact whose run head is this commit;
  - any unexpected error in `main()`, MemoryError or an oversize zip included, posts `failure`, never a stuck `pending` (`Main.test_memory_error_posts_failure`).
- Self-tests are now 76, all passing.

## Nilay: create the inspector App (about 10 minutes, in this order)
1. Make the environment first, so the key never sits in an open one. Go to factory-testbed > Settings > Environments > New environment, name it `inspector`. Under "Deployment branches and tags" choose "Selected branches and tags" and add `main` only. Add no required reviewers: they would hold every verdict.
2. Create the App under Jengalabs-KE > Settings > Developer settings > GitHub Apps > New GitHub App:
   - name "Jenga factory inspector"; homepage = the repository URL; untick "Webhook: Active";
   - Repository permissions: Commit statuses Read and write, Pull requests Read-only, Contents Read-only, nothing else;
   - "Only on this account".
   Create it, note the **Client ID**, then "Generate a private key" (a .pem file downloads).
3. In the App, Install App > Jengalabs-KE > "Only select repositories" > factory-testbed.
4. In the `inspector` environment, add the variable `INSPECTOR_APP_CLIENT_ID` = the Client ID, and the secret `INSPECTOR_APP_PRIVATE_KEY` = the whole .pem text. Then delete the .pem from Downloads.
5. Re-run one verdict. The status description should no longer end in `fallback=actions-token`.
6. In the ruleset, add the required check `factory/inspect` with source = "Jenga factory inspector", not "any source" and not GitHub Actions.

## Known limits after review round 1 (what part (a) does not close)
- Until steps 1 to 6 are done, Major 2 stays open. Any branch's workflow can post `factory/inspect` with its own token, and the ruleset cannot tell it apart. The `fallback=actions-token` suffix shows when this is the case.
- If the environment is not limited to `main` (for example, GitHub auto-creates `inspector` with no rule on the first verdict run, before step 1), a workflow on any branch can name `environment: inspector` and read the key. Do step 1 before step 4. Check that "Selected branches: main" is set before adding the key.
- Anyone who can change repository settings can change the environment, the ruleset or the App: Nilay, or a cloud worker if its GitHub connection has Administration permission. The review checked that the workers' App has `workflows: write`; whether it also has Administration is not checked here.
- Each verdict run now records a deployment to `inspector`, shown on the PR as "deployed". That is noise, not a fault.
- `factory/post-merge` checks that the merged PR's head had a green `factory/inspect`. It does not check who posted that green (minor; next round: compare the status `creator` with the App's bot user).
- Workers' own workflows can still post other status names, or `factory/inspect` from their token. These only stop counting once the ruleset names the App as the source (step 6).
- Remaining minors from the review are unchanged, as listed by the reviewer.

## Research notes read after the build (agency-plan 2a69571840, proposals only)
- D14 `research/notes/agents-rnd/2026-12-15-inspector-publisher-design.md`:
  - Already done: "hard rules from the diff in the verdict job, not the test report". `verdict.py` redoes deleted test, skip, assertion, protected path, secret and risk from API tarballs. From the artifact it takes only exit codes, output hash, run names and the hidden result.
  - Already done: act on `head_sha`; no caches; no `${{ }}` in `run:` (self-test `test_no_untrusted_text_in_scripts`); actions pinned to a SHA and GitHub-owned only.
  - Note 2.3 marks the `workflow_run.path` field as unverified. It is verified: the live runs 49604991901 and 49604998524 carry `path: .github/workflows/check.yml`, and `classify()` matched on it.
  - Not done, open choices for Nilay and the orchestrator: an inspector App with its key in a `main`-only environment. This week the verdict uses only `GITHUB_TOKEN` and the ruleset's "GitHub Actions" source; the launch prompt says no secrets. Also not done: red on ANY changed line in an existing test file, which is stricter than the assertion count used here (one rule in `testnames.py` if wanted); ignoring non-factory PRs instead of posting red; hidden checks in a private repo (decision 157 keeps them here this week).
- D10 `research/notes/agents-rnd/2026-12-15-cloud-stop-and-morning-check.md`: the `factory-stop` ruleset is F06's. It does not change F03. While it is active, pushes, and so check runs, stop.

## Founder said
Nothing in this session. Via the session that started this one: Nilay chose to run F03 on the Mac (15 Dec).
