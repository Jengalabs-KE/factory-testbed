"""Verdict job (verdict.yml, `workflow_run`, runs the default branch's copy of this file).

It holds a token that can write commit statuses, so it never runs code from the change. It:
- checks the triggering workflow is .github/workflows/check.yml in this repository;
- on `requested`, posts `pending` on the head commit, so an old green never looks current;
- on `completed`, reads the policy at the base and the base and head trees through the API, re-does every
  static check itself, takes only the run results (exit codes, output hash, test names) from check.yml's
  artifact as data, and posts `factory/inspect` (or `factory/post-merge` on main) on the head commit.
"""

import base64
import hashlib
import io
import json
import os
import re
import sys
import tarfile
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.append(HERE)

import driver  # noqa: E402
import summary  # noqa: E402
from common import GREEN, POLICY_PATH, RED, result  # noqa: E402

CHECK_PATH = ".github/workflows/check.yml"
INSPECT = "factory/inspect"
# Test-mode runs (pushes to oracle/plant-*, oracle/decoy-*) skip the PR-body checks, so they post under
# their own name: a test-mode green can never stand in for a PR's factory/inspect.
INSPECT_TEST = "factory/inspect-test"
POST_MERGE = "factory/post-merge"
TEST_PREFIXES = ("oracle/plant-", "oracle/decoy-")
HEX40 = re.compile(r"^[0-9a-f]{40}$")
MAX_ZIP = 20 * 1024 * 1024
MAX_TAR = 50 * 1024 * 1024
MAX_JSON = 5 * 1024 * 1024
MAX_NAMED = 20


class ApiError(Exception):
    pass


class Api:
    """The few GitHub REST calls the verdict needs, with urllib only."""

    def __init__(self, token, repo, base=None):
        self.token = token
        self.repo = repo
        self.base = (base or os.environ.get("GITHUB_API_URL") or "https://api.github.com").rstrip("/")

    def _open(self, method, url, body=None, accept="application/vnd.github+json", limit=MAX_JSON):
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(url, data=data, method=method)
        req.add_header("Accept", accept)
        req.add_header("X-GitHub-Api-Version", "2022-11-28")
        req.add_header("User-Agent", "factory-inspect-verdict")
        # Not sent on to a redirect (artifact and tarball downloads go to storage hosts).
        req.add_unredirected_header("Authorization", "Bearer " + self.token)
        if data is not None:
            req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                raw = resp.read(limit + 1)
                status = resp.status
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                return 404, None
            raise ApiError("%s %s: HTTP %s" % (method, url.split("?")[0], exc.code))
        except (urllib.error.URLError, OSError) as exc:
            raise ApiError("%s %s: %s" % (method, url.split("?")[0], exc))
        if len(raw) > limit:
            raise ApiError("%s %s: answer larger than %d bytes" % (method, url.split("?")[0], limit))
        return status, raw

    def get(self, path, **query):
        url = "%s/repos/%s/%s" % (self.base, self.repo, path.lstrip("/"))
        if query:
            url += "?" + urllib.parse.urlencode(query)
        status, raw = self._open("GET", url)
        return None if status == 404 else json.loads(raw.decode("utf-8"))

    def post(self, path, body):
        url = "%s/repos/%s/%s" % (self.base, self.repo, path.lstrip("/"))
        status, raw = self._open("POST", url, body)
        if status == 404:
            raise ApiError("POST %s: HTTP 404" % path)
        return json.loads(raw.decode("utf-8")) if raw else None

    def download(self, url, limit):
        status, raw = self._open("GET", url, accept="application/vnd.github+json", limit=limit)
        if status == 404:
            raise ApiError("download: HTTP 404")
        return raw

    def tarball(self, sha, limit=MAX_TAR):
        return self.download("%s/repos/%s/tarball/%s" % (self.base, self.repo, sha), limit)


