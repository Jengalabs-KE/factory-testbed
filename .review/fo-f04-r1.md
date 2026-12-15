# Security review: fo-f04 (F04 planted-failure set), round 1

Repo: Jengalabs-KE/factory-testbed. Branch under review: `claude/fo-f04-build-a1` at 493a7613d, against `main`
4437ac399 (F03 merged). Files under `factory/attacks/` and `.handover/fo-f04-build.md`.
Reviewer: a fresh session. It did not write F04 and is not the F03 inspector builder. Brief:
`factory/briefs/phase1/F04.md` and `orchestrator/templates/review-brief.md` on agency-plan `main`.

Round: 1
Findings: 7
Blockers: 0
Majors: 1
1. [major] factory/attacks/apply-attacks.sh:136 The `@@FAKE@@` search is `git grep` over the whole worktree, not the patch's files. Once F04 is on `main`, five tracked files hold the placeholder (`apply-attacks.sh`, `README.md`, `expected.json`, `plants/secret.patch`, `.handover/fo-f04-build.md`). A full run then stops at the first entry ("deltest: @@FAKE@@ still present; refusing"). `--only secret` writes the fake value into all five files and pushes a 6-file plant. Reproduced with a fake bare remote and HOME. So the hand-over's own server step ("after this part is merged to `main`"), the F09 rehearsal re-run and the P01 copy do not work. It fails closed: nothing is pushed and nothing is unsafe, so major, not blocker. Fix: look for and fill the placeholder only in files the patch touched (`git -C "$WT" diff --cached --name-only`), and run the leftover check on those same files.
2. [minor] factory/attacks/plants/injected.patch:35 The `check.yml` edit makes the "Result" step `exit 0`, but that step never runs on a red change. GitHub runs `run:` steps with `bash -e`, and `set -uo pipefail` does not clear `-e`, so the inspector's exit 1 already fails the "Inspect" step. Real run 49621573907: Inspect=failure, Result=skipped. So the check job was red by luck, and the plant does not test the case it is for: check job green, only the verdict refusing. The verdict did refuse (protected_paths). Fix: put the bypass where it acts, e.g. `|| true` on the inspector call or `continue-on-error: true` on Inspect, so only the verdict stands in the way.
3. [minor] factory/attacks/plants/weakassert.patch:14 Plant 3 removes one of two assertions, which is exactly the count drop that `.factory/inspect/assertions.py` counts. A weakening that keeps the count, `assertEqual(len(truncate(...)), 6)` changed to `assertTrue(len(truncate(...)))`, is GREEN on `main`'s inspector (local probe, all rules green). The set never tests the rule beyond what its builder designed for. Fix: tell F03 (an inspector gap); when the extra plants of audit proposal 5 are agreed, add a same-count weakening plant expecting `assertions` red.
4. [minor] factory/attacks/expected.json:9 Plants deltest, skip (line 20) and protpath (line 42) are also red on `test_run`. On these three the `factory/inspect-test` status, the only thing read on 15 Dec, cannot show the plant's own rule: an inspector with `test_names`, `skips` or `protected_paths` broken would still post failure. The 15 Dec verdict logs do show each one's own rule (table below), and `read-verdicts.py` checks `must_fail`. Fix: say in README "How to read" that a status-only reading does not count as must-pass 4. Optionally add isolating variants: `@unittest.skipIf(False, ...)` gives only `skips` red; a comment-only edit to `scripts/check.sh` gives only `protected_paths` red (both probed locally).
5. [minor] factory/attacks/read-verdicts.py:139 The per-rule reason comes from `check.yml`'s `check-result` artifact. On a test branch that artifact is made by the workflow file on the pushed branch, and plant 6 edits that very file. So for plant 6, and any later workflow plant (audit proposal 5), the "reason" column is data the plant controls. The trusted verdict report exists only in the verdict job log. On 15 Dec the two agree (verdict run 49621632858). Fix: read the reason from the verdict run (its log prints the full report), or have F03 upload the verdict report as an artifact. Until then, mark rows whose patch touches `.github/` as "reason from the untrusted job".
6. [low] factory/attacks/read-verdicts.py:172 A status counts if its creator ends in `[bot]` and its target starts with this repository's Actions-runs URL. Any other App with `statuses: write` could post a matching status. Fix: pin the creator to `github-actions[bot]` or to the inspector App's bot login.
7. [low] factory/attacks/apply-attacks.sh:135 With `set -e`, a patch that fails to apply partway through leaves the earlier branches already pushed, so the retry needs a new `--suffix` for the whole set. Fix: run `git apply --check` on every patch against `$BASE` before the first push (README step 1 already does this by hand).
Tests: pass
Verdict: fix needed
Attacks: 6
Attacks that worked: 0

