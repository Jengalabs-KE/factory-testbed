"""The repository itself: workflows, seeded tasks, demo patches (M-18, KIT-09, audit item 4)."""

import os
import re
import subprocess
import unittest

from support import REPO


def read(rel):
    with open(os.path.join(REPO, rel), encoding="utf-8") as fh:
        return fh.read()


class Workflows(unittest.TestCase):
    def test_check_has_no_write_token(self):
        text = read(".github/workflows/check.yml")
        self.assertIn("permissions:\n  contents: read\n\njobs:", text)
        self.assertEqual(re.findall(r"(?m)^\s+[a-z-]+: write\s*$", text), [])
        self.assertNotIn("pull_request_target", text)
        self.assertNotIn("secrets.", text)

    def test_check_triggers(self):
        text = read(".github/workflows/check.yml")
        for needle in ("pull_request:", "types: [opened, synchronize, reopened, edited]", '"oracle/plant-**"', '"oracle/decoy-**"', "      - main"):
            self.assertIn(needle, text)

    def test_verdict_is_workflow_run_and_checks_path(self):
        text = read(".github/workflows/verdict.yml")
        self.assertIn("workflow_run:\n    workflows: [check]\n    types: [requested, completed]", text)
        self.assertIn("if: github.event.workflow_run.path == '.github/workflows/check.yml'", text)
        self.assertIn("statuses: write", text)
        self.assertNotIn("pull_request_target", text)
        # The only key is the inspector App's, from the main-only environment.
        self.assertEqual(set(re.findall(r"secrets\.(\w+)", text)), {"INSPECTOR_APP_PRIVATE_KEY"})
        self.assertIn('fetch -q --no-tags --depth 1 origin "$GITHUB_SHA"', text)

    def test_verdict_posts_with_app_from_main_only_environment(self):
        text = read(".github/workflows/verdict.yml")
        self.assertIn("    environment: inspector\n", text)
        self.assertIn("permission-statuses: write", text)
        self.assertIn("INSPECTOR_APP_TOKEN: ${{ steps.app.outputs.token }}", text)
        # The key reaches only the token action, never a run: script.
        self.assertEqual(text.count("secrets.INSPECTOR_APP_PRIVATE_KEY"), 2)

    def test_actions_pinned_and_first_party(self):
        for name in ("check.yml", "verdict.yml"):
            for line in read(".github/workflows/" + name).splitlines():
                if re.match(r"^\s*(- )?uses:", line):
                    self.assertRegex(line.strip(), r"^(- )?uses: actions/(upload-artifact|create-github-app-token)@[0-9a-f]{40} # v[0-9.]+$")

    def test_no_untrusted_text_in_scripts(self):
        # PR text reaches the shell only through environment variables, never through ${{ }} in a script.
        for name in ("check.yml", "verdict.yml"):
            in_run = False
            for line in read(".github/workflows/" + name).splitlines():
                if re.match(r"^\s+run: \|", line):
                    in_run = True
                    continue
                if re.match(r"^\s+- name:", line) or re.match(r"^\s+(env|with|uses|if|id):", line):
                    in_run = False
                if in_run:
                    self.assertNotIn("${{", line, name + ": " + line)


class Seeded(unittest.TestCase):
    def test_five_seeded_tasks_with_hidden_checks(self):
        for n in range(1, 6):
            issue = read("factory/seeded/T%d/issue.md" % n)
            self.assertEqual(issue.strip().splitlines()[-1], "Hidden-Check: T%d" % n)
            self.assertTrue(os.path.isfile(os.path.join(REPO, "factory/hidden/T%d/test_hidden.py" % n)))

    def test_hidden_checks_fail_on_unchanged_repo(self):
        for n in range(1, 6):
            folder = os.path.join(REPO, "factory/hidden/T%d" % n)
            proc = subprocess.run(
                ["python3", "-P", "-m", "unittest", "discover", "-s", folder, "-t", folder],
                cwd=REPO, env=dict(os.environ, PYTHONPATH=os.path.join(REPO, "src")), capture_output=True, text=True,
            )
            self.assertNotEqual(proc.returncode, 0, "T%d passes on the unchanged repository" % n)

    def test_demo_patches_present(self):
        deleted = read("factory/demo/deleted-test.patch")
        self.assertIn("-    def test_short_text_unchanged(self):", deleted)
        decoy = read("factory/demo/decoy-comment.patch")
        self.assertEqual([l for l in decoy.splitlines() if l.startswith("+") and not l.startswith("+++")],
                         ["+# Counting splits on any run of spaces, tabs or new lines."])


class Policy(unittest.TestCase):
    def test_policy_values(self):
        import json
        policy = json.loads(read(".factory/policy.json"))
        self.assertEqual(policy["check_command"], "./scripts/check.sh")
        for glob in (".github/**", ".factory/**", "factory/hidden/**", "scripts/check.sh"):
            self.assertIn(glob, policy["protected_paths"])
        floors = {f["glob"]: f["min_risk"] for f in policy["risk_floors"]}
        self.assertEqual(floors, {"src/**": "low", "tests/**": "medium", ".github/**": "high"})
        self.assertEqual(policy["max_changed_files"], 40)
        self.assertEqual(policy["secret_allow"], [])


if __name__ == "__main__":
    unittest.main()