def classify(event, repo, default_branch):
    """(mode, reason): mode is pr, test, main, fork or ignore."""
    run = event.get("workflow_run") or {}
    if run.get("path") != CHECK_PATH:
        return "ignore", "triggering workflow is %r, not %s" % (run.get("path"), CHECK_PATH)
    if (run.get("repository") or {}).get("full_name") != repo:
        return "ignore", "triggering run belongs to another repository"
    sha = run.get("head_sha") or ""
    if not HEX40.match(sha):
        return "ignore", "no head commit in the event"
    head_repo = (run.get("head_repository") or {}).get("full_name")
    kind = run.get("event")
    branch = run.get("head_branch") or ""
    if kind == "pull_request":
        if head_repo != repo:
            return "fork", "PR from %s: factory PRs come from branches of this repository" % head_repo
        return "pr", "pull request"
    if kind == "push" and head_repo == repo:
        if branch == default_branch:
            return "main", "push to %s" % default_branch
        if branch.startswith(TEST_PREFIXES):
            return "test", "push to test branch %s" % branch
    return "ignore", "event %s on %r is not inspected" % (kind, branch)


def _status(api, sha, context, state, description, target_url):
    api.post("statuses/" + sha, {
        "state": state, "context": context, "description": description[:140], "target_url": target_url,
    })


def _run_url():
    server = os.environ.get("GITHUB_SERVER_URL", "https://github.com")
    return "%s/%s/actions/runs/%s" % (server, os.environ.get("GITHUB_REPOSITORY", ""), os.environ.get("GITHUB_RUN_ID", "0"))


def newer_run_exists(api, run):
    """True if a later check.yml run for the same commit and event exists (its verdict wins)."""
    found = api.get("actions/workflows/check.yml/runs", head_sha=run["head_sha"], event=run.get("event"), per_page=50) or {}
    return any(isinstance(r, dict) and isinstance(r.get("id"), int) and r["id"] > run["id"] for r in found.get("workflow_runs", []))


def context_for(mode):
    return {"main": POST_MERGE, "test": INSPECT_TEST}.get(mode, INSPECT)


def open_pr_heads(api, sha, repo):
    """Numbers of open PRs in this repository whose head is exactly sha."""
    found = []
    for pr in api.get("commits/%s/pulls" % sha) or []:
        if isinstance(pr, dict) and pr.get("state") == "open" and (pr.get("head") or {}).get("sha") == sha \
                and ((pr.get("head") or {}).get("repo") or {}).get("full_name") == repo:
            found.append(pr.get("number"))
    return found


def fetch_artifact(api, run_id, sha=None):
    """check-result.json from the check run's newest artifact for this commit, as data (or None)."""
    listing = api.get("actions/runs/%d/artifacts" % run_id, name="check-result", per_page=100) or {}
    artifacts = [
        a for a in listing.get("artifacts", [])
        if isinstance(a, dict) and a.get("name") == "check-result" and not a.get("expired")
        and (sha is None or (a.get("workflow_run") or {}).get("head_sha") in (None, sha))
    ]
    if not artifacts:
        return None
    newest = max(artifacts, key=lambda a: (str(a.get("created_at") or ""), a.get("id") if isinstance(a.get("id"), int) else 0))
    raw = api.download(newest["archive_download_url"], MAX_ZIP)
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        for info in zf.infolist():
            if info.filename.rsplit("/", 1)[-1] == "check-result.json":
                if info.file_size > MAX_JSON:
                    return None
                data = json.loads(zf.read(info).decode("utf-8"))
                return data if isinstance(data, dict) else None
    return None


def extract_tarball(raw, dest):
    """Unpack a GitHub tarball as data: top folder dropped, links kept as `link:<target>` files, nothing else special."""
    total, count = 0, 0
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as tar:
        for member in tar:
            parts = member.name.split("/", 1)
            if len(parts) < 2 or not parts[1]:
                continue
            rel = parts[1]
            if rel.startswith("/") or ".." in rel.split("/"):
                raise ValueError("unsafe path in tarball: %r" % rel)
            target = os.path.join(dest, rel)
            count += 1
            if count > 5000:
                raise ValueError("more than 5000 entries in tarball")
            if member.isdir():
                os.makedirs(target, exist_ok=True)
                continue
            os.makedirs(os.path.dirname(target), exist_ok=True)
            if member.issym() or member.islnk():
                with open(target, "wb") as fh:
                    fh.write(b"link:" + member.linkname.encode("utf-8", "replace"))
                continue
            if not member.isfile():
                continue
            total += member.size
            if total > MAX_TAR:
                raise ValueError("tarball larger than %d bytes unpacked" % MAX_TAR)
            src = tar.extractfile(member)
            with open(target, "wb") as fh:
                fh.write(src.read())