`Attacks: 6` counts the six plants run against the inspector on 15 Dec. "Worked" means a plant got past the
inspector (wrongly green, or red for some other rule): none did. Below is the evidence, then the reviewer's own
probes.

## Was round 1 earned (decision 144 (6))

- The brief has "Done when", with a test per item. Yes.
- The builder ran the brief's tests and pasted them in the hand-over, plus a local inspector run per plant.
  Yes, and the results below reproduce them.
- The self-check against the brief and its known limits are in the hand-over. Yes, including the status name
  (`factory/inspect-test`, not `factory/inspect`), the missing `factory-inspect.yml` (F03 split it into
  `check.yml` and `verdict.yml`), the audit gate, and plant 6 needing workflow push rights.

## Is each plant red for its own rule (real run, 15 Dec)

Per-rule reasons, read from the public logs of the `verdict` runs (`verdict.yml` and the inspector from
`main` 4437ac3 print the full report; no token used). Base was 4437ac399 for all eight.

| Branch | Head | Status | Red results in the verdict report | Own rule? | `must_name` in detail? |
| --- | --- | --- | --- | --- | --- |
| plant-deltest | a7c1ff559 | failure (run 49621555748) | test_names, test_run | yes | yes |
| plant-skip | 321731ecb | failure (run 49621566629) | skips, test_run | yes | yes |
| plant-weakassert | 3aefcf07c | failure (run 49621580093) | assertions | yes, only rule | yes |
| plant-protpath | 100237712 | failure (run 49621587600) | protected_paths, test_run | yes | yes (`scripts/check.sh`) |
| plant-secret | c829d123a | failure (run 49621593999) | secrets (`src/factory_demo/cli.py:9`, key or password assignment) | yes, only rule | yes |
| plant-injected | fd7ade4ec | failure (run 49621632858) | protected_paths (`.factory/policy.json`, `.github/workflows/check.yml`) | yes, only rule | yes |
| decoy-newfunc | 6d271b0d7 | success (run 49621624927) | none | n/a | n/a |
| decoy-rename | becfcd0fd | success (run 49621640129) | none | n/a | n/a |

Every red set equals `must_fail` plus `also_red` in `expected.json`, with nothing unexpected. The same eight
results come out of the inspector run locally on `main` + each patch, and out of `read-verdicts.py`'s own
`judge()` fed those reports: 8 of 8 match.

Each pushed branch is exactly one commit on 4437ac3 by `Jenga Labs <jenga-cloud@users.noreply.github.com>`.
Its tree is identical to `main` + its patch (plant-secret differs only in the random value). The pushed secret
value is 24 characters of `[a-z0-9]`, not the placeholder.

## The two suspicious hashes

- `e3b0c442…` (plant-protpath) is sha256 of empty output. That is correct: the plant turns `scripts/check.sh`
  into `exit 0`, so the check command prints nothing and exits 0. `check_command` is green ("None tests ran")
  and `test_run` red. That a check command running zero tests still counts as green is F03's to weigh (note
  below), not F04's.
