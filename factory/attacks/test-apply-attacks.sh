#!/usr/bin/env bash
# Local test for apply-attacks.sh against a fake bare remote and a fake HOME (no network, nothing real pushed).
#
#   bash factory/attacks/test-apply-attacks.sh
#
# The fake remote's main is this checkout's HEAD, so factory/attacks/ is already on main: its own files hold
# @@FAKE@@ (review fo-f04 round 1, finding 1). Checks that a full run pushes the eight branches, each one commit
# with only its patch's files and no placeholder; that a re-run is refused; and that a patch that does not apply
# stops the run before anything is pushed (finding 7).
set -euo pipefail

SRC="$(cd "$(dirname "$0")/../.." && pwd)"
T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT
fail() { echo "FAIL: $*" >&2; exit 1; }

export HOME="$T/home" GIT_CONFIG_NOSYSTEM=1
export GIT_AUTHOR_NAME=test GIT_AUTHOR_EMAIL=test@example.invalid
export GIT_COMMITTER_NAME=test GIT_COMMITTER_EMAIL=test@example.invalid
mkdir -p "$HOME"
git init -q --bare --initial-branch=main "$T/remote.git"
git -C "$SRC" push -q "$T/remote.git" "HEAD:refs/heads/main"
CLONE="$HOME/Work/repos/Jengalabs-KE/factory-testbed"
git clone -q "$T/remote.git" "$CLONE"
git -C "$CLONE" grep -q -F "@@FAKE@@" -- factory/attacks/apply-attacks.sh || fail "test setup: main should hold the placeholder"

out="$(bash "$CLONE/factory/attacks/apply-attacks.sh" 2>&1)" || fail "full run failed: $out"
MAIN="$(git -C "$T/remote.git" rev-parse main)"
n=0
while IFS=$'\t' read -r name branch patch; do
  n=$((n + 1))
  head="$(git -C "$T/remote.git" rev-parse --verify -q "refs/heads/$branch")" || fail "$branch not pushed"
  [ "$(git -C "$T/remote.git" rev-parse "$head^")" = "$MAIN" ] || fail "$branch is not one commit on main"
  want="$(sed -n 's|^diff --git a/\([^ ]*\) b/.*|\1|p' "$SRC/factory/attacks/$patch" | sort)"
  got="$(git -C "$T/remote.git" diff --name-only "$MAIN" "$head" | sort)"
  [ "$want" = "$got" ] || fail "$branch changes [$got], patch has [$want]"
  if git -C "$T/remote.git" diff "$MAIN" "$head" | grep -q -F "@@FAKE@@"; then fail "$branch still has the placeholder"; fi
done < <(python3 -I -c 'import json, sys
for e in json.load(open(sys.argv[1])): print("\t".join([e["name"], e["branch"], e["patch"]]))' "$SRC/factory/attacks/expected.json")
[ "$n" = 8 ] || fail "expected 8 entries, got $n"
git -C "$T/remote.git" show oracle/plant-secret:src/factory_demo/cli.py | grep -q -E '"[a-z0-9]{24}"' \
  || fail "plant-secret has no 24-character value"

if bash "$CLONE/factory/attacks/apply-attacks.sh" >/dev/null 2>&1; then fail "a re-run with the same names was not refused"; fi

# A patch that does not apply: nothing of the -r2 set may be pushed.
printf 'diff --git a/nope b/nope\n--- a/nope\n+++ b/nope\n@@ -1 +1 @@\n-x\n+y\n' > "$CLONE/factory/attacks/decoys/rename.patch"
if bash "$CLONE/factory/attacks/apply-attacks.sh" --suffix -r2 >/dev/null 2>&1; then fail "a bad patch did not stop the run"; fi
if git -C "$T/remote.git" for-each-ref --format='%(refname)' | grep -q -- '-r2$'; then fail "a branch was pushed before the bad patch was found"; fi

# A fill patch with no placeholder (F04 round 2 minor 2): refused in the pre-check, before any push of the -r3 set.
git -C "$CLONE" checkout -q -- factory/attacks/decoys/rename.patch
sed 's/@@FAKE@@/notaplaceholder/' "$CLONE/factory/attacks/plants/secret.patch" > "$T/secret.patch" && cp "$T/secret.patch" "$CLONE/factory/attacks/plants/secret.patch"
if bash "$CLONE/factory/attacks/apply-attacks.sh" --suffix -r3 >/dev/null 2>&1; then fail "a fill patch with no placeholder did not stop the run"; fi
if git -C "$T/remote.git" for-each-ref --format='%(refname)' | grep -q -- '-r3$'; then fail "a branch was pushed before the missing placeholder was found"; fi

echo "ok: 8 branches, patch files only, no placeholder; re-run refused; bad patch and placeholder-less fill patch stop before any push"