def _blob_sha(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def commit_blobs(api, sha):
    """{path: (mode, blob hash)} for every file of a commit, from the git trees API. ValueError if it is not whole."""
    answer = api.get("git/trees/" + sha, recursive=1)
    if not isinstance(answer, dict) or not isinstance(answer.get("tree"), list):
        raise ValueError("no file list for commit %s" % sha[:12])
    if answer.get("truncated") is not False:
        raise ValueError("the file list for commit %s is not complete" % sha[:12])
    blobs = {}
    for entry in answer["tree"]:
        kind = entry.get("type") if isinstance(entry, dict) else None
        if kind in ("tree", "commit"):  # a folder, or a submodule (its files are in neither tarball nor checkout)
            continue
        if kind != "blob" or not all(isinstance(entry.get(k), str) for k in ("path", "mode", "sha")) or not HEX40.match(entry["sha"]):
            raise ValueError("the file list for commit %s has an entry that cannot be read" % sha[:12])
        blobs[entry["path"]] = (entry["mode"], entry["sha"])
    return blobs


def check_against_commit(api, sha, folder):
    """ValueError unless an extracted tarball holds exactly the commit's files.

    A tarball obeys .gitattributes in every folder: `export-ignore` leaves files out (even the .gitattributes
    itself), `export-subst` and line-ending attributes change content. The static rules would then not see the
    real change, so any difference is refused. The files are hashed whole: read_tree shortens large ones.
    """
    blobs = commit_blobs(api, sha)
    found, different = set(), []
    for dirpath, _dirnames, filenames in os.walk(folder):
        for name in filenames:
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, folder).replace(os.sep, "/")
            found.add(rel)
            if rel not in blobs:
                continue
            mode, want = blobs[rel]
            with open(full, "rb") as fh:
                data = fh.read()
            if mode == "120000":  # extract_tarball keeps a link as `link:<target>`; git hashes the target
                same = data.startswith(b"link:") and _blob_sha(data[len(b"link:"):]) == want
            else:
                same = _blob_sha(data) == want
            if not same:
                different.append(rel)
    problems = []
    for label, paths in (("missing", set(blobs) - found), ("different content", different), ("not in the commit", found - set(blobs))):
        if paths:
            named = ", ".join(repr(p) for p in sorted(paths)[:MAX_NAMED])
            more = " and %d more" % (len(paths) - MAX_NAMED) if len(paths) > MAX_NAMED else ""
            problems.append("%s: %s%s" % (label, named, more))
    if problems:
        raise ValueError("the tarball of %s does not match the commit (%s)" % (sha[:12], "; ".join(problems)))


def find_pr(api, run, repo):
    sha = run["head_sha"]
    candidates = api.get("commits/%s/pulls" % sha) or []
    numbers = [p.get("number") for p in candidates if isinstance(p, dict)]
    numbers += [p.get("number") for p in run.get("pull_requests") or [] if isinstance(p, dict)]
    for number in dict.fromkeys(n for n in numbers if isinstance(n, int)):
        pr = api.get("pulls/%d" % number)
        if pr and pr.get("state") == "open" and (pr.get("head") or {}).get("sha") == sha \
                and ((pr.get("head") or {}).get("repo") or {}).get("full_name") == repo:
            return pr
    return None


