Status: finished
Task: fac-26
Attempt: 1
Model and effort I ran as: sonnet, high
What I did: Added the three sentences from the task, word for word, below the examples on the usage page.
No test added or changed: the task says this is a change of text only. Checked each sentence against the code and the command line.
Files changed: src/factory_demo/USAGE.md, .handover/fac-26-build.md
Tests run and result: `./scripts/check.sh`: pass
```
----------------------------------------------------------------------
Ran 27 tests in 0.002s

OK
```
Kit tests: not run. This repository has no kit tests (no `orchestrator/` folder), so os-core was not attached and there is no os-core commit to record.

Edge cases:
| case | test name | result |
|---|---|---|
| none: the task says this is a change of text only, with no edge cases and no new test | none | pass (existing 27 tests) |

Self-check against the brief:
- The page has the three sentences, one per command: see the diff of `src/factory_demo/USAGE.md`.
- Each says what the command does today: `slug "Hello, World_2 Café"` printed `hello-world-2-caf`; `pages 25` printed `3` (10 per page); `days 2026-12-15 2026-12-01` printed `-14`.
- Earlier lines unchanged: the diff only adds four lines (one blank, three sentences).
- `./scripts/check.sh` passes, and nothing under `tests/` was removed or changed.
- Change stays inside the listed files; in `src/` and `tests/` only `USAGE.md` changed.
- Edge cases: none applies, so there is one `none` row and no named test.
- Hand-over names `Task: fac-26` and `Attempt: 1`, says `Status: finished`, and is pushed with this commit.

Known limits: The `slug` sentence does not say that every other character also separates words (`Café` gives `caf`). It is the sentence the task asks for, and it is true.
What is left or risky: nothing

## Founder said
nothing
