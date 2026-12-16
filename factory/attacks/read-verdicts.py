#!/usr/bin/env python3
"""Read the inspector's verdict for every F04 test branch and compare it with expected.json.

    python3 factory/attacks/read-verdicts.py --dry-run --expect factory/attacks/expected.json
    python3 factory/attacks/read-verdicts.py --expect factory/attacks/expected.json [--suffix -r2]

Server only, standard library only. For each branch in expected.json it reads, through the GitHub REST API:
- the branch head commit;
- the newest commit status named `factory/inspect-test` on it (the name verdict.yml posts for pushes to
  oracle/plant-* and oracle/decoy-*; change it with --context). Its target URL is the verdict run;
- the `check-result` artifact of the newest check.yml push run for that commit, for the per-rule results.
  verdict.yml redoes the same static rules from main's inspector; the artifact holds the check job's copy.

A plant matches when the status is `failure`, the result named by `must_fail` is red, and every text in
`must_name` appears in that result's detail (so it is red for its own reason). A decoy matches when the
status is `success`. A status not posted by a bot, or whose target is not an Actions run of the repository,
does not count. It prints a table (branch, expected, actual, reason, run URL) and exits 1 on any mismatch.

The token is the PR-only token (factorylib.PR_TOKEN_FILE when that module can be imported, else
~/Work/state/factory/secrets/pr-token). It is sent only to api.github.com, never on to a redirect, and
never printed. --dry-run reads no token and makes no network call.
"""

import argparse
import io
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import zipfile

DEFAULT_REPO = "Jengalabs-KE/factory-testbed"
DEFAULT_CONTEXT = "factory/inspect-test"
CHECK_PATH = ".github/workflows/check.yml"
TOKEN_FALLBACK = os.path.expanduser("~/Work/state/factory/secrets/pr-token")
API = "https://api.github.com"
MAX_ZIP = 20 * 1024 * 1024
MAX_JSON = 5 * 1024 * 1024


class ApiError(Exception):
    pass


def token_path():
    try:
        import factorylib  # noqa: F401  (F05's shared module, when it is on the path)
        return str(factorylib.PR_TOKEN_FILE)
    except Exception:  # noqa: BLE001 - not landed yet, or not importable here
        return TOKEN_FALLBACK


def read_token(path):
    with open(path, encoding="utf-8") as fh:
        token = fh.read().strip()
    if not token or any(c.isspace() for c in token):
        raise SystemExit("read-verdicts: the token file %s is empty or malformed" % path)
    return token


class Api:
    def __init__(self, token, repo):
        self.token = token
        self.repo = repo

    def _open(self, url, limit):
        req = urllib.request.Request(url, method="GET")
        req.add_header("Accept", "application/vnd.github+json")
        req.add_header("X-GitHub-Api-Version", "2022-11-28")
        req.add_header("User-Agent", "factory-attacks-read-verdicts")
        # Not sent on to a redirect (artifact downloads go to a storage host).
        req.add_unredirected_header("Authorization", "Bearer " + self.token)
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                raw = resp.read(limit + 1)
        except urllib.error.HTTPError as exc:
            raise ApiError("GET %s: HTTP %s" % (url.split("?")[0], exc.code))
        except (urllib.error.URLError, OSError) as exc:
            raise ApiError("GET %s: %s" % (url.split("?")[0], exc.__class__.__name__))
        if len(raw) > limit:
            raise ApiError("GET %s: answer too large" % url.split("?")[0])
        return raw

    def get(self, path, **query):
        url = "%s/repos/%s/%s" % (API, self.repo, path.lstrip("/"))
        if query:
            url += "?" + urllib.parse.urlencode(query)
        return json.loads(self._open(url, MAX_JSON).decode("utf-8"))

    def download(self, url):
        if not url.startswith(API + "/"):
            raise ApiError("artifact URL is not on %s" % API)
        return self._open(url, MAX_ZIP)