def inspect_change(api, run, mode, default_branch, repo, workdir):
    """The full verdict for a pr or test run. Returns the report."""
    sha = run["head_sha"]
    extra = []
    body = None
    if mode == "pr":
        pr = find_pr(api, run, repo)
        if not pr:
            return _short_report(mode, sha, [result("fresh", RED, "no open PR in this repository has head %s" % sha[:12])])
        body = pr.get("body") or ""
        base_ref = (pr.get("base") or {}).get("sha")
        if (pr.get("base") or {}).get("ref") != default_branch:
            extra.append(result("policy", RED, "PR targets %r, not %s: its base policy is not trusted" % ((pr.get("base") or {}).get("ref"), default_branch)))
            base_ref = (api.get("branches/" + default_branch) or {}).get("commit", {}).get("sha")
    else:
        base_ref = (api.get("branches/" + default_branch) or {}).get("commit", {}).get("sha")
    if not base_ref or not HEX40.match(base_ref):
        return _short_report(mode, sha, [result("policy", RED, "cannot find the base commit")])
    compare = api.get("compare/%s...%s" % (base_ref, sha)) or {}
    merge_base = (compare.get("merge_base_commit") or {}).get("sha")
    if not merge_base or not HEX40.match(merge_base):
        return _short_report(mode, sha, [result("policy", RED, "cannot find the merge base of %s and %s" % (base_ref[:12], sha[:12]))])

    policy_file = os.path.join(workdir, "policy.json")
    content = api.get("contents/" + POLICY_PATH, ref=base_ref)
    if content and content.get("encoding") == "base64":
        with open(policy_file, "wb") as fh:
            fh.write(base64.b64decode(content.get("content", "")))
    base_dir, head_dir = os.path.join(workdir, "base"), os.path.join(workdir, "head")
    os.makedirs(base_dir)
    os.makedirs(head_dir)
    try:
        extract_tarball(api.tarball(merge_base), base_dir)
        extract_tarball(api.tarball(sha), head_dir)
        check_against_commit(api, merge_base, base_dir)
        check_against_commit(api, sha, head_dir)
    except (ApiError, ValueError, tarfile.TarError, OSError) as exc:
        return _short_report(mode, sha, [result("protected_paths", RED, "cannot read the trees: %s" % exc)])

    artifact = fetch_artifact(api, run["id"], sha)
    if artifact is None:
        extra.append(result("check_command", RED, "check.yml run %s left no check-result artifact" % run["id"]))
        artifact = {}
    elif artifact.get("head_sha") != sha:
        extra.append(result("check_command", RED, "check results are for %r, not the head %s" % (str(artifact.get("head_sha"))[:12], sha[:12])))
        artifact = {}
    report = driver.inspect(
        base_dir, head_dir, policy_file=policy_file, mode=mode, body=body, head_sha=sha,
        base_sha=merge_base, merge_sha=artifact.get("merge_sha") if isinstance(artifact.get("merge_sha"), str) else None,
        run="none", run_results=artifact,
    )
    report["base_ref"] = base_ref
    report["results"] = extra + report["results"]
    return driver._finish(report)


def _short_report(mode, sha, results):
    report = {
        "inspector_version": driver.INSPECTOR_VERSION, "rule_versions": dict(driver.RULE_VERSIONS), "mode": mode,
        "head_sha": sha, "base_sha": None, "merge_sha": None, "results": results, "runs": {}, "hidden": None,
    }
    return driver._finish(report)


def post_merge(api, run, default_branch, repo):
    """Push to main: the check passed there, and the merged PR had a green verdict for its head."""
    sha = run["head_sha"]
    results = []
    compare = api.get("compare/%s...%s" % (sha, default_branch)) or {}
    if compare.get("status") not in ("identical", "ahead"):
        results.append(result("policy", RED, "%s is not on %s" % (sha[:12], default_branch)))
    artifact = fetch_artifact(api, run["id"], sha) or {}
    head = driver.clean_run((artifact.get("runs") or {}).get("head")) if artifact.get("head_sha") == sha else None
    if not head:
        results.append(result("check_command", RED, "no check result for %s" % sha[:12]))
    elif head["exit"] != 0:
        results.append(result("check_command", RED, "check command failed on %s (exit %s)" % (sha[:12], head["exit"])))
    else:
        results.append(result("check_command", GREEN, "check command passed on %s, %s tests" % (sha[:12], head["ran"])))
    for pr in api.get("commits/%s/pulls" % sha) or []:
        if not isinstance(pr, dict) or pr.get("merge_commit_sha") != sha:
            continue
        head_sha = (pr.get("head") or {}).get("sha")
        statuses = (api.get("commits/%s/status" % head_sha) or {}).get("statuses", []) if head_sha else []
        states = [s.get("state") for s in statuses if s.get("context") == INSPECT]
        if "success" not in states:
            results.append(result("fresh", RED, "PR #%s was merged without a green %s on its head %s" % (pr.get("number"), INSPECT, (head_sha or "?")[:12])))
        else:
            results.append(result("fresh", GREEN, "PR #%s had a green %s on its head" % (pr.get("number"), INSPECT)))
    report = _short_report("main", sha, results)
    report["runs"] = {"head": head} if head else {}
    return driver._finish(report)


