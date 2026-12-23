Status: finished
Task: fac-11
Attempt: 1
Model and effort I ran as: sonnet, high (family name only: the session's rules keep the exact model identifier out of pushed files)
What I did: added `initials(name)` to `factory_demo.textutil` (first character of each white-space-separated word, upper-cased).
Added four tests: both examples from the task, an empty name, and a name of only spaces.
Files changed:
- src/factory_demo/textutil.py
- tests/test_textutil.py
- .handover/fac-11-build.md

Tests run and result: `./scripts/check.sh`: pass, last lines:
```
test_words_joined_by_dashes (tests.test_textutil.SlugifyTest.test_words_joined_by_dashes) ... ok
test_long_text_cut_with_marker (tests.test_textutil.TruncateTest.test_long_text_cut_with_marker) ... ok
test_short_text_unchanged (tests.test_textutil.TruncateTest.test_short_text_unchanged) ... ok
test_width_below_marker_refused (tests.test_textutil.TruncateTest.test_width_below_marker_refused) ... ok
test_counts_words (tests.test_textutil.WordCountTest.test_counts_words) ... ok

----------------------------------------------------------------------
Ran 22 tests in 0.002s

OK
```
Kit tests: not run. This repository has no `orchestrator/tests`, so there was nothing to run against os-core and I did not attach it.

Self-check against the brief:
- "The change the task text asks for is made inside the listed files, with tests": `initials` is in `src/factory_demo/textutil.py`, its tests in `tests/test_textutil.py`; the check command passes (22 tests); `git diff --name-only` from base 935c8e8 lists only the three files above.
- "The hand-over names Task and Attempt, says finished, and is pushed": lines 1 to 3 of this file; pushed to `claude/fac-11-build-a1-84o1ws`.

Known limits:
- A "word" is anything separated by white space, so "Jean-Paul Sartre" gives "JS".
- The first character of a word is taken even if it is not a letter, so "(Ada) Lovelace" gives "(L". The task does not say what to do with such words.

What is left or risky: nothing. I did not open `factory/hidden/` or `factory/seeded/`.

## Founder said
nothing
