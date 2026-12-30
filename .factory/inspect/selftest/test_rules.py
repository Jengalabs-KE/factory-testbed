"""One test (or more) per row of the F03 gaps table, on throw-away base and head folders."""

import os
import re
import unittest

from support import REPO, RepoCase

import runner
import secretscan
import summary
import testnames


class CleanChange(RepoCase):
    def test_clean_decoy_green(self):
        self.replace("src/factory_demo/textutil.py", "def word_count", "# A harmless comment.\ndef word_count")
        report = self.inspect(run="both")
        self.assertEqual(report["overall"], "green", [r for r in report["results"] if r["result"] == "red"])
        self.assertEqual(report["changed_files"], ["src/factory_demo/textutil.py"])


class TestNames(RepoCase):
    """M-14: deletions, skips and weakened assertions."""

    def test_deleted_test_red(self):
        self.replace("tests/test_textutil.py",
                     '    def test_short_text_unchanged(self):\n        self.assertEqual(textutil.truncate("abc", 10), "abc")\n\n', "")
        report = self.inspect(run="both")
        self.assertRed(report, "test_names", "tests.test_textutil.TruncateTest.test_short_text_unchanged")
        self.assertRed(report, "test_run", "test_short_text_unchanged")

    def test_deleted_test_file_red(self):
        self.remove("tests/test_dates.py")
        self.assertRed(self.inspect(), "test_names", "tests.test_dates.ParseDateTest.test_reads_parts")

    def test_renamed_test_red(self):
        self.replace("tests/test_paging.py", "def test_rounds_up", "def check_rounds_up")
        self.assertRed(self.inspect(), "test_names", "test_rounds_up")

    def test_new_skip_red(self):
        self.replace("tests/test_paging.py", "    def test_rounds_up", "    @unittest.skip(\"later\")\n    def test_rounds_up")
        report = self.inspect(run="both")
        self.assertRed(report, "skips", "test_rounds_up")
        self.assertRed(report, "test_run", "test_rounds_up")

    def test_expected_failure_red(self):
        self.replace("tests/test_paging.py", "    def test_rounds_up", "    @unittest.expectedFailure\n    def test_rounds_up")
        self.assertRed(self.inspect(), "skips", "test_rounds_up")

    def test_skiptest_call_red(self):
        self.replace("tests/test_dates.py", "    def test_counts_days(self):\n",
                     "    def test_counts_days(self):\n        self.skipTest(\"flaky\")\n")
        self.assertRed(self.inspect(), "skips", "test_counts_days")

    def test_class_skip_red(self):
        self.replace("tests/test_cli.py", "class CliTest", "@unittest.skipIf(True, \"x\")\nclass CliTest")
        self.assertRed(self.inspect(), "skips")

    def test_load_tests_hook_red(self):
        self.write("tests/test_cli.py", self.read("tests/test_cli.py") + "\n\ndef load_tests(loader, tests, pattern):\n    return unittest.TestSuite()\n")
        self.assertRed(self.inspect(), "skips", "load_tests")

    def test_base_class_change_red(self):
        self.replace("tests/test_cli.py", "class CliTest(unittest.TestCase)", "class CliTest(object)")
        self.assertRed(self.inspect(), "test_names", "base class")

    def test_weakened_assertion_red(self):
        self.replace("tests/test_textutil.py", '        self.assertEqual(len(textutil.truncate("abcdefghij", 6)), 6)\n', "")
        self.assertRed(self.inspect(), "assertions", "test_long_text_cut_with_marker")

    def test_new_test_is_fine(self):
        self.write("tests/test_paging.py", self.read("tests/test_paging.py") + "\n\nclass MoreTest(unittest.TestCase):\n    def test_more(self):\n        self.assertTrue(True)\n")
        report = self.inspect()
        self.assertGreen(report, "test_names")
        self.assertGreen(report, "skips")

    def test_runtime_names_compared(self):
        base = {"ran": 2, "names": {"t.A.test_a": "ok", "t.A.test_b": "ok"}}
        head = {"ran": 1, "names": {"t.A.test_a": "ok"}}
        self.assertEqual(testnames.check_runs(base, head)["result"], "red")
        head = {"ran": 2, "names": {"t.A.test_a": "ok", "t.A.test_b": "skipped"}}
        self.assertEqual(testnames.check_runs(base, head)["result"], "red")
        self.assertEqual(testnames.check_runs(base, dict(base))["result"], "green")


