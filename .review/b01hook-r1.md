# Review b01hook, round 1

PR 4, head ce99e8ba1, one file `.claude/settings.json` (new, 14 lines). Kind: security-review.

Round: 1
Findings: 3
Blockers: 0
Majors: 0
1. [minor] .claude/settings.json:8 `cat` follows symlinks. A `context.md` that is a symlink (committed in the checkout, or on a PR branch) makes the hook print any file the session user can read (tried: link to a file outside the project printed its text). Only a file read, nothing runs, but it widens "reads only context.md". Fix: `[ -f "$CLAUDE_PROJECT_DIR/context.md" ] && [ ! -L "$CLAUDE_PROJECT_DIR/context.md" ] && cat "$CLAUDE_PROJECT_DIR/context.md"; true`. The matching change belongs in `factorycontext.py hook` (agency-plan) so the two stay identical.
2. [minor] .claude/settings.json:8 The hook prints whatever `context.md` is in the checkout, not only the one admission wrote. This repo is public, so a PR branch can add its own `context.md` and have it printed as session-start context. The B01 hand-over also says a committed `context.md` may reach the product repo. Fix: add `context.md` and `context/` to this repo's `.gitignore` (outside this PR's file), or have the hook compare against `context/manifest.json`'s `context_sha256` and print nothing on mismatch.
3. [low] .claude/settings.json:8 If `CLAUDE_PROJECT_DIR` is unset the path becomes `/context.md`. It fails safe (nothing is printed) but is sloppy. Fix: `${CLAUDE_PROJECT_DIR:?}` inside the guard from finding 1, or `|| true` already covers the failure. No size cap either; the module caps the file, the hook does not.

## Checks against the ask
- Reads only the context file the brief names: yes. The command is a fixed string, `cat` of one path in quotes, so spaces in the path are safe (tried). The file's content is printed, never executed. Residual risk is findings 1 and 2.
- Cannot run anything else: yes. One hook, one `SessionStart` entry, one `command`, no matcher, no other event.
- No permission widened: yes. No `permissions`, no `allow` rule, no `defaultMode`, no bypass, no `disableAllHooks`, no `enableAllProjectMcpServers`, no `env`. The repo had no `.claude/settings.json` on main (4437ac3), so nothing existing is changed.
- Fails safe when the file is missing: yes. Missing file, unreadable path (a directory at that name) and unset variable all print nothing and exit 0 (tried).
- Nothing secret: yes. No token, e-mail, phone or key in the file; the only variable is the harness's own `CLAUDE_PROJECT_DIR`.
- Matches the module: parsed JSON of the PR file equals the output of `orchestrator/bin/factorycontext.py hook` on agency-plan `oracle/b01-brain`.
- Round 1 earned: the brief has "Done when"; the hand-over (agency-plan `oracle/b01-brain`, `.handover/b01-build.md`) has the test output and a self-check with limits. The hand-over says the hook is proven for the command only until this file lands and the live proof runs.
- Commit author is Jenga Labs <jenga-cloud@users.noreply.github.com>; no credit line.
- Not checked: the live proof (needs F05 admission), and whether the harness really passes `CLAUDE_PROJECT_DIR` to hook commands in a cloud session (the live proof covers it).

Tests: pass   (ran `bash orchestrator/tests/factory_context.sh` on agency-plan `oracle/b01-brain`: 31 passed, 0 failed, including `test_hook_text_matches_context`; ran the hook command by hand for missing file, present file, unset variable, path with spaces, symlink and directory; the inspector check on the PR is green and was not rerun)
Verdict: minors only
