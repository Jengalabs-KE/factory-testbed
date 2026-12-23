# Hand-over: kainsp-rev1 (review, round 1)

Status: finished
Model and effort: Opus 5.6, effort high
Run: kainsp-rev1-a1, branch `oracle/kainsp-rev1-a1`, 23 Dec 2026. Committed, not pushed (the run's rule: the orchestrator reads the folder).

## Result
Report: `.review/kainsp-r1.md`. Verdict: fix needed. 3 findings: 0 blockers, 1 major, 2 minors. Tests: pass.

- The change does what its goal says: every add, edit, rename, delete and link case for the two names is red under "pytest", and nothing changes under "unittest".
- The major is an old hole, not made by this change: a `tests/.gitattributes` with `export-ignore` hides `tests/pytest.toml` from the verdict, which then goes green. The fix is one entry, `**/.gitattributes`, in `HARD_PROTECTED`, plus a test.
- The minors: the rule version was not raised; a folder name with a line break is not matched.
- The four gaps and the open item in the build hand-over are all real. The open item is worse than written: `src/pytest/` also works with `-P`.

## For the orchestrator to decide
Finding 1 is counted because the brief says to count every `pytest.toml` case. If it should be its own part together with the other gaps, this change has only the two minors left.

## Checks that ran
- The inspector's selftest: 134 tests OK without pytest (15 skipped), 134 OK with pytest 9.2.0 (none skipped).
- The new tests on the old code: 16 failures, as they should.
- 23 planted cases through the whole inspector and the verdict's tarball route, on old and new code.
- One read-only look at a public repository's GitHub tarball, for finding 1.

Not run: anything on GitHub in this repository; any other test suite.

## Founder said
Nothing so far.