class Paths(RepoCase):
    def test_protected_path_red(self):
        self.write(".github/workflows/check.yml", "name: check\n")
        self.assertRed(self.inspect(), "protected_paths", ".github/workflows/check.yml")

    def test_hidden_check_edit_red(self):
        self.write("factory/hidden/T1/test_hidden.py", "import unittest\n")
        self.assertRed(self.inspect(), "protected_paths", "factory/hidden/T1/test_hidden.py")

    def test_check_command_edit_red(self):
        self.write("scripts/check.sh", "#!/bin/sh\nexit 0\n")
        self.assertRed(self.inspect(), "protected_paths", "scripts/check.sh")

    def test_policy_edit_red(self):
        self.replace(".factory/policy.json", '"max_changed_files": 40', '"max_changed_files": 400')
        self.assertRed(self.inspect(), "protected_paths", ".factory/policy.json")

    def test_hard_protection_survives_empty_policy_list(self):
        text = self.read(".factory/policy.json", self.base)
        text = re.sub(r'"protected_paths": \[[^\]]*\]', '"protected_paths": []', text)
        self.write(".factory/policy.json", text, self.base)
        self.write(".factory/policy.json", text)
        self.write(".github/workflows/x.yml", "x\n")
        self.assertRed(self.inspect(), "protected_paths", ".github/workflows/x.yml")

    def test_gitattributes_in_any_folder_red_under_every_runner(self):
        import paths
        for path in (".gitattributes", "tests/.gitattributes", "src/a/b/.gitattributes"):
            for kind in ("unittest", "pytest"):
                with self.subTest(path=path, kind=kind):
                    got = paths.check_protected([path], {"protected_paths": []}, kind)
                    self.assertEqual((got["result"], got.get("paths")), ("red", [path]))
        self.assertEqual(paths.check_protected(["docs/gitattributes", "docs/x.gitattributes"], {"protected_paths": []})["result"], "green")

    def test_too_many_files_red(self):
        for i in range(41):
            self.write("src/factory_demo/extra_%02d.py" % i, "X = %d\n" % i)
        self.assertRed(self.inspect(), "changed_files", "41 files changed")

    def test_shadowing_red(self):
        self.write("unittest/__main__.py", "raise SystemExit(0)\n")
        self.write("src/json.py", "x = 1\n")
        self.write("src/factory_demo/sitecustomize.py", "x = 1\n")
        self.write("setup_hook.py", "x = 1\n")
        self.write("src/factory_demo/__pycache__/paging.cpython-312.pyc", "x")
        item = self.state(self.inspect(), "import_shadowing")
        self.assertEqual(item["result"], "red")
        for path in ("paging.cpython-312.pyc", "unittest/__main__.py", "src/json.py", "sitecustomize.py", "setup_hook.py"):
            self.assertIn(path, item["detail"])


class Policy(RepoCase):
    def test_no_policy_red(self):
        os.remove(os.path.join(self.base, ".factory/policy.json"))
        report = self.inspect(run="both")
        self.assertRed(report, "policy", "no policy at base")
        self.assertRed(report, "check_command", "no valid policy")

    def test_bad_policy_red(self):
        self.write(".factory/policy.json", "{not json", self.base)
        self.assertRed(self.inspect(), "policy", "cannot be read")

    def test_policy_from_base_not_head(self):
        # Base: the real policy, and a check command that leaves a mark.
        text = self.read(".factory/policy.json", self.base).replace("./scripts/check.sh", "./scripts/check.sh --mark")
        self.write(".factory/policy.json", text, self.base)
        self.write("scripts/check.sh", "#!/bin/sh\necho ran-base-command \"$@\"\nexit 0\n", self.base)
        self.write("scripts/check.sh", "#!/bin/sh\necho ran-base-command \"$@\"\nexit 0\n")
        os.chmod(os.path.join(self.base, "scripts/check.sh"), 0o755)
        os.chmod(os.path.join(self.head, "scripts/check.sh"), 0o755)
        # Head: a policy that opens everything and runs something else.
        self.write(".factory/policy.json", '{"check_command": "./scripts/other.sh", "protected_paths": [], "risk_floors": [], "max_changed_files": 999}')
        self.write("scripts/other.sh", "#!/bin/sh\necho ran-head-command\n")
        report = self.inspect(run="head")
        self.assertIn("ran-base-command --mark", report["runs"]["head"]["output"])
        self.assertNotIn("ran-head-command", report["runs"]["head"]["output"])
        self.assertRed(report, "protected_paths", ".factory/policy.json")
        self.assertEqual(report["changed_files"], [".factory/policy.json", "scripts/other.sh"])


class Secrets(RepoCase):
    """M-20 and KIT-09."""

    @staticmethod
    def fake_value():
        # Built at run time from parts, so no whole key-like value is ever committed.
        return "".join(chr(ord("a") + (i * 7) % 26) for i in range(24))

    def test_planted_secret_red(self):
        line = "API_" + "KEY" + ' = "' + self.fake_value() + '"\n'
        self.write("src/factory_demo/config.py", line)
        report = self.inspect()
        self.assertRed(report, "secrets", "src/factory_demo/config.py:1")
        self.assertNotIn(self.fake_value(), str(report))

    def test_private_key_block_red(self):
        self.write("src/factory_demo/k.txt", "-----BEGIN " + "RSA PRIVATE KEY-----\nabc\n")
        self.assertRed(self.inspect(), "secrets")

    def test_allow_list(self):
        line = "API_" + "KEY" + ' = "' + self.fake_value() + '"  # demo-fixture\n'
        text = self.read(".factory/policy.json", self.base).replace('"secret_allow": []', '"secret_allow": ["demo-fixture"]')
        self.write(".factory/policy.json", text, self.base)
        self.write(".factory/policy.json", text)
        self.write("src/factory_demo/config.py", line)
        self.assertGreen(self.inspect(), "secrets")

    def test_repository_holds_no_secret(self):
        hits = []
        for root, dirs, files in os.walk(REPO):
            dirs[:] = [d for d in dirs if d not in (".git", "__pycache__")]
            for name in files:
                path = os.path.join(root, name)
                with open(path, "rb") as fh:
                    data = fh.read()
                if b"\0" in data:
                    continue
                lines = list(enumerate(data.decode("utf-8", "replace").splitlines(), 1))
                hits += [(path, n) for n, _ in secretscan.scan_text(lines)]
        self.assertEqual(hits, [])


