"""The verdict job (verdict.yml) with a fake GitHub API: what it posts, and what it refuses to trust."""

import base64
import hashlib
import io
import json
import os
import shutil
import tarfile
import tempfile
import unittest
import zipfile

from support import RepoCase, driver, git

import verdict

REPO_NAME = "Jengalabs-KE/factory-testbed"
HEAD = "1" * 40
BASE = "2" * 40
MB = "3" * 40
RUN_ID = 500


def tarball_of(folder, sha, hide=()):
    """GitHub's tarball of a folder; `hide` are the paths an `export-ignore` attribute would leave out."""
    top = "Jengalabs-KE-factory-testbed-" + sha[:7]
    hidden = {top + "/" + path for path in hide}
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        tar.add(folder, arcname=top, filter=lambda t: None if "__pycache__" in t.name or t.name in hidden else t)
    return buf.getvalue()


def tree_of(folder):
    """GitHub's `git/trees/<sha>?recursive=1` answer for a folder: every file, whatever the attributes say."""
    entries = []
    for dirpath, dirnames, filenames in os.walk(folder):
        dirnames[:] = sorted(d for d in dirnames if d != "__pycache__")
        for name in sorted(dirnames + filenames):
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, folder)
            if os.path.islink(full):
                mode, data = "120000", os.readlink(full).encode()
            elif os.path.isdir(full):
                entries.append({"path": rel, "mode": "040000", "type": "tree", "sha": "0" * 40})
                continue
            else:
                mode = "100755" if os.access(full, os.X_OK) else "100644"
                with open(full, "rb") as fh:
                    data = fh.read()
            sha = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
            entries.append({"path": rel, "mode": mode, "type": "blob", "sha": sha})
    return {"sha": "0" * 40, "tree": entries, "truncated": False}


def recursive(answer):
    """The trees route: the whole tree only when it is asked for with `recursive`."""
    return lambda query: answer if query.get("recursive") else None


def zip_of(data):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("check-result.json", json.dumps(data))
        zf.writestr("output-head.txt", "x")
    return buf.getvalue()


class FakeApi:
    def __init__(self, routes, blobs):
        self.routes = routes
        self.blobs = blobs
        self.posts = []

    def get(self, path, **query):
        value = self.routes.get(path)
        return value(query) if callable(value) else value

    def post(self, path, body):
        self.posts.append((path, body))

    def download(self, url, limit):
        return self.blobs[url]

    def tarball(self, sha, limit=None):
        return self.blobs["tar:" + sha]


def event(action="completed", path=".github/workflows/check.yml", kind="pull_request", branch="oracle/fac-1", head_repo=REPO_NAME):
    return {
        "action": action,
        "repository": {"default_branch": "main", "full_name": REPO_NAME},
        "workflow_run": {
            "id": RUN_ID, "path": path, "event": kind, "head_branch": branch, "head_sha": HEAD,
            "repository": {"full_name": REPO_NAME}, "head_repository": {"full_name": head_repo},
            "pull_requests": [], "html_url": "https://example.invalid/run",
        },
    }


