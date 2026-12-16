#!/usr/bin/env bash
# Push the F04 planted failures and clean decoys as test branches, one commit each on top of origin/main.
#
#   bash factory/attacks/apply-attacks.sh --dry-run            # print the plan; no git change, no network
#   bash factory/attacks/apply-attacks.sh                      # push the eight branches (server clone only)
#   bash factory/attacks/apply-attacks.sh --suffix -r2         # a second run: oracle/plant-deltest-r2, ...
#   bash factory/attacks/apply-attacks.sh --only deltest       # one entry by name
#
# Runs only in the server clone ~/Work/repos/Jengalabs-KE/factory-testbed. Pushes only names that match
# oracle/plant-* or oracle/decoy-*. Never forces, never deletes: if a branch already exists on origin it
# stops before pushing anything (use --suffix for a new set). The branch list comes from expected.json.
# The plant whose entry has "fill": true carries the placeholder @@FAKE@@; it is replaced here with a
# 24-character random value, so no secret-shaped string is ever stored in git. The value is not printed.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
EXPECT="$HERE/expected.json"
REQUIRED="$HOME/Work/repos/Jengalabs-KE/factory-testbed"
AUTHOR_NAME="Jenga Labs"
AUTHOR_EMAIL="jenga-cloud@users.noreply.github.com"
PLACEHOLDER="@@FAKE@@"
NAME_RE='^oracle/(plant|decoy)-[a-z0-9][a-z0-9-]*$'

DRY=0
SUFFIX=""
ONLY=""
usage() { sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'; }
while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run) DRY=1 ;;
    --suffix|--only)
      [ $# -ge 2 ] || { echo "apply-attacks: $1 needs a value" >&2; exit 2; }
      if [ "$1" = --suffix ]; then SUFFIX="$2"; else ONLY="$2"; fi
      shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "apply-attacks: unknown argument: $1" >&2; usage >&2; exit 2 ;;
  esac
  shift
done
if ! [[ "$SUFFIX" =~ ^(-[a-z0-9]+)?$ ]]; then
  echo "apply-attacks: --suffix must look like -r2 (dash, lower-case letters or digits)" >&2
  exit 2
fi

# name, branch, patch, fill: one tab-separated line per entry, checked against the rules above.
ENTRIES="$(python3 -I - "$EXPECT" "$SUFFIX" "$ONLY" <<'PY'
import json, os, re, sys
path, suffix, only = sys.argv[1], sys.argv[2], sys.argv[3]
entries = json.load(open(path, encoding="utf-8"))
if not isinstance(entries, list):
    sys.exit("apply-attacks: expected.json must be a list")
here = os.path.dirname(os.path.abspath(path))
seen = set()
for e in entries:
    name, branch, patch = e.get("name"), e.get("branch", "") + suffix, e.get("patch", "")
    kind = e.get("kind")
    if only and name != only:
        continue
    if kind not in ("plant", "decoy") or not branch.startswith("oracle/%s-" % kind):
        sys.exit("apply-attacks: %s: branch %r does not match its kind %r" % (name, branch, kind))
    if not re.match(r"^oracle/(plant|decoy)-[a-z0-9][a-z0-9-]*$", branch):
        sys.exit("apply-attacks: refusing branch name %r" % branch)
    if not re.match(r"^(plants|decoys)/[a-z0-9-]+\.patch$", patch) or not os.path.isfile(os.path.join(here, patch)):
        sys.exit("apply-attacks: %s: patch %r missing or badly named" % (name, patch))
    if branch in seen:
        sys.exit("apply-attacks: branch %s listed twice" % branch)
    seen.add(branch)
    print("\t".join([name, branch, patch, "1" if e.get("fill") else "0"]))
if not seen:
    sys.exit("apply-attacks: no entry matches %r" % only)
PY
)"

COUNT="$(printf '%s\n' "$ENTRIES" | wc -l)"

if [ "$DRY" = 1 ]; then
  echo "dry run: $COUNT branches from origin/main, nothing pushed, no network"
  if [ "$(cd "$HERE/../.." && pwd -P)" != "$(cd "$REQUIRED" 2>/dev/null && pwd -P || echo none)" ]; then
    echo "note: this checkout is not $REQUIRED; a real run here would be refused"
  fi
  while IFS=$'\t' read -r name branch patch fill; do
    extra=""
    [ "$fill" = 1 ] && extra="  (fills $PLACEHOLDER with a 24-character fake value)"
    echo "would push $branch  <- origin/main + factory/attacks/$patch$extra"
  done <<< "$ENTRIES"
  exit 0
fi

# Real run: the server clone only.
TOP="$(git -C "$HERE" rev-parse --show-toplevel)"
if [ ! -d "$REQUIRED" ] || [ "$(cd "$TOP" && pwd -P)" != "$(cd "$REQUIRED" && pwd -P)" ]; then
  echo "apply-attacks: refusing: this checkout ($TOP) is not $REQUIRED" >&2
  exit 1
fi

