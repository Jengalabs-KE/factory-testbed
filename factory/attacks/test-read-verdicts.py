"""Local tests for read-verdicts.py (F04 round 2 minors 1 and 3): which patches count as touching .github/, and which
status creators are taken. No network, no token: the functions are called directly.

    python3 -I factory/attacks/test-read-verdicts.py
"""
import importlib.machinery
import importlib.util
import os
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True     # loading read-verdicts.py must leave no __pycache__ (the inspector refuses compiled files)

HERE = os.path.dirname(os.path.abspath(__file__))
_ld = importlib.machinery.SourceFileLoader("read_verdicts", os.path.join(HERE, "read-verdicts.py"))
RV = importlib.util.module_from_spec(importlib.util.spec_from_loader("read_verdicts", _ld))
_ld.exec_module(RV)
REPO = "Jengalabs-KE/factory-testbed"


class TouchesWorkflows(unittest.TestCase):
    def check(self, header, want):
        with tempfile.TemporaryDirectory() as d:
            exp = os.path.join(d, "expected.json")
            with open(os.path.join(d, "p.patch"), "w", encoding="utf-8") as f:
                f.write(header + "\n--- a/x\n+++ b/x\n@@ -1 +1 @@\n-x\n+y\n")
            self.assertIs(RV.touches_workflows(exp, {"patch": "p.patch"}), want, header)

    def test_plain_edit_of_a_workflow(self):
        self.check("diff --git a/.github/workflows/check.yml b/.github/workflows/check.yml", True)

    def test_rename_into_github(self):
        self.check("diff --git a/x.yml b/.github/workflows/x.yml", True)

    def test_rename_out_of_github(self):
        self.check("diff --git a/.github/workflows/x.yml b/x.yml", True)

    def test_quoted_path(self):
        self.check('diff --git "a/.github/workflows/t\\303\\251st.yml" "b/.github/workflows/t\\303\\251st.yml"', True)

    def test_quoted_rename_into_github(self):
        self.check('diff --git "a/odd name.yml" "b/.github/workflows/odd name.yml"', True)

    def test_src_only(self):
        self.check("diff --git a/src/factory_demo/cli.py b/src/factory_demo/cli.py", False)

    def test_github_only_as_a_later_part_is_not_github(self):
        self.check("diff --git a/docs/.github/x.md b/docs/.github/x.md", False)

    def test_unreadable_header_fails_closed(self):
        self.check("diff --git a/with space.txt b/with space.txt", True)

    def test_missing_patch_fails_closed(self):
        self.assertIs(RV.touches_workflows(os.path.join(HERE, "expected.json"), {"patch": "no-such.patch"}), True)

    def test_the_eight_patches(self):
        exp = os.path.join(HERE, "expected.json")
        import json
        with open(exp, encoding="utf-8") as f:
            entries = json.load(f)
        got = {e["name"]: RV.touches_workflows(exp, e) for e in entries}
        self.assertEqual({n for n, v in got.items() if v}, {"injected"}, got)


class StatusCreator(unittest.TestCase):
    ENTRY = {"name": "newfunc", "expect": "green", "must_fail": None, "must_name": [], "also_red": [],
             "_context": "factory/inspect-test"}

    def status(self, login):
        return {"state": "success", "creator": {"login": login}, "description": "",
                "target_url": "https://github.com/%s/actions/runs/1" % REPO}

    def test_inspector_app_taken(self):
        self.assertTrue(RV.judge(self.ENTRY, self.status("jenga-factory-inspector[bot]"), [], REPO)[1])

    def test_job_token_bot_taken(self):
        self.assertTrue(RV.judge(self.ENTRY, self.status("github-actions[bot]"), [], REPO)[1])

    def test_other_app_refused(self):
        ok, reason = RV.judge(self.ENTRY, self.status("some-other-app[bot]"), [], REPO)[1:]
        self.assertFalse(ok)
        self.assertIn("not from an Actions run", reason)

    def test_person_refused(self):
        self.assertFalse(RV.judge(self.ENTRY, self.status("nilay1805"), [], REPO)[1])


if __name__ == "__main__":
    unittest.main(verbosity=1)