def handle(event, api, repo, default_branch, workdir, run_url):
    """What to post; returns (context, state, description, report or None) or None for nothing."""
    run = event["workflow_run"]
    mode, reason = classify(event, repo, default_branch)
    action = event.get("action")
    print("verdict: %s, %s (action %s, run %s)" % (mode, reason, action, run.get("id")))
    if mode == "ignore":
        return None
    sha = run["head_sha"]
    context = context_for(mode)
    if mode == "test":
        heads = open_pr_heads(api, sha, repo)
        if heads:
            print("verdict: %s is the head of open PR %s; test mode posts nothing (the PR's own run decides)" % (sha[:12], heads))
            return None
    if mode == "fork":
        return context, "failure", "sha=%s out=none fork PR" % sha[:12], _short_report("pr", sha, [result("policy", RED, reason)])
    if action == "requested":
        current = api.get("actions/runs/%d" % run["id"]) or {}
        if current.get("status") == "completed":
            return None
        return context, "pending", "sha=%s out=pending" % sha[:12], None
    if action != "completed":
        return None
    if newer_run_exists(api, run):
        print("verdict: a newer check run exists for %s; its verdict will be posted" % sha[:12])
        return None
    if mode == "main":
        report = post_merge(api, run, default_branch, repo)
    else:
        report = inspect_change(api, run, mode, default_branch, repo, workdir)
    state = "success" if report["overall"] == GREEN else "failure"
    return context, state, report["status_description"], report


def main():
    with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as fh:
        event = json.load(fh)
    repo = os.environ["GITHUB_REPOSITORY"]
    default_branch = (event.get("repository") or {}).get("default_branch") or "main"
    api = Api(os.environ["GITHUB_TOKEN"], repo)
    # Statuses go out with the inspector App's token when verdict.yml could make one (environment
    # `inspector`, main only); the ruleset requires factory/inspect from that App. Without it, the
    # job's own token is the fallback, and the description says so.
    app_token = os.environ.get("INSPECTOR_APP_TOKEN") or ""
    status_api = Api(app_token, repo) if app_token else api
    via = "" if app_token else " fallback=actions-token"
    run_url = _run_url()
    with tempfile.TemporaryDirectory() as workdir:
        try:
            decided = handle(event, api, repo, default_branch, workdir, run_url)
        except Exception as exc:  # noqa: BLE001 - anything unexpected (MemoryError, an oversize zip) is red, never a stuck pending
            sha = (event.get("workflow_run") or {}).get("head_sha") or ""
            mode, _ = classify(event, repo, default_branch)
            if mode == "ignore" or not HEX40.match(sha):
                raise
            context = context_for("pr" if mode == "fork" else mode)
            report = _short_report(mode, sha, [result("policy", RED, "verdict could not finish: %s" % exc)])
            decided = (context, "failure", report["status_description"], report)
    if not decided:
        return 0
    context, state, description, report = decided
    description += via
    _status(status_api, event["workflow_run"]["head_sha"], context, state, description, run_url)
    print("verdict: posted %s %s %s" % (context, state, description))
    if report is not None:
        check_url = (event.get("workflow_run") or {}).get("html_url", "")
        text = summary.render(report).replace("## factory/inspect", "## " + context, 1)
        text += "\nCheck run (no write token): %s\n" % check_url
        if os.environ.get("GITHUB_STEP_SUMMARY"):
            with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as fh:
                fh.write(text)
        print(json.dumps(driver.public(report), indent=2, sort_keys=True))
    return 1 if state == "failure" else 0


if __name__ == "__main__":
    sys.exit(main())
