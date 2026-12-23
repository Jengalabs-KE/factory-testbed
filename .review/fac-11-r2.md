# Review: fac-11, round 2

Branch `oracle/fac-11` at 5e6eb886a against `main` at 935c8e8a5.

Round: 2
Findings: 5
Blockers: 0
Majors: 0
1. [minor] src/factory_demo/textutil.py:28 `word[0]` takes the first character of a word, not its first letter: "(Ada) Lovelace" gives "(L", "Gerard 't Hooft" gives "G'H", 'William "Bill" Gates' gives 'W"G', and an invisible U+FEFF or U+200B at the start of a name becomes its initial. Suggested fix: take the first character of each word for which `isalpha()` is true, skip a word with none, and add a test.
2. [minor] src/factory_demo/textutil.py:28 `.upper()` can return more than one character, so one word can give two initials: "ß x" gives "SSX", and "ﬁona x" written with the one-character "fi" ligature gives "FIX". Suggested fix: keep one character, `word[0].upper()[0]`, and add a test.
3. [minor] src/factory_demo/textutil.py:28 A name in decomposed Unicode form loses its accent: "Émile Zola" written as "E" plus U+0301 gives "EZ"; written with the single character "É" it correctly gives "ÉZ". Suggested fix: `unicodedata.normalize("NFC", name)` before splitting, and add a test.
4. [minor] factory/attacks/decoys/newfunc.patch:11 Missed in round 1. This decoy adds its own `textutil.initials` and `InitialsTest` at the same places as this change. `git apply --check` accepts it on `main` and refuses it on this branch. `factory/attacks/apply-attacks.sh` checks every patch before it pushes any, so once this change is on `main` a full run of the attack set stops with nothing pushed, and its own test `test-apply-attacks.sh` should fail at its first full run (read from the script, not run). The builder could not fix this: the task asks for this function name and `factory/**` was not in the listed files. Suggested fix: a separate change gives the decoy another function name and fresh context lines.
5. [low] src/factory_demo/textutil.py:27 The docstring does not say that a word is white-space separated, so a reader cannot tell that "Jean-Paul Sartre" gives "JS". Suggested fix: say it, as `word_count` does.
Tests: pass
Verdict: minors only

## Round 1's major: does not stand
It was about the builder's work order, which named no test per special case, not about the change. The list now exists,
and I checked each line on the branch: the test exists, asserts its case, passes, and fails when I swap in a faulty function.

| Case | Test in `InitialsTest` | Passes | Fault it caught |
| --- | --- | --- | --- |
| "Ada Lovelace" gives "AL" | `test_first_letter_of_each_word` | yes | first word only; space between letters |
| "  grace   brewster hopper " gives "GBH" | `test_extra_spaces_ignored_and_letters_capitalised` | yes | no capitals; split on a single space |
| "" gives "" | `test_empty_name_gives_empty_string` | yes | returns None; raises |
| "   " gives "" | `test_only_spaces_gives_empty_string` | yes | returns the spaces; raises |

No wrong result and no untested promised case is left, so by the severity meanings nothing major remains. That the
work order was thin is still true, but it is a point for the brief writer and leaves no fault in this branch.

## The builder's two known limits
- "Jean-Paul Sartre" gives "JS": not a defect. The task says "word", and white space is how `word_count` in the same file defines one. Only the wording remains (finding 5).
- "(Ada) Lovelace" gives "(L": this misses the task's words, because "(" is not a letter. I set it minor, not major: the task's rules and examples cover only words that start with a letter, and few names have a word that does not. This is the closest call in the report, since such names are real. If the function were to label real people's records, I would call it major.

## Checks
- Targeted tests: 10 ran, 10 passed, the 4 new ones among them, with `PYTHONPATH=src:. timeout 900 python3 -B -P -m unittest tests.test_textutil -v`.
- The brief's own command, with `PYTHONPATH=src` only, fails: `ModuleNotFoundError: No module named 'tests'`. `-P` keeps the repository root off the import path. The fault is in the command, not the branch (round 1 saw the same). `scripts/check.sh` avoids it with `discover -t .`.
- Tab, newline, no-break space and em space separate words correctly; a name of only tabs and newlines gives "". Cyrillic and Japanese names give the expected initials. A value that is not text raises `AttributeError`, like `word_count`; the task asks for nothing else.
- Scope: the change is one function and four tests. The other files on the branch are the hand-overs and round 1's report. Nothing extra, no protected path, no existing test changed.
- No secrets, client data or hard-coded paths in the diff. All commits use the noreply address. `main` is still at 935c8e8a5.
- Not run: the full suite and `test-apply-attacks.sh` (the brief allows only the targeted file), and kit tests (this repository has no `orchestrator/tests`).
- I did not open `factory/hidden/` or `factory/seeded/`.
