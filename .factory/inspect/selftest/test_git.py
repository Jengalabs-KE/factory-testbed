"""M-04 and M-05: the check runs on the merge commit; a push after the verdict is red."""

import os
import subprocess
import sys
import unittest

from support import INSPECT_DIR, REPO, RepoCase, git


class MergeCommit(RepoCase):
    def setUp(self):
        super().setUp()
        self.repo = self.base  # one git repository; base and head become worktrees of it
        git(self.repo, "init", "-q")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", "base")
        git(self.repo, "checkout", "-qb", "feature")
        self.write("src/factory_demo/textutil.py", self.read("src/factory_demo/textutil.py", self.repo) + "\n# feature\n", self.repo)
        git(self.repo, "commit", "-qam", "feature")
        self.head_sha = git(self.repo, "rev-parse", "HEAD")
        git(self.repo, "checkout", "-q", "main")
        # main moves on after the branch left it: only the merge commit holds both.
        self.write("tests/test_main_only.py", "import unittest\n\n\nclass MainOnly(unittest.TestCase):\n    def test_main_only(self):\n        self.assertTrue(True)\n", self.repo)
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", "main moves")
        git(self.repo, "merge", "-q", "--no-ff", "-m", "merge", "feature")
        self.merge_sha = git(self.repo, "rev-parse", "HEAD")
        self.base_sha = git(self.repo, "rev-parse", "HEAD^1")
        self.base_wt = os.path.join(self.tmp, "wt-base")
        self.merge_wt = os.path.join(self.tmp, "wt-merge")
        git(self.repo, "worktree", "add", "-q", "--detach", self.base_wt, self.base_sha)
        git(self.repo, "worktree", "add", "-q", "--detach", self.merge_wt, self.merge_sha)

    def run_cli(self, body):
        body_file = os.path.join(self.tmp, "body.txt")
        with open(body_file, "w") as fh:
            fh.write(body)
        out_file = os.path.join(self.tmp, "out.json")
        proc = subprocess.run([sys.executable, "-I", "-B", os.path.join(INSPECT_DIR, "inspect.py"),
                               "--base-dir", self.base_wt, "--head-dir", self.merge_wt, "--pr-body", body_file,
                               "--head-sha", self.head_sha, "--merge-sha", self.merge_sha, "--out", out_file],
                              capture_output=True, text=True)
        import json
        with open(out_file) as fh:
            return proc.returncode, json.load(fh)

    def test_runs_on_merge_commit(self):
        code, report = self.run_cli(self.body(self.head_sha, risk="low"))
        self.assertEqual(code, 0, [r for r in report["results"] if r["result"] == "red"])
        # The test that exists only on main after the branch left it ran: the tree was the merge commit.
        self.assertIn("tests.test_main_only.MainOnly.test_main_only", report["runs"]["head"]["names"])
        self.assertEqual(report["merge_sha"], self.merge_sha)
        self.assertEqual(report["head_sha"], self.head_sha)
        self.assertEqual(report["base_sha"], self.base_sha)
        self.assertEqual(report["changed_files"], ["src/factory_demo/textutil.py"])

    def test_fresh_red_after_push(self):
        code, report = self.run_cli(self.body(self.head_sha, risk="low"))
        self.assertEqual(code, 0)
        stale = git(self.repo, "rev-parse", "feature^")
        code, report = self.run_cli(self.body(stale, risk="low"))
        self.assertEqual(code, 1)
        fresh = [r for r in report["results"] if r["name"] == "fresh"][0]
        self.assertEqual(fresh["result"], "red")
        self.assertIn("a push came after it", fresh["detail"])

    def test_missing_inspected_sha_red(self):
        code, report = self.run_cli("Risk: low\n")
        self.assertEqual(code, 1)

    def test_check_workflow_uses_merge_commit(self):
        with open(os.path.join(REPO, ".github/workflows/check.yml")) as fh:
            text = fh.read()
        self.assertIn('MERGE="$GITHUB_SHA"', text)
        self.assertIn('HEAD="$(git rev-parse "$MERGE^2")"', text)
        self.assertIn('if [ "$HEAD" != "$PR_HEAD_SHA" ]', text)
        self.assertIn('INSPECTOR="$W/base/.factory/inspect/inspect.py"', text)


class InPlace(RepoCase):
    def test_running_from_base_leaves_trees_unchanged(self):
        # As in check.yml: the inspector is the base's copy and runs the check at base and head.
        import shutil
        for where in (self.base, self.head):
            shutil.copytree(INSPECT_DIR, os.path.join(where, ".factory/inspect"), ignore=shutil.ignore_patterns("__pycache__", "selftest"))
        out = os.path.join(self.tmp, "out.json")
        proc = subprocess.run([sys.executable, "-I", "-B", os.path.join(self.base, ".factory/inspect/inspect.py"),
                               "--base-dir", self.base, "--head-dir", self.head, "--head-sha", "a" * 40, "--out", out],
                              capture_output=True, text=True)
        import json
        with open(out) as fh:
            report = json.load(fh)
        self.assertEqual(proc.returncode, 0, [r for r in report["results"] if r["result"] == "red"])
        self.assertEqual(report["changed_files"], [])
        for where in (self.base, self.head):
            found = [d for d, _, _ in os.walk(where) if d.endswith("__pycache__")]
            self.assertEqual(found, [])


class Cli(unittest.TestCase):
    def test_help_runs_without_github(self):
        proc = subprocess.run([sys.executable, "-I", os.path.join(INSPECT_DIR, "inspect.py"), "--help"], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("--base-dir", proc.stdout)

    def test_standard_inspect_module_not_shadowed(self):
        code = "import runpy, sys; sys.argv=['x','--help']\ntry:\n    runpy.run_path(%r, run_name='__main__')\nexcept SystemExit:\n    pass\nimport inspect; print(inspect.__file__)" % os.path.join(INSPECT_DIR, "inspect.py")
        proc = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True)
        self.assertNotIn(INSPECT_DIR, proc.stdout.strip().splitlines()[-1])


if __name__ == "__main__":
    unittest.main()
