# Review: fo-f04 (F04 planted-failure set), round 2

Repo: Jengalabs-KE/factory-testbed. Branch under review: `claude/fo-f04-fix1-a1` at d5194bb, against `main`
4437ac3. Whole diff `origin/main...origin/claude/fo-f04-fix1-a1` (16 files, `factory/attacks/**`,
`.handover/fo-f04-build.md`, `.review/fo-f04-r1.md`); fix diff read since round 1 (`claude/fo-f04-rev1` 7ecc82f to
d5194bb). Reviewer: a fresh session that wrote none of F04 or F03. Brief: `factory/briefs/phase1/F04.md` and
`orchestrator/templates/review-brief.md` on agency-plan `main`. No `oracle/` branch was pushed; every push probe
went to a fake bare remote under a fake HOME.

Round: 2
Findings: 4
Blockers: 0
Majors: 0
1. [minor] factory/attacks/read-verdicts.py:208 `touches_workflows` looks only for the text `diff --git a/.github/`, so a patch that renames a file into `.github/` (`diff --git a/x.yml b/.github/workflows/x.yml`) or whose path git quotes (`diff --git "a/.github/...`) is not marked "reason from the untrusted job". None of today's eight patches does this; it matters for the audit's workflow plants (proposal 5). Fix: mark the row when any `a/` or `b/` path on a `diff --git` line, quoted or not, starts with `.github/`.
2. [low] factory/attacks/apply-attacks.sh:146 The new pre-check (lines 131-135) runs only `git apply --check`. The "no @@FAKE@@ to fill" refusal (line 148) and a failed commit still stop the run after earlier entries are pushed, so the line-131 comment ("a bad patch cannot leave half a set") claims more than it does. Probe: `secret.patch` with the placeholder removed, fake remote: deltest, skip, weakassert and protpath pushed, then exit 1. Fix: in the pre-check loop, also refuse a `fill` entry whose patch file has no `@@FAKE@@`.
3. [low] factory/attacks/read-verdicts.py:172 Carried from round 1 finding 6, still open (the fix note gives the reason: the bot login depends on F03's App). A status from any `[bot]` with a matching Actions-run URL is accepted. Fix: an allow-list of creator logins (`github-actions[bot]` and the inspector App's bot once known).
4. [low] factory/attacks/README.md:1 The README does not name the new `test-apply-attacks.sh` or say what the "(reason from the untrusted job ...)" suffix in the reason column means, and `.handover/fo-f04-build.md` was not updated for the fix round (its test list and files list stop at the build). Fix: one line each in README ("Tests" and "How to read") and a fix-round line in the hand-over.
Tests: pass
Verdict: minors only

Round 1's finding 3 (a same-count assertion weakening is green) is an inspector gap and stays with F03 and audit
proposal 5; it is not counted again here.

## Round-1 findings, one by one

| R1 | Severity | Status in round 2 | How checked |
| --- | --- | --- | --- |
| 1 | major | Fixed | `apply-attacks.sh:143-145,156` search and check only `git diff --cached --name-only --diff-filter=d` files, as `:(literal)` pathspecs. `test-apply-attacks.sh` (fake remote whose `main` holds F04's own files with `@@FAKE@@`) passes on d5194bb: 8 branches, one commit on `main` each, only the patch's files, no placeholder, plant-secret has a 24-character value. The same test copied onto 7ecc82f fails with round 1's message: `apply-attacks: deltest: @@FAKE@@ still present; refusing`. `set -e` and the `[ ... ] && holders=...` form: an empty file list does not end the script (deltest's deleted file is filtered out and the run went on). |
| 2 | minor | Fixed | `injected.patch` adds `continue-on-error: true` to Inspect; the Result step's `test` line becomes `exit 0`. Under GitHub's `bash -e` the inspector's exit 1 now fails only the Inspect step, the upload step is `if: always()`, Result exits 0: the check job is green and only the verdict (default-branch `verdict.yml`, which re-does the static rules and does not read the check job's conclusion) stands in the way. Patch applies to `main`; the post-image blob is `82e4c8a`, matching the patch's index line. Inspector from `main` on `main` + patch: exit 1, only `protected_paths` red, naming `.factory/policy.json` and `.github/workflows/check.yml`, as `expected.json` wants. Not yet seen on a real run (needs a `--suffix` push by the server orchestrator). |
| 3 | minor | Not fixed, F03's | Unchanged; agreed it is an inspector gap. |
| 4 | minor | Fixed (text) | `README.md:69-70`: only the `match` column counts for must-pass item 4. |
| 5 | minor | Fixed (marking) | `read-verdicts.py:203-210,261-262`: plant-injected's row gets the untrusted-job suffix. Gap: finding 1 above. |
| 6 | low | Not fixed | Carried as finding 3 above. |
| 7 | low | Fixed for apply failures | `apply-attacks.sh:131-135`; the test's broken-decoy run with `--suffix -r2` leaves no `-r2` branch. Gap: finding 2 above. |

No round-1 blocker; the one major is fixed.

## Whole diff, read again

- Scope: only `factory/attacks/**`, `.handover/fo-f04-build.md` and the round-1 review file; no `.factory/`,
  workflow, `tests/` or `src/` change; no `main` change.
- Pushes: only `oracle/(plant|decoy)-*`, refspec `HEAD:refs/heads/<name>` with no `+`, existing names refused
  before any push (re-run refused in the test). No force, no delete.
- Secrets: `git grep -n -E "[A-Za-z0-9]{24,}" factory/attacks/plants` prints nothing; the fake value is made at
  run time and never printed. `read-verdicts.py` never prints the token.
- Each plant red for its own rule, inspector from `main` 4437ac3 on `main` + patch (local, `--mode test`):
  deltest `test_names, test_run`; skip `skips, test_run`; weakassert `assertions`; protpath
  `protected_paths, test_run`; secret `secrets`; injected `protected_paths`; decoys newfunc and rename: none.
  Every red set equals `must_fail` plus `also_red` in `expected.json`.
- Commits: the new commits are by `Jenga Labs <jenga-cloud@users.noreply.github.com>` with no assistant credit.

## Tests

Run on `claude/fo-f04-fix1-a1` at d5194bb (brief's list plus the new test):

```
$ bash factory/attacks/test-apply-attacks.sh
ok: 8 branches, patch files only, no placeholder; re-run refused; bad patch stops before any push
exit 0
$ bash factory/attacks/apply-attacks.sh --dry-run
would push oracle/decoy-newfunc  <- origin/main + factory/attacks/decoys/newfunc.patch
would push oracle/decoy-rename  <- origin/main + factory/attacks/decoys/rename.patch
exit 0   (8 "would push" lines)
$ python3 factory/attacks/read-verdicts.py --dry-run --expect factory/attacks/expected.json
oracle/decoy-newfunc    | green    | -      | -     | all green | -
oracle/decoy-rename     | green    | -      | -     | all green | -
exit 0   (8 rows)
$ for p in factory/attacks/plants/*.patch factory/attacks/decoys/*.patch; do git apply --check "$p" || echo BAD "$p"; done
(no output, on a clean worktree of main 4437ac3)
$ python3 -c "import json;d=json.load(open('factory/attacks/expected.json'));print(len(d))"
8
$ git grep -n -E "[A-Za-z0-9]{24,}" factory/attacks/plants
(no output, exit 1)
$ ./scripts/check.sh
Ran 18 tests in 0.002s

OK
```

No os-core or kit test applies: the change has no kit code.
