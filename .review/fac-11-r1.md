# Review: fac-11, round 1

Branch `oracle/fac-11` at 099d4ee4f against `main` at 935c8e8a5.

Round: 1
Findings: 5
Blockers: 0
Majors: 1
1. [major] .handover/fac-11-build.md:28 Round 1 was not fully earned: the builder's brief has a "Done when", but it names no test per edge case (the task text has two: extra spaces, empty name). Its one test, "the check command passes", would also pass with no test for either. The built code and tests cover both, so the gap is in the brief, not in the change. Suggested fix: the brief writer lists one test per edge case under "Done when".
2. [minor] src/factory_demo/textutil.py:28 `word[0]` takes the first character, not the first letter: "Ada (Countess) Lovelace" gives "A(L", "Gerard 't Hooft" gives "G'H", "Simon & Garfunkel" gives "S&G", and an invisible U+FEFF at the start of a name becomes its initial. Suggested fix: take the first character of each word for which `isalpha()` is true, skip a word with none, and add a test.
3. [minor] src/factory_demo/textutil.py:28 `.upper()` can return two characters, so one word can give two initials: "ß x" gives "SSX" and "ﬁona x" (with the one-character "fi" ligature) gives "FIX". Suggested fix: keep one character, `word[0].upper()[0]`, and add a test.
4. [minor] src/factory_demo/textutil.py:28 A name in decomposed Unicode form loses the accent: "Émile Zola" written as "E" plus U+0301 gives "EZ" instead of "ÉZ". Suggested fix: apply `unicodedata.normalize("NFC", name)` before splitting, and add a test.
5. [low] src/factory_demo/textutil.py:27 The docstring does not say that a word is white-space separated, so a reader cannot tell that "Jean-Paul Sartre" gives "JS". The result matches the task and `word_count`; only the wording is incomplete. Suggested fix: say it in the docstring.
Tests: pass
Verdict: fix needed

## The builder's two known limits
- "Jean-Paul Sartre" gives "JS": not a defect. A hyphenated name is one word, which is also how `word_count` counts. Only the docstring point (finding 5) remains.
- "(Ada) Lovelace" gives "(L": does not meet "first letter of each word", since "(" is not a letter. Minor (finding 2), because the task's examples and rules only cover words that start with a letter: an edge case, not the main path.

## Round 1 earned (decision 144 (6))
- "Done when" with a test per edge case: no (finding 1). Decision 144's own text is not in this repository and I did not find it in os-core; I applied the review brief's wording.
- Tests run and output pasted: yes. `./scripts/check.sh`, 22 tests, OK; only the last lines are pasted. The repository has no typecheck or lint.
- Self-check with known limits: yes.

## Checks
- Targeted tests: 10 ran, 10 passed, the 4 new ones among them. Command: `PYTHONPATH=src:. timeout 900 python3 -B -P -m unittest tests.test_textutil -v`.
- The review brief's own command (`PYTHONPATH=src`) fails with `ModuleNotFoundError: No module named 'tests'`, because `-P` keeps the repository root off the import path. This is a fault in the command, not in the branch; adding `:.` fixes it.
- Tabs, newlines and a no-break space separate words correctly; a name of only white space gives "".
- Scope: three files changed, all listed in the builder's brief; nothing extra; no protected path; `main` still at 935c8e8a5.
- I saw no secrets, client data or hard-coded paths in the diff; the branch's commits use noreply addresses.
- Not run: the full suite (not allowed here) and kit tests (this repository has no `orchestrator/tests`).
- I did not open `factory/hidden/` or `factory/seeded/`.
