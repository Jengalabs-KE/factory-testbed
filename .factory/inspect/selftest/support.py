"""Throw-away repositories for the self-tests."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

SELFTEST = os.path.dirname(os.path.abspath(__file__))
INSPECT_DIR = os.path.dirname(SELFTEST)
REPO = os.path.dirname(os.path.dirname(INSPECT_DIR))
if INSPECT_DIR not in sys.path:
    sys.path.append(INSPECT_DIR)

import driver  # noqa: E402

# The parts of the real repository a base needs: demo code, tests, check command, policy.
BASE_PARTS = ["src", "tests", "scripts", ".factory/policy.json", "factory/hidden"]


def git(cwd, *args):
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid")
    out = subprocess.run(["git", "-C", cwd, "-c", "init.defaultBranch=main", "-c", "commit.gpgsign=false"] + list(args),
                         capture_output=True, text=True, env=env)
    if out.returncode != 0:
        raise RuntimeError("git %s: %s" % (" ".join(args), out.stderr))
    return out.stdout.strip()


class RepoCase(unittest.TestCase):
    """Each test gets a base folder copied from this repository and a head folder to change."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="fi-selftest-")
        self.base = os.path.join(self.tmp, "base")
        self.head = os.path.join(self.tmp, "head")
        os.makedirs(self.base)
        for part in BASE_PARTS:
            src = os.path.join(REPO, part)
            dst = os.path.join(self.base, part)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            if os.path.isdir(src):
                shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__"))
            else:
                shutil.copy2(src, dst)
        shutil.copytree(self.base, self.head)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write(self, rel, text, where=None):
        path = os.path.join(where or self.head, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)

    def read(self, rel, where=None):
        with open(os.path.join(where or self.head, rel), encoding="utf-8") as fh:
            return fh.read()

    def replace(self, rel, old, new):
        text = self.read(rel)
        self.assertIn(old, text)
        self.write(rel, text.replace(old, new, 1))

    def remove(self, rel):
        os.remove(os.path.join(self.head, rel))

    def body(self, head_sha=None, risk="medium", extra=""):
        return "Inspected-SHA: %s\nFactory-Task: fac-1\nRisk: %s\n%s" % (head_sha or "a" * 40, risk, extra)

    def inspect(self, **kw):
        kw.setdefault("run", "none")
        return driver.inspect(self.base, self.head, **kw)

    def state(self, report, name):
        found = [r for r in report["results"] if r["name"] == name]
        self.assertEqual(len(found), 1, name)
        return found[0]

    def assertRed(self, report, name, text=None):
        item = self.state(report, name)
        self.assertEqual(item["result"], "red", item)
        self.assertEqual(report["overall"], "red")
        if text:
            self.assertIn(text, item["detail"])

    def assertGreen(self, report, name):
        item = self.state(report, name)
        self.assertEqual(item["result"], "green", item)