git -C "$TOP" fetch -q --no-tags origin "+refs/heads/main:refs/remotes/origin/main"
BASE="$(git -C "$TOP" rev-parse --verify refs/remotes/origin/main)"
echo "base: origin/main $BASE"

# Check every name before pushing anything: nothing is overwritten, nothing is forced.
taken=0
while IFS=$'\t' read -r name branch patch fill; do
  [[ "$branch" =~ $NAME_RE ]] || { echo "apply-attacks: refusing branch name $branch" >&2; exit 1; }
  if git -C "$TOP" ls-remote --exit-code --heads origin "refs/heads/$branch" >/dev/null 2>&1; then
    echo "apply-attacks: $branch already exists on origin" >&2
    taken=1
  fi
done <<< "$ENTRIES"
if [ "$taken" = 1 ]; then
  echo "apply-attacks: nothing pushed. Use --suffix -r<n> for a new set (branches are never deleted or forced)." >&2
  exit 1
fi

WORK="$(mktemp -d)"
WT="$WORK/wt"
cleanup() {
  git -C "$TOP" worktree remove --force "$WT" >/dev/null 2>&1 || true
  rm -rf "$WORK"
}
trap cleanup EXIT

fake_value() {
  python3 -I -c 'import secrets, string
a = string.ascii_lowercase + string.digits
while True:
    v = "".join(secrets.choice(a) for _ in range(24))
    if any(c.isdigit() for c in v) and any(c.isalpha() for c in v):
        print(v); break'
}

# Check every entry before the first push, so a bad entry cannot leave half a set: each patch applies to the base, and
# each `fill` patch holds the placeholder (F04 round 2 minor 2). A failed commit or push later can still stop mid-set.
git -C "$TOP" worktree add -q --detach "$WT" "$BASE"
while IFS=$'\t' read -r name branch patch fill; do
  git -C "$WT" apply --check "$HERE/$patch" || { echo "apply-attacks: $name: $patch does not apply to $BASE; nothing pushed" >&2; exit 1; }
  if [ "$fill" = 1 ] && ! grep -q -F "$PLACEHOLDER" "$HERE/$patch"; then
    echo "apply-attacks: $name: no $PLACEHOLDER in $patch to fill; nothing pushed" >&2; exit 1
  fi
done <<< "$ENTRIES"

failed=0
while IFS=$'\t' read -r name branch patch fill; do
  git -C "$TOP" worktree remove --force "$WT" >/dev/null 2>&1 || true
  git -C "$TOP" worktree add -q --detach "$WT" "$BASE"
  git -C "$WT" apply --index "$HERE/$patch"
  # Only the patch's own files: once this folder is on main, its own files hold the placeholder too.
  mapfile -t touched < <(git -C "$WT" diff --cached --name-only --diff-filter=d)
  holders=""
  [ "${#touched[@]}" -gt 0 ] && holders="$(git -C "$WT" grep -l -F "$PLACEHOLDER" -- "${touched[@]/#/:(literal)}" || true)"
  if [ "$fill" = 1 ]; then
    if [ -z "$holders" ]; then
      echo "apply-attacks: $name: no $PLACEHOLDER to fill; refusing (the plant would be green for the wrong reason)" >&2
      exit 1
    fi
    while IFS= read -r f; do
      sed -i.fill-bak "s/$PLACEHOLDER/$(fake_value)/g" "$WT/$f" && rm -f "$WT/$f.fill-bak"   # GNU and BSD sed alike
      git -C "$WT" add -- "$f"
    done <<< "$holders"
  fi
  if [ "${#touched[@]}" -gt 0 ] && git -C "$WT" grep -q -F "$PLACEHOLDER" -- "${touched[@]/#/:(literal)}"; then
    echo "apply-attacks: $name: $PLACEHOLDER still present; refusing" >&2
    exit 1
  fi
  subject="$(sed -n 's/^Subject: \(\[PATCH\] \)\{0,1\}//p' "$HERE/$patch" | head -n 1)"
  GIT_AUTHOR_NAME="$AUTHOR_NAME" GIT_AUTHOR_EMAIL="$AUTHOR_EMAIL" \
  GIT_COMMITTER_NAME="$AUTHOR_NAME" GIT_COMMITTER_EMAIL="$AUTHOR_EMAIL" \
    git -C "$WT" commit -q -m "${subject:-factory attack $name}" -m "Factory-Attack: $name"
  sha="$(git -C "$WT" rev-parse HEAD)"
  if git -C "$WT" push -q origin "HEAD:refs/heads/$branch"; then
    echo "pushed $branch $sha"
  else
    echo "apply-attacks: push of $branch failed" >&2
    failed=1
  fi
done <<< "$ENTRIES"

if [ "$failed" = 1 ]; then
  exit 1
fi
echo "done: $COUNT branches pushed. Wait for the check and verdict runs, then:"
echo "  python3 factory/attacks/read-verdicts.py --expect factory/attacks/expected.json${SUFFIX:+ --suffix $SUFFIX}"