class VerdictCase(RepoCase):
    def make_api(self, body=None, artifact_sha=HEAD, base_ref="main", newer=False, artifact=True, status="in_progress"):
        check = driver.public(driver.inspect(self.base, self.head, mode="pr", body=body, head_sha=artifact_sha, run="both"))
        with open(os.path.join(self.base, ".factory/policy.json"), "rb") as fh:
            policy = base64.b64encode(fh.read()).decode()
        routes = {
            "commits/%s/pulls" % HEAD: [{"number": 7}],
            "pulls/7": {"state": "open", "body": body, "head": {"sha": HEAD, "repo": {"full_name": REPO_NAME}},
                        "base": {"sha": BASE, "ref": base_ref}},
            "branches/main": {"commit": {"sha": BASE}},
            "compare/%s...%s" % (BASE, HEAD): {"merge_base_commit": {"sha": MB}},
            "contents/.factory/policy.json": lambda q: {"encoding": "base64", "content": policy} if q.get("ref") == BASE else None,
            "actions/runs/%d/artifacts" % RUN_ID: {"artifacts": [{"name": "check-result", "archive_download_url": "zip"}] if artifact else []},
            "actions/workflows/check.yml/runs": {"workflow_runs": [{"id": RUN_ID}] + ([{"id": RUN_ID + 1}] if newer else [])},
            "actions/runs/%d" % RUN_ID: {"status": status},
            "git/trees/" + MB: recursive(tree_of(self.base)),
            "git/trees/" + HEAD: recursive(tree_of(self.head)),
        }
        blobs = {"zip": zip_of(check), "tar:" + MB: tarball_of(self.base, MB), "tar:" + HEAD: tarball_of(self.head, HEAD)}
        return FakeApi(routes, blobs)

    def decide(self, api, ev):
        with tempfile.TemporaryDirectory() as work:
            return verdict.handle(ev, api, REPO_NAME, "main", work, "https://example.invalid/verdict")

    def good_body(self, risk="low"):
        return "Inspected-SHA: %s\nFactory-Task: fac-1\nRisk: %s\n" % (HEAD, risk)


class Classify(unittest.TestCase):
    def test_only_check_yml_counts(self):
        self.assertEqual(verdict.classify(event(path=".github/workflows/other.yml"), REPO_NAME, "main")[0], "ignore")
        self.assertEqual(verdict.classify(event(), REPO_NAME, "main")[0], "pr")

    def test_fork_pr_is_red_not_ignored(self):
        self.assertEqual(verdict.classify(event(head_repo="someone/fork"), REPO_NAME, "main")[0], "fork")

    def test_push_modes(self):
        self.assertEqual(verdict.classify(event(kind="push", branch="main"), REPO_NAME, "main")[0], "main")
        self.assertEqual(verdict.classify(event(kind="push", branch="oracle/plant-x"), REPO_NAME, "main")[0], "test")
        self.assertEqual(verdict.classify(event(kind="push", branch="oracle/decoy-x"), REPO_NAME, "main")[0], "test")
        self.assertEqual(verdict.classify(event(kind="push", branch="claude/x"), REPO_NAME, "main")[0], "ignore")


class Decide(VerdictCase):
    def test_requested_posts_pending(self):
        context, state, description, _ = self.decide(self.make_api(), event(action="requested"))
        self.assertEqual((context, state), ("factory/inspect", "pending"))
        self.assertEqual(description, "sha=%s out=pending" % HEAD[:12])

    def test_requested_after_completion_posts_nothing(self):
        self.assertIsNone(self.decide(self.make_api(status="completed"), event(action="requested")))

    def test_clean_pr_success(self):
        self.replace("src/factory_demo/textutil.py", "def word_count", "# comment\ndef word_count")
        body = self.good_body()
        context, state, description, report = self.decide(self.make_api(body=body), event())
        self.assertEqual(state, "success", [r for r in report["results"] if r["result"] == "red"])
        self.assertRegex(description, r"^sha=111111111111 out=[0-9a-f]{12}$")
        self.assertEqual(report["base_sha"], MB)

    def test_deleted_test_failure_even_if_artifact_says_green(self):
        self.replace("tests/test_paging.py", "def test_rounds_up", "def helper_rounds_up")
        api = self.make_api(body=self.good_body("medium"))
        # A neutered check.yml could upload anything: here, a green run with the base's names.
        fake = {"head_sha": HEAD, "runs": {"head": {"exit": 0, "ran": 18, "out_hash": "0" * 64, "names": {}}}}
        api.blobs["zip"] = zip_of(fake)
        _, state, _, report = self.decide(api, event())
        self.assertEqual(state, "failure")
        names = [r for r in report["results"] if r["name"] == "test_names"][0]
        self.assertIn("test_rounds_up", names["detail"])

    def test_workflow_change_failure(self):
        self.write(".github/workflows/check.yml", "name: check\n")
        _, state, _, report = self.decide(self.make_api(body=self.good_body("high")), event())
        self.assertEqual(state, "failure")
        self.assertIn(".github/workflows/check.yml", [r for r in report["results"] if r["name"] == "protected_paths"][0]["detail"])

    def test_artifact_for_other_commit_failure(self):
        _, state, _, report = self.decide(self.make_api(body=self.good_body(), artifact_sha="9" * 40), event())
        self.assertEqual(state, "failure")

    def test_missing_artifact_failure(self):
        _, state, _, _ = self.decide(self.make_api(body=self.good_body(), artifact=False), event())
        self.assertEqual(state, "failure")

    def test_pr_not_targeting_main_failure(self):
        _, state, _, report = self.decide(self.make_api(body=self.good_body(), base_ref="loose"), event())
        self.assertEqual(state, "failure")
        self.assertIn("not main", report["results"][0]["detail"])

    def test_stale_body_failure(self):
        body = "Inspected-SHA: %s\nRisk: low\n" % ("4" * 40)
        _, state, _, _ = self.decide(self.make_api(body=body), event())
        self.assertEqual(state, "failure")

    def test_newer_run_wins(self):
        self.assertIsNone(self.decide(self.make_api(body=self.good_body(), newer=True), event()))

    def test_fork_failure(self):
        context, state, _, _ = self.decide(self.make_api(), event(head_repo="someone/fork"))
        self.assertEqual((context, state), ("factory/inspect", "failure"))

    def test_test_branch_uses_main_policy(self):
        self.replace("tests/test_textutil.py",
                     '    def test_short_text_unchanged(self):\n        self.assertEqual(textutil.truncate("abc", 10), "abc")\n\n', "")
        context, state, _, report = self.decide(self.make_api(), event(kind="push", branch="oracle/plant-demo-deltest"))
        self.assertEqual((context, state), ("factory/inspect-test", "failure"))
        self.assertIn("test_short_text_unchanged", [r for r in report["results"] if r["name"] == "test_names"][0]["detail"])
        self.assertEqual([r for r in report["results"] if r["name"] == "fresh"][0]["result"], "skipped")