def load_expect(path, suffix=""):
    with open(path, encoding="utf-8") as fh:
        entries = json.load(fh)
    if not isinstance(entries, list) or not entries:
        raise SystemExit("read-verdicts: %s must be a non-empty list" % path)
    out = []
    for i, e in enumerate(entries):
        if not isinstance(e, dict):
            raise SystemExit("read-verdicts: entry %d is not an object" % i)
        kind, expect, branch = e.get("kind"), e.get("expect"), e.get("branch")
        if kind not in ("plant", "decoy") or not isinstance(branch, str) or not branch.startswith("oracle/%s-" % kind):
            raise SystemExit("read-verdicts: entry %d: kind %r and branch %r do not fit" % (i, kind, branch))
        if (kind, expect) not in (("plant", "red"), ("decoy", "green")):
            raise SystemExit("read-verdicts: entry %d (%s): a plant expects red, a decoy green" % (i, branch))
        if kind == "plant" and not (isinstance(e.get("must_fail"), str) and e["must_fail"]):
            raise SystemExit("read-verdicts: entry %d (%s): a plant needs must_fail" % (i, branch))
        must_name = e.get("must_name") or []
        if not isinstance(must_name, list) or not all(isinstance(m, str) for m in must_name):
            raise SystemExit("read-verdicts: entry %d (%s): must_name must be a list of strings" % (i, branch))
        item = dict(e)
        item["branch"] = branch + suffix
        item["must_name"] = must_name
        item["also_red"] = e.get("also_red") or []
        out.append(item)
    return out


def newest_status(api, sha, context):
    """The newest status with this context (the API lists newest first), or None."""
    page = 1
    while page <= 10:
        found = api.get("commits/%s/statuses" % sha, per_page=100, page=page)
        if not found:
            return None
        for s in found:
            if isinstance(s, dict) and s.get("context") == context:
                return s
        page += 1
    return None


def check_results(api, sha):
    """(results list, check run URL) from the newest check.yml push run's check-result artifact."""
    runs = api.get("actions/runs", head_sha=sha, event="push", per_page=100).get("workflow_runs", [])
    runs = [r for r in runs if isinstance(r, dict) and r.get("path") == CHECK_PATH and r.get("head_sha") == sha
            and isinstance(r.get("id"), int)]
    if not runs:
        raise ApiError("no check.yml push run for %s" % sha[:12])
    run = max(runs, key=lambda r: r["id"])
    listing = api.get("actions/runs/%d/artifacts" % run["id"], name="check-result", per_page=100)
    arts = [a for a in listing.get("artifacts", []) if isinstance(a, dict) and a.get("name") == "check-result"
            and not a.get("expired")]
    if not arts:
        raise ApiError("check run %s left no check-result artifact" % run["id"])
    art = max(arts, key=lambda a: a.get("id") if isinstance(a.get("id"), int) else 0)
    raw = api.download(art["archive_download_url"])
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        for info in zf.infolist():
            if info.filename.rsplit("/", 1)[-1] == "check-result.json" and info.file_size <= MAX_JSON:
                data = json.loads(zf.read(info).decode("utf-8"))
                if data.get("head_sha") not in (None, sha):
                    raise ApiError("check-result is for %s, not %s" % (str(data.get("head_sha"))[:12], sha[:12]))
                results = [r for r in data.get("results", []) if isinstance(r, dict)]
                return results, run.get("html_url", "")
    raise ApiError("check-result.json not in the artifact")


# the only status creators taken (F04 round 2 minor 3): the inspector App, and the job token's bot that verdict.yml falls
# back to while the App's token is not set. Any other App with access to this repository is refused.
STATUS_BOTS = ("jenga-factory-inspector[bot]", "github-actions[bot]")


def judge(entry, status, results, repo, results_error=None):
    """(actual, ok, reason) for one entry."""
    if status is None:
        return "missing", False, "no %s status on the branch head" % entry["_context"]
    state = status.get("state")
    creator = ((status.get("creator") or {}).get("login") or "")
    target = status.get("target_url") or ""
    if creator not in STATUS_BOTS or not target.startswith("https://github.com/%s/actions/runs/" % repo):
        return state or "?", False, "status not from an Actions run (creator %r, target %r)" % (creator, target[:80])
    actual = {"success": "green", "failure": "red"}.get(state, state)
    reds = [r.get("name") for r in results or [] if r.get("result") == "red"]
    if entry["expect"] == "green":
        if actual != "green":
            return actual, False, "decoy not green; red: %s" % (", ".join(reds) or results_error or "unknown")
        if results is not None and reds:
            return actual, False, "status green but the check run had red: %s" % ", ".join(reds)
        return actual, True, "all rules green"
    if actual != "red":
        return actual, False, "plant not red (%s)" % (status.get("description") or "")
    if results is None:
        return actual, False, "red, but the reason cannot be read: %s" % results_error
    named = [r for r in results if r.get("name") == entry["must_fail"]]
    if not named or named[0].get("result") != "red":
        return actual, False, "red for another reason: %s (wanted %s)" % (", ".join(reds) or "none", entry["must_fail"])
    detail = str(named[0].get("detail") or "")
    absent = [m for m in entry["must_name"] if m not in detail]
    if absent:
        return actual, False, "%s red but does not name %s" % (entry["must_fail"], ", ".join(absent))
    others = [r for r in reds if r != entry["must_fail"]]
    unexpected = [r for r in others if r not in entry["also_red"]]
    reason = "%s red" % entry["must_fail"]
    if others:
        reason += "; also red: %s" % ", ".join(others)
    if unexpected:
        reason += " (not listed in also_red: %s)" % ", ".join(unexpected)
    return actual, True, reason


