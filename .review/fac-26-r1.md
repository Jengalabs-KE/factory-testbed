# Review: fac-26 (usage page: say what the options do), round 1

Repo: Jengalabs-KE/factory-testbed. Branch under review: `oracle/fac-26` at e1c8bcc748ee, against `main` at
1e61c8f6621c. Reviewer: a fresh session that did not write this change.

Round: 1
Findings: 1
Blockers: 0
Majors: 0
1. [minor] src/factory_demo/USAGE.md:7 The `slug` sentence says which characters are kept, but not that any other character also splits a word. A reader expects `Don't` to give `dont` and `naïve` to give `nave`; the command prints `don-t` and `na-ve`. The sentence is the task's own wording and is true as far as it goes, so this is a gap in the page, not a wrong build. Suggested fix, if the founder wants it: add "any other character separates words".
Tests: not run yet
Verdict: minors only
