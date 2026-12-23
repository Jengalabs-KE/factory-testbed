# Hand-over: kainsp-rev2 (review, round 2)

Status: finished
Model and effort: Opus 5.6, effort high
Run: kainsp-rev2-a1, branch `oracle/kainsp-rev2-a1`, 23 Dec 2026. Committed, not pushed.

## Result
Report: `.review/kainsp-r2.md`. Verdict: minors only. 3 findings: 0 blockers, 0 majors, 2 minors, 1 low. Tests: pass.

- Round 1's major is fixed: the hidden `pytest.toml` gave a green verdict on the old code and gives a red one now, in five variants.
- The two minors of round 1 are still open (rule version not raised; folder name with a line break). The low one is new in the list, but old behaviour (submodule entries are not seen).
- Clean changes stay green, and the comparison works on GitHub's real tarballs and file lists.
- It merges cleanly with `origin/main` at `8a5d679`.

## For the one who lands it
- 4 selftests fail after the merge. The same 4 fail on plain `main`: the rehearsal fixed the seeded T1 fault they need. Details are in the report.
- The factory's own verdict on this change is red by design (`.factory/**`), so a person merges it.

## Checks that ran
- The inspector's selftest on the branch, with and without pytest 9.2.0; with pytest on the merged tree; the new tests on the old code; `test_rules` and `test_repo` on plain `main`.
- 42 planted or clean cases through the inspection and the verdict; 39 of them on the round 1 code too.
- Test commands went through `after-landing.sh`. The first one waited 10 minutes in the queue and was stopped before it started; it ran later.
- Read-only calls to GitHub's public API without a login: this repository and two public ones. The brief says no source is used; I read that as no data source or paid service, as round 1 did.

Not run: the verdict on GitHub itself; the tests in `factory/attacks` and `tests/` (this change does not touch those files).

## Founder said
Nothing so far.