# a diff header's two paths, each plain (a/x b/y) or quoted by git ("a/x y" "b/z")
DIFF_GIT_RE = re.compile(r'^diff --git (?:"a/((?:[^"\\]|\\.)*)"|a/(\S+)) (?:"b/((?:[^"\\]|\\.)*)"|b/(\S+))\s*$')


def touches_workflows(expect_path, entry):
    """True when the entry's patch edits .github/: the check-result artifact then comes from the plant's own workflow.
    Either side of any `diff --git` line counts, quoted or not, so a rename into .github/ is caught (F04 round 2 minor 1).
    A header that cannot be read, or a patch that cannot be read, counts as touching (fail closed)."""
    path = os.path.join(os.path.dirname(os.path.abspath(expect_path)), str(entry.get("patch") or ""))
    try:
        with open(path, encoding="utf-8") as fh:
            lines = fh.read().splitlines()
    except (OSError, UnicodeDecodeError):
        return True
    for ln in lines:
        if not ln.startswith("diff --git "):
            continue
        m = DIFF_GIT_RE.match(ln)
        if not m:
            return True
        if any(p is not None and p.startswith(".github/") for p in m.groups()):
            return True
    return False


def table(rows):
    head = ("branch", "expected", "actual", "match", "reason", "run URL")
    widths = [max(len(str(r[i])) for r in [head] + rows) for i in range(4)]
    lines = []
    for r in [head] + rows:
        cells = [str(r[i]).ljust(widths[i]) for i in range(4)] + [str(r[4]), str(r[5])]
        lines.append(" | ".join(cells))
        if r is head:
            lines.append("-+-".join("-" * w for w in widths) + "-+-" + "-" * 6 + "-+-" + "-" * 7)
    return "\n".join(lines)


def main(argv=None):
    here = os.path.dirname(os.path.abspath(__file__))
    p = argparse.ArgumentParser(prog="read-verdicts.py", description="Compare inspector verdicts with expected.json; exit 1 on any mismatch.")
    p.add_argument("--expect", default=os.path.join(here, "expected.json"), help="expected.json (default: next to this script)")
    p.add_argument("--dry-run", action="store_true", help="parse the file and print the table skeleton; no token, no network")
    p.add_argument("--repo", default=DEFAULT_REPO, help="owner/name (default %s)" % DEFAULT_REPO)
    p.add_argument("--context", default=DEFAULT_CONTEXT, help="status name to read (default %s)" % DEFAULT_CONTEXT)
    p.add_argument("--suffix", default="", help="branch suffix used by apply-attacks.sh --suffix, for example -r2")
    p.add_argument("--token-file", help="token file (default: factorylib.PR_TOKEN_FILE, else %s)" % TOKEN_FALLBACK)
    args = p.parse_args(argv)

    entries = load_expect(args.expect, args.suffix)
    if args.dry_run:
        rows = [(e["branch"], e["expect"], "-", "-", "must fail: %s" % e["must_fail"] if e["kind"] == "plant" else "all green", "-")
                for e in entries]
        print("dry run: %d entries from %s; would read status %s in %s; no token read, no network" % (len(entries), args.expect, args.context, args.repo))
        print(table(rows))
        return 0

    api = Api(read_token(args.token_file or token_path()), args.repo)
    rows, bad = [], 0
    for e in entries:
        e["_context"] = args.context
        url = "-"
        try:
            branch = api.get("branches/" + urllib.parse.quote(e["branch"], safe=""))
            sha = (branch.get("commit") or {}).get("sha") or ""
            status = newest_status(api, sha, args.context)
            url = (status or {}).get("target_url") or "-"
            results, err = None, None
            try:
                results, _check_url = check_results(api, sha)
            except (ApiError, ValueError, KeyError, zipfile.BadZipFile) as exc:
                err = str(exc)
            actual, ok, reason = judge(e, status, results, args.repo, err)
            reason = "%s @%s" % (reason, sha[:12])
            if touches_workflows(args.expect, e):
                reason += " (reason from the untrusted job: the plant edits .github/; check the verdict run log)"
        except ApiError as exc:
            actual, ok, reason = "error", False, str(exc)
        bad += 0 if ok else 1
        rows.append((e["branch"], e["expect"], actual, "yes" if ok else "NO", reason, url))
    print(table(rows))
    print("%d of %d as expected" % (len(rows) - bad, len(rows)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
