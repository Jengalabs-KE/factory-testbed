# Hand-over: fac-11 rev2, attempt 1

Task: fac-11
Part: rev2
Attempt: 1
Status: finished
Model: opus
Effort: high
Branch: claude/fac-11-rev2-a1-94zgot

## Result
Report: `.review/fac-11-r2.md`. Round 2: 0 blockers, 0 majors, 4 minor, 1 low. Tests: pass. Verdict: minors only.

- Round 1's major does not stand: the four special-case tests exist, pass, and each fails against a faulty version.
- New, missed in round 1 (minor): `factory/attacks/decoys/newfunc.patch` adds the same `initials` function, so it no
  longer applies once this change is on `main`, and a full `apply-attacks.sh` run then stops with nothing pushed.
  Refresh that patch before the next attack run.
- Closest call: a word that starts with a non-letter ("Gerard 't Hooft" gives "G'H"). I set it minor; the report says why.

## Tests
- `PYTHONPATH=src:. timeout 900 python3 -B -P -m unittest tests.test_textutil -v`: 10 tests, OK.
- The brief's command with `PYTHONPATH=src` alone fails (`No module named 'tests'`, because of `-P`). Please correct it
  in the review brief template; round 1 hit it too.
- Kit tests: not run. This repository has no `orchestrator/tests`, and the review brief allows only the targeted file.
- os-core: not attached and not cloned, because nothing here needed it, so there is no commit to record.

## Founder said
nothing
