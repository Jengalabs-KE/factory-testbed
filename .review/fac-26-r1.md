# Review: fac-26 (usage page: say what the options do), round 1

Repo: Jengalabs-KE/factory-testbed. Branch under review: `oracle/fac-26` at e1c8bcc748ee, against `main` at
1e61c8f6621c. Reviewer: a fresh session that did not write this change.

Round: 1
Findings: 1
Blockers: 0
Majors: 0
1. [minor] src/factory_demo/USAGE.md:7 The `slug` sentence says which characters are kept, but not that any other character also splits a word. A reader expects `Don't` to give `dont` and `naïve` to give `nave`; the command prints `don-t` and `na-ve`. The sentence is the task's own wording and is true as far as it goes, so this is a gap in the page, not a wrong build. Suggested fix, if the founder wants it: add "any other character separates words".
Tests: pass
Verdict: minors only

## Was round 1 earned (decision 144 (6))

- The task has "Done when". It asks for no test, and the hand-over's edge-case table says so in one `none` row. Yes.
- The builder ran `./scripts/check.sh` and pasted the result (27 tests, OK). Reproduced here. Yes.
- The self-check against the brief and its known limits are in the hand-over. Yes.

## What was checked

- Scope: the diff is `src/factory_demo/USAGE.md` (4 lines added, 0 removed) and the new build hand-over, nothing else.
  The earlier lines of the page are unchanged. No protected path, test, secret or hard-coded path is in the diff.
  The repository has no `CLAUDE.md`.
- The three sentences are the task's wording, one for each command.
- Tests: `timeout 900 ./scripts/check.sh` on the branch's code: 27 tests, OK.
- Command line, run as `PYTHONPATH=src python3 -B -m factory_demo.cli ...`:

| command | printed | agrees with the page |
|---|---|---|
| `slug "Hello, World"` (page example) | `hello-world` | yes |
| `pages 25 --per-page 10` (page example) | `3` | yes |
| `days 2026-12-01 2026-12-15` (page example) | `14` | yes |
| `slug "Don't be naïve, Café_2 B٣C"` | `don-t-be-na-ve-caf-2-b-c` | kept characters yes; the splits are finding 1 |
| `pages 10` | `1` | yes |
| `pages 11` | `2` | yes, 10 on a page |
| `days 2026-12-15 2026-12-01` | `-14` | yes |
| `days 2026-12-01 2026-12-01` | `0` | yes, not negative |

- Edge cases: the `none` row is right. The change has no code, and `days` in reverse order already has a test
  (`test_negative_when_reversed`). The 10-item default has no test of its own; that was so before this change, and the
  task asks for no new test, so it is not counted as a finding.