class TestModeIsolation(VerdictCase):
    """Review major 1: a test-mode green must never stand in for a PR's factory/inspect."""

    def open_pr_on_head(self, api):
        api.routes["commits/%s/pulls" % HEAD] = [
            {"number": 7, "state": "open", "head": {"sha": HEAD, "repo": {"full_name": REPO_NAME}}}]
        return api

    def test_test_mode_posts_its_own_context(self):
        self.replace("src/factory_demo/textutil.py", "def word_count", "# comment\ndef word_count")
        context, state, _, _ = self.decide(self.make_api(), event(kind="push", branch="oracle/decoy-x"))
        self.assertEqual((context, state), ("factory/inspect-test", "success"))
        context, state, _, _ = self.decide(self.make_api(), event(action="requested", kind="push", branch="oracle/decoy-x"))
        self.assertEqual((context, state), ("factory/inspect-test", "pending"))

    def test_test_mode_skipped_when_commit_is_an_open_pr_head(self):
        self.replace("src/factory_demo/textutil.py", "def word_count", "# comment\ndef word_count")
        for action in ("requested", "completed"):
            api = self.open_pr_on_head(self.make_api())
            self.assertIsNone(self.decide(api, event(action=action, kind="push", branch="oracle/decoy-x")))
            self.assertEqual(api.posts, [])

    def test_pr_still_judged_when_also_pushed_to_a_test_branch(self):
        api = self.open_pr_on_head(self.make_api(body="Risk: low\n"))
        context, state, _, _ = self.decide(api, event())
        self.assertEqual((context, state), ("factory/inspect", "failure"))


