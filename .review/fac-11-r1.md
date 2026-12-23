# Review: fac-11, round 1 (DRAFT, probes and tests still to run)

Branch `oracle/fac-11` at 099d4ee4f against `main` at 935c8e8a5.

Round: 1
Findings: 5
Blockers: 0
Majors: 1
1. [major] .handover/fac-11-build.md:28 Round 1 was not fully earned: the builder's brief has a "Done when", but it names only "with tests (the check command passes)" and no test per edge case (the task text has two: extra spaces, empty name). The builder did test both, so this is a gap in the brief, not in the code. Suggested fix: the brief writer lists one test per edge case under "Done when".
2. [minor] src/factory_demo/textutil.py:28 `word[0]` takes the first character, not the first letter: "Ada (Countess) Lovelace" gives "A(L" and "Gerard 't Hooft" gives "G'H". Suggested fix: take the first character of each word for which `isalpha()` is true, skip a word with none, and add a test.
3. [minor] src/factory_demo/textutil.py:28 `.upper()` can return more than one character, so one word can give two or more initials ("ß" gives "SS"). Suggested fix: keep one character, for example `word[0].upper()[0]`, and add a test.
4. [minor] src/factory_demo/textutil.py:28 A name in decomposed Unicode form loses the accent: "E" followed by a combining accent gives a plain "E". Suggested fix: apply `unicodedata.normalize("NFC", name)` before splitting.
5. [low] src/factory_demo/textutil.py:27 The docstring does not say that a word is white-space separated, so "Jean-Paul Sartre" gives "JS". This matches the task and `word_count`; only the wording is incomplete. Suggested fix: say it in the docstring.
Tests: not run yet
Verdict: fix needed
