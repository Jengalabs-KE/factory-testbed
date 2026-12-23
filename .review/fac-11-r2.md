# Review: fac-11, round 2 (draft, tests not run yet)

Branch `oracle/fac-11` at 5e6eb886a against `main` at 935c8e8a5.

Round: 2
Findings: 5
Blockers: 0
Majors: 0
1. [minor] src/factory_demo/textutil.py:28 `word[0]` takes the first character of a word, not its first letter: "(Ada) Lovelace" gives "(L". Suggested fix: take the first character for which `isalpha()` is true, skip a word with none, and add a test.
2. [minor] src/factory_demo/textutil.py:28 `.upper()` can return more than one character, so one word can give two initials ("ß"). Suggested fix: keep only the first character of the upper-cased letter, and add a test.
3. [minor] src/factory_demo/textutil.py:28 A name in decomposed Unicode form loses its accent. Suggested fix: `unicodedata.normalize("NFC", name)` before splitting, and add a test.
4. [minor] factory/attacks/decoys/newfunc.patch:11 New in round 2. This decoy adds its own `textutil.initials` at the same place, so it applies on `main` and no longer applies on this branch (`git apply --check` on both). `apply-attacks.sh` checks every patch before it pushes any, so after this change is merged a full run stops with nothing pushed. Suggested fix: in a separate change, give the decoy another function name and refresh its context lines.
5. [low] src/factory_demo/textutil.py:27 The docstring does not say that a word is white-space separated. Suggested fix: say it, as `word_count` does.
Tests: not run yet
Verdict: minors only