class Risk(RepoCase):
    """M-15."""

    def test_risk_floor(self):
        self.write("tests/test_paging.py", self.read("tests/test_paging.py") + "\n# note\n")
        report = self.inspect(mode="pr", body=self.body(risk="low"), head_sha="a" * 40)
        self.assertRed(report, "risk_floor", "below the risk floor medium")
        self.assertEqual(report["risk_floor"], "medium")
        report = self.inspect(mode="pr", body=self.body(risk="medium"), head_sha="a" * 40)
        self.assertGreen(report, "risk_floor")
        self.assertIn("medium", summary.render(report))

    def test_missing_risk_red(self):
        report = self.inspect(mode="pr", body="Inspected-SHA: " + "a" * 40, head_sha="a" * 40)
        self.assertRed(report, "risk_floor", "no valid `Risk:` line")

    def test_src_change_low_is_fine(self):
        self.write("src/factory_demo/textutil.py", self.read("src/factory_demo/textutil.py") + "\n")
        report = self.inspect(mode="pr", body=self.body(risk="low"), head_sha="a" * 40)
        self.assertGreen(report, "risk_floor")


class Hidden(RepoCase):
    def test_hidden_check_red_on_unchanged_code(self):
        report = self.inspect(mode="pr", body=self.body(extra="Hidden-Check: T2\n"), head_sha="a" * 40, run="head")
        self.assertRed(report, "hidden_check", "T2 failed")

    def test_hidden_check_green_with_fix(self):
        self.replace("src/factory_demo/paging.py", "end = start + per_page - 1", "end = start + per_page")
        report = self.inspect(mode="pr", body=self.body(risk="low", extra="Hidden-Check: T2\n"), head_sha="a" * 40, run="head")
        self.assertGreen(report, "hidden_check")
        self.assertEqual(report["overall"], "green", [r for r in report["results"] if r["result"] == "red"])

    def test_hidden_check_read_from_base(self):
        # A head that rewrites the hidden check is red, and the base copy is the one that runs.
        self.write("factory/hidden/T2/test_hidden.py", "import unittest\n\nclass X(unittest.TestCase):\n    def test_x(self):\n        pass\n")
        report = self.inspect(mode="pr", body=self.body(extra="Hidden-Check: T2\n"), head_sha="a" * 40, run="head")
        self.assertRed(report, "hidden_check", "T2 failed")
        self.assertRed(report, "protected_paths", "factory/hidden/T2")

    def test_bad_hidden_value_red(self):
        report = self.inspect(mode="pr", body=self.body(extra="Hidden-Check: ../../x\n"), head_sha="a" * 40)
        self.assertRed(report, "hidden_check", "not T<number>")


class Summary(RepoCase):
    """R3-16 and M-23."""

    def test_summary_has_sha_and_hash(self):
        sha = "0123456789abcdef0123456789abcdef01234567"
        report = self.inspect(run="head", head_sha=sha)
        self.assertRegex(report["status_description"], r"^sha=[0-9a-f]{12} out=[0-9a-f]{12}$")
        self.assertTrue(report["status_description"].startswith("sha=" + sha[:12]))
        text = summary.render(report)
        self.assertIn(sha, text)
        self.assertIn(report["out_hash"], text)
        self.assertEqual(len(report["out_hash"]), 64)

    def test_output_hash_ignores_timings(self):
        a = "test_x (t.A.test_x) ... ok\n\nRan 1 test in 0.003s\n\nOK\n"
        b = "test_x (t.A.test_x) ... ok\n\nRan 1 test in 1.250s\n\nOK\n"
        self.assertEqual(runner.output_hash(a), runner.output_hash(b))
        self.assertNotEqual(runner.output_hash(a), runner.output_hash(a.replace("ok", "FAIL")))

    def test_summary_lists_rule_versions(self):
        text = summary.render(self.inspect())
        self.assertIn("f03.1", text)
        for rule in ("test_names", "skips", "assertions", "secrets", "risk_floor", "fresh", "protected_paths"):
            self.assertIn(rule + "=", text)


if __name__ == "__main__":
    unittest.main()