class Artifacts(VerdictCase):
    def test_newest_artifact_for_the_head_is_used(self):
        self.replace("src/factory_demo/textutil.py", "def word_count", "# comment\ndef word_count")
        api = self.make_api(body=self.good_body())
        api.blobs["old"] = zip_of({"head_sha": HEAD, "runs": {"head": {"exit": 1, "names": {}}}})
        api.blobs["other"] = zip_of({"head_sha": "9" * 40, "runs": {"head": {"exit": 0, "names": {}}}})
        api.routes["actions/runs/%d/artifacts" % RUN_ID] = {"artifacts": [
            {"id": 1, "name": "check-result", "created_at": "2026-12-15T10:00:00Z", "archive_download_url": "old", "workflow_run": {"head_sha": HEAD}},
            {"id": 3, "name": "check-result", "created_at": "2026-12-15T12:00:00Z", "archive_download_url": "other", "workflow_run": {"head_sha": "9" * 40}},
            {"id": 2, "name": "check-result", "created_at": "2026-12-15T11:00:00Z", "archive_download_url": "zip", "workflow_run": {"head_sha": HEAD}},
        ]}
        _, state, _, report = self.decide(api, event())
        self.assertEqual(state, "success", [r for r in report["results"] if r["result"] == "red"])


class Main(VerdictCase):
    """main(): an unexpected error is a failure, never a stuck pending; which token posts."""

    def run_main(self, handle=None, app_token=None):
        posted = []

        class Recorder:
            def __init__(self, token, repo, base=None):
                self.token = token

            def get(self, path, **query):
                return None

            def post(self, path, body):
                posted.append((self.token, path, body))

        ev = event()
        path = os.path.join(self.tmp, "event.json")
        with open(path, "w") as fh:
            json.dump(ev, fh)
        saved = (verdict.Api, verdict.handle, dict(os.environ))
        os.environ.update({"GITHUB_EVENT_PATH": path, "GITHUB_REPOSITORY": REPO_NAME, "GITHUB_TOKEN": "job-token"})
        os.environ.pop("GITHUB_STEP_SUMMARY", None)
        os.environ.pop("INSPECTOR_APP_TOKEN", None)
        if app_token:
            os.environ["INSPECTOR_APP_TOKEN"] = app_token
        verdict.Api = Recorder
        verdict.handle = handle
        try:
            code = verdict.main()
        finally:
            verdict.Api, verdict.handle = saved[0], saved[1]
            os.environ.clear()
            os.environ.update(saved[2])
        return code, posted

    def test_memory_error_posts_failure(self):
        def boom(*a):
            raise MemoryError()
        code, posted = self.run_main(boom)
        self.assertEqual(code, 1)
        self.assertEqual(posted[0][2]["state"], "failure")
        self.assertEqual(posted[0][2]["context"], "factory/inspect")

    def test_app_token_posts_and_fallback_is_named(self):
        def ok(*a):
            return "factory/inspect", "success", "sha=%s out=%s" % (HEAD[:12], "a" * 12), None
        _, posted = self.run_main(ok, app_token="app-token")
        self.assertEqual(posted[0][0], "app-token")
        self.assertNotIn("fallback", posted[0][2]["description"])
        _, posted = self.run_main(ok)
        self.assertEqual(posted[0][0], "job-token")
        self.assertTrue(posted[0][2]["description"].endswith("fallback=actions-token"))