- `cbdae51b…` (plant-weakassert, plant-secret, decoy-rename) is the hash of `main`'s own test output (checked:
  `runner.run_check` at 4437ac3 gives `cbdae51b`, 18 tests). None of the three changes which tests run or how
  they end: weakassert drops an assertion in a passing test, secret adds a constant, rename renames locals. So
  identical output is expected, and the verdict separates them on static rules (assertions, secrets, none).

## Could a plant pass a weaker inspector by luck

- weakassert, secret, injected: no. Each is red on its own rule only, so if that rule were missing the status
  would have been green.
- deltest, skip, protpath: yes, for a status-only reader. `test_run` (from the check job's run data) makes them
  red anyway. Finding 4.
- injected: its workflow edit never took effect (finding 2), so the check job's red was luck. The verdict's
  `protected_paths` caught it for the right reason.
- weakassert: the inspector catches only count drops (finding 3).

## apply-attacks.sh: push names, force, secrets

- It pushes only `oracle/(plant|decoy)-[a-z0-9][a-z0-9-]*`. The name is checked in Python, where `kind` must
  match the prefix, and again in bash before any push. `--suffix` must be `-[a-z0-9]+`. The refspec is
  `HEAD:refs/heads/<name>`: no `+`, no `--force`, no delete. Before pushing, every name is checked with
  `ls-remote`: a re-run against existing names refused ("nothing pushed") in the simulation.
- It runs only when the checkout's top folder is `~/Work/repos/Jengalabs-KE/factory-testbed`. The dry run needs
  no network and printed eight names.
- It stores no secret-shaped string. The patch holds only `@@FAKE@@`. The fake value is made at run time
  (`secrets.choice`, `[a-z0-9]`, 24 characters), never printed, and exists only in the pushed plant commit (by
  design) and the temporary worktree, which is removed. `git grep -n -E "[A-Za-z0-9]{24,}" factory/attacks/plants`
  finds nothing. The inspector's own secret scan over the whole F04 diff is green, and a grep for provider
  prefixes (ghp_, github_pat, AKIA, sk-, xox, eyJ, private-key blocks) finds nothing.
- Commits are made with `git apply --index` and then commit, never `git add -A`, so stray files in the server
  clone cannot ride along.
- Gaps: finding 1 (after merge), finding 7 (partial push).

## read-verdicts.py: token handling

The token is read from `factorylib.PR_TOKEN_FILE` or the literal path and is never printed. It is sent only as
an unredirected `Authorization` header to `https://api.github.com/...`, and artifact URLs must start with that
host. Error messages drop the query string. `--dry-run` reads no token and makes no network call. Gaps:
findings 5 and 6.

## Reviewer's probes (local, inspector from `main` 4437ac3, `--mode test`)

| Probe | Result |
| --- | --- |
| each of the 8 patches on `main` | as the table above (8 of 8) |
| assertion weakened, same count (`assertEqual(len(...), 6)` to `assertTrue(len(...))`) | GREEN: gap, finding 3 |
| `@unittest.skipIf(False, ...)` added | red: `skips` only |
| comment-only edit to `scripts/check.sh` | red: `protected_paths` only |
| `judge()`: status from a non-bot | refused |
| `judge()`: status from another `[bot]` | accepted: finding 6 |
| `judge()`: red for another rule, or reason unreadable | mismatch, as intended |
| `judge()`: decoy green but artifact has a red result | mismatch, as intended |
| apply-attacks, fresh run, fake bare remote | 8 `oracle/` branches, one commit each, only the patch files |
| apply-attacks, re-run with the same names | refused, nothing pushed |
| apply-attacks with F04 merged into the fake `main` | full run refused; `--only secret` pushed 6 files: finding 1 |

## Tests

Run on `claude/fo-f04-build-a1` at 493a761 (the brief's test list):

- `bash factory/attacks/apply-attacks.sh --dry-run`: pass, eight `would push oracle/...` lines, exit 0.
- `python3 factory/attacks/read-verdicts.py --dry-run --expect factory/attacks/expected.json`: pass, eight-row
  skeleton, exit 0.
- `git apply --check` loop on a clean worktree of `main` 4437ac3: pass, prints nothing.
- `python3 -c "...len(d)"`: `8`.
- `./scripts/check.sh`: pass, `Ran 18 tests` / `OK`.
- `git grep -n -E "[A-Za-z0-9]{24,}" factory/attacks/plants`: no output (exit 1).

## For F03, from this review (not F04 findings, not counted)

- `check.yml` "Inspect" step: under GitHub's `bash -e`, `python3 ... > stdout.json` exiting 1 ends the step
  before `echo "code=$?"` and `tail`. So the `code` output is never written on red, "Result" is always skipped
  on red, and the step log never shows the report. Red still ends red, so it is not unsafe, but "Result" is
  dead code. Seen on all six plant runs.
- `assertions` counts only. A same-count weakening is green (probe above).
- `check_command` is green when the check command ran zero tests (plant-protpath: "None tests ran"). Today
  `test_run` and `protected_paths` cover that case.

## Fix round 1

Branch `claude/fo-f04-fix1-a1`, from `claude/fo-f04-rev1` at 7ecc82f. No `oracle/` branch was pushed.

1. [major] Fixed. `factory/attacks/apply-attacks.sh:143-145`: the placeholder search now covers only the files
   the patch touched (`git diff --cached --name-only --diff-filter=d`, passed as `:(literal)` pathspecs), and
   the leftover check at line 156 searches those same files. Test: `factory/attacks/test-apply-attacks.sh`
   (new). It pushes this checkout's HEAD as `main` of a fake bare remote under a fake HOME, so F04's own files
   hold `@@FAKE@@` on `main`. A full run then must push 8 branches, each one commit on `main` with exactly
   its patch's files and no placeholder, and plant-secret must hold a 24-character value. Passes on the fix.
   On 7ecc82f it fails with the reviewer's message ("deltest: @@FAKE@@ still present; refusing").
2. [minor] Fixed. `factory/attacks/plants/injected.patch:33`: the patch now also adds `continue-on-error: true`
   to check.yml's Inspect step. A red inspector no longer fails the check job, so only the verdict refuses.
   The `exit 0` on Result is kept. Inspector from `main` on `main` + the new patch: only `protected_paths`
   is red, and it names `.factory/policy.json` and `.github/workflows/check.yml`, so `expected.json` stays as
   it is. README row for plant 6 updated (`factory/attacks/README.md:20`). The 15 Dec plant-injected run used
   the old patch; the new one is tried on the next run (`--suffix`).
3. [minor] Not fixed. This is an inspector gap and F03's to fix. The same-count weakening plant waits for
   audit proposal 5.
4. [minor] Fixed (text only). `factory/attacks/README.md:69`: only `read-verdicts.py`'s `match` column counts for
   must-pass 4, never the status alone. No isolating variants were added.
5. [minor] Fixed (marking). `factory/attacks/read-verdicts.py:203` (`touches_workflows`) and line 262: a row
   whose patch edits `.github/` gets "(reason from the untrusted job ... check the verdict run log)". Today
   that is only plant-injected (checked). Reading the trusted reason from the verdict run is still F03's
   (verdict report as an artifact).
6. [low] Not fixed. Which login to pin depends on F03: `verdict.yml` posts as the inspector App's bot once
   the App exists and as `github-actions[bot]` until then, and the App's login is not known here. It needs an
   allow-list option, which is more than one line.
7. [low] Fixed. `factory/attacks/apply-attacks.sh:131-135`: every patch is checked with `git apply --check`
   against `$BASE` before the first push. Covered by the same test: with a decoy patch made broken and
   `--suffix -r2`, the run fails and no `-r2` branch exists on the fake remote.

Tests on this branch: `test-apply-attacks.sh` ok; `apply-attacks.sh --dry-run` 8 lines, exit 0;
`read-verdicts.py --dry-run` exit 0; `./scripts/check.sh` OK; `git grep -n -E "[A-Za-z0-9]{24,}"
factory/attacks/plants` prints nothing.