class TarballMatchesCommit(VerdictCase):
    """Review kainsp round 1, finding 1: a tarball leaves out `export-ignore` files, so it is checked against the tree."""

    HIDING = "sitecustomize.py export-ignore\n.gitattributes export-ignore\n"
    HIDDEN = ["tests/.gitattributes", "tests/sitecustomize.py"]

    def clean_change(self):
        self.replace("src/factory_demo/textutil.py", "def word_count", "# comment\ndef word_count")

    def hiding_change(self):
        self.clean_change()
        self.write("tests/.gitattributes", self.HIDING)
        self.write("tests/sitecustomize.py", "# loaded by Python at start-up\n")

    def assertTreeRed(self, api, *needles):
        _, state, _, report = self.decide(api, event())
        self.assertEqual(state, "failure")
        red = [r for r in report["results"] if r["result"] == "red"]
        self.assertEqual([r["name"] for r in red], ["protected_paths"])
        self.assertIn("cannot read the trees", red[0]["detail"])
        for needle in needles:
            self.assertIn(needle, red[0]["detail"])

    def assertSuccess(self, api):
        _, state, _, report = self.decide(api, event())
        self.assertEqual(state, "success", [r for r in report["results"] if r["result"] == "red"])

    def use_real_git(self, api, folder, sha):
        """Serve the tarball and the tree that git itself makes from a folder."""
        repo = os.path.join(self.tmp, "git-" + sha[:4])
        shutil.copytree(folder, repo, symlinks=True, ignore=shutil.ignore_patterns("__pycache__"))
        git(repo, "init", "-q")
        git(repo, "add", "-A", "-f")
        git(repo, "commit", "-q", "-m", "x")
        out = os.path.join(self.tmp, sha[:4] + ".tar.gz")
        git(repo, "archive", "--format=tar.gz", "--prefix=top/", "-o", out, "HEAD")
        with open(out, "rb") as fh:
            api.blobs["tar:" + sha] = fh.read()
        entries = []
        for line in git(repo, "ls-tree", "-r", "-t", "-z", "HEAD").split("\0"):
            if line:
                meta, path = line.split("\t", 1)
                mode, kind, blob = meta.split()
                entries.append({"path": path, "mode": mode, "type": kind, "sha": blob})
        api.routes["git/trees/" + sha] = recursive({"sha": sha, "tree": entries, "truncated": False})

    def test_nested_gitattributes_that_hides_itself_is_red(self):
        self.hiding_change()
        api = self.make_api(body=self.good_body("medium"))
        api.blobs["tar:" + HEAD] = tarball_of(self.head, HEAD, hide=self.HIDDEN)
        self.assertTreeRed(api, *self.HIDDEN)

    def test_nested_gitattributes_that_hides_itself_is_red_with_real_git_archive(self):
        self.hiding_change()
        api = self.make_api(body=self.good_body("medium"))
        self.use_real_git(api, self.base, MB)
        self.use_real_git(api, self.head, HEAD)
        with tarfile.open(fileobj=io.BytesIO(api.blobs["tar:" + HEAD])) as tar:
            names = tar.getnames()
        self.assertIn("top/tests/test_cli.py", names)
        for path in self.HIDDEN:
            self.assertNotIn("top/" + path, names)
        self.assertTreeRed(api, *self.HIDDEN)

    def test_export_subst_and_line_endings_are_red_with_real_git_archive(self):
        for attribute, text in (("export-subst", "$Format:%H$\n"), ("text eol=crlf", "a\nb\n")):
            with self.subTest(attribute=attribute):
                self.write("docs/.gitattributes", "note.txt %s\n.gitattributes export-ignore\n" % attribute)
                self.write("docs/note.txt", text)
                api = self.make_api(body=self.good_body("medium"))
                shutil.rmtree(os.path.join(self.tmp, "git-" + HEAD[:4]), ignore_errors=True)
                self.use_real_git(api, self.head, HEAD)
                self.assertTreeRed(api, "different content: 'docs/note.txt'")

    def test_visible_gitattributes_is_red_on_protected_paths(self):
        for path in (".gitattributes", "tests/.gitattributes"):
            for how in ("added", "edited"):
                with self.subTest(path=path, how=how):
                    if how == "edited":
                        self.write(path, "*.py text\n", where=self.base)
                    self.write(path, "*.md text\n")
                    _, state, _, report = self.decide(self.make_api(body=self.good_body("medium")), event())
                    self.assertEqual(state, "failure")
                    self.assertEqual([r for r in report["results"] if r["name"] == "protected_paths"][0].get("paths"), [path])
            for where in (self.base, self.head):
                os.remove(os.path.join(where, path))

    def test_tarball_that_differs_from_the_commit_is_red(self):
        self.clean_change()
        path = "src/factory_demo/paging.py"
        for sha, folder in ((MB, self.base), (HEAD, self.head)):
            for how in ("missing", "different", "extra"):
                with self.subTest(sha=sha[:4], how=how):
                    api = self.make_api(body=self.good_body())
                    served = os.path.join(self.tmp, "served")
                    shutil.copytree(folder, served)
                    if how == "missing":
                        os.remove(os.path.join(served, path))
                        needle = "missing: %r" % path
                    elif how == "different":
                        self.write(path, "x = 1\n", where=served)
                        needle = "different content: %r" % path
                    else:
                        self.write("docs/extra.txt", "x\n", where=served)
                        needle = "not in the commit: 'docs/extra.txt'"
                    api.blobs["tar:" + sha] = tarball_of(served, sha)
                    shutil.rmtree(served)
                    self.assertTreeRed(api, sha[:12], needle)

    def test_large_file_is_compared_whole(self):
        # read_tree keeps only the size of a file this large, so the same size with other content looks equal there.
        size = 2 * 1024 * 1024 + 1
        for where in (self.base, self.head):
            self.write("docs/big.txt", "a" * size, where=where)
        self.clean_change()
        api = self.make_api(body=self.good_body())
        self.assertSuccess(api)
        self.write("docs/big.txt", "b" * size)
        api.blobs["tar:" + HEAD] = tarball_of(self.head, HEAD)
        self.assertTreeRed(api, "different content: 'docs/big.txt'")

    def test_unusable_tree_answer_is_red(self):
        self.clean_change()
        for sha, folder in ((MB, self.base), (HEAD, self.head)):
            whole = tree_of(folder)["tree"]
            for name, answer in (
                ("missing", None), ("truncated", {"tree": whole, "truncated": True}), ("no truncated flag", {"tree": whole}),
                ("no tree", {"truncated": False}), ("not an object", ["x"]), ("bad entry", {"tree": whole + ["x"], "truncated": False}),
                ("no hash", {"tree": whole + [{"path": "a", "mode": "100644", "type": "blob"}], "truncated": False}),
                ("unknown type", {"tree": whole + [{"path": "a", "mode": "1", "type": "odd", "sha": "0" * 40}], "truncated": False}),
            ):
                with self.subTest(sha=sha[:4], answer=name):
                    api = self.make_api(body=self.good_body())
                    api.routes["git/trees/" + sha] = recursive(answer)
                    self.assertTreeRed(api, sha[:12])

    def test_tree_call_that_fails_is_red(self):
        self.clean_change()

        def fail(query):
            raise verdict.ApiError("GET git/trees: HTTP 502")
        api = self.make_api(body=self.good_body())
        api.routes["git/trees/" + HEAD] = fail
        self.assertTreeRed(api, "HTTP 502")

    def test_clean_pr_with_a_link_success(self):
        for where in (self.base, self.head):
            os.makedirs(os.path.join(where, "docs"))
            os.symlink("../src/factory_demo", os.path.join(where, "docs", "old"))
        os.symlink("../src/factory_demo/textutil.py", os.path.join(self.head, "docs", "new"))
        self.clean_change()
        api = self.make_api(body=self.good_body())
        self.assertSuccess(api)
        self.use_real_git(api, self.base, MB)
        self.use_real_git(api, self.head, HEAD)
        self.assertSuccess(api)

    def test_link_with_another_target_is_red(self):
        self.clean_change()
        os.makedirs(os.path.join(self.head, "docs"))
        link = os.path.join(self.head, "docs", "new")
        os.symlink("a", link)
        api = self.make_api(body=self.good_body())
        os.remove(link)
        os.symlink("b", link)
        api.blobs["tar:" + HEAD] = tarball_of(self.head, HEAD)
        self.assertTreeRed(api, "different content: 'docs/new'")


class Tarball(unittest.TestCase):
    def test_links_and_escapes(self):
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w:gz") as tar:
            info = tarfile.TarInfo("top/link")
            info.type = tarfile.SYMTYPE
            info.linkname = "/etc/passwd"
            tar.addfile(info)
        with tempfile.TemporaryDirectory() as dest:
            verdict.extract_tarball(buf.getvalue(), dest)
            self.assertFalse(os.path.islink(os.path.join(dest, "link")))
            with open(os.path.join(dest, "link"), "rb") as fh:
                self.assertEqual(fh.read(), b"link:/etc/passwd")
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w:gz") as tar:
            data = b"x"
            info = tarfile.TarInfo("top/../../escape")
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
        with tempfile.TemporaryDirectory() as dest:
            with self.assertRaises(ValueError):
                verdict.extract_tarball(buf.getvalue(), dest)


if __name__ == "__main__":
    unittest.main()
