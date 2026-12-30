"""P01, end to end on a small pytest repository (selftest/pytest_sample) with a real pytest. These need pytest in the
interpreter that runs the self-tests; without it they skip with a message (the testbed's own check has none, so the
stdlib-only tests in test_pytest_parse.py are what it keeps running). Command used in the build session, in a scratch
venv with `pip install pytest`:

    python -m unittest discover -s .factory/inspect/selftest -p "test_pytest_e2e.py" -v
"""

import importlib.util
import json
import os
import shutil
import sys
import tempfile
import unittest

from support import SELFTEST, RepoCase  # noqa: F401

import driver

HAVE_PYTEST = importlib.util.find_spec("pytest") is not None
SAMPLE = os.path.join(SELFTEST, "pytest_sample")


@unittest.skipUnless(HAVE_PYTEST, "pytest is not installed in this interpreter: the end-to-end pytest cases need it")
class PytestRepo(RepoCase):
    """A base copied from pytest_sample with runner "pytest", and a head to plant each case on."""

    command = None

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="fi-pytest-")
        self.base = os.path.join(self.tmp, "base")
        self.head = os.path.join(self.tmp, "head")
        shutil.copytree(SAMPLE, self.base, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
        self.set_policy(self.command or "%s -m pytest -v -p no:cacheprovider tests" % sys.executable)
        shutil.copytree(self.base, self.head)

    def set_policy(self, command, runner="pytest"):
        policy = {"check_command": command, "protected_paths": [".github/**", ".factory/**", "factory/hidden/**"],
                  "risk_floors": [{"glob": "tests/**", "min_risk": "medium"}], "secret_allow": [], "max_changed_files": 40}
        if runner:
            policy["runner"] = runner
        self.write(".factory/policy.json", json.dumps(policy), self.base)

    def run_both(self, **kw):
        return self.inspect(run="both", mode="test", **kw)

    def checks(self, report):
        return {r["name"]: r["result"] for r in report["results"]}


class Baseline(PytestRepo):
    def test_unchanged_head_green(self):
        report = self.run_both()
        got = self.checks(report)
        self.assertEqual(got["check_command"], "green", report["results"])
        self.assertEqual(got["test_run"], "green")
        self.assertEqual(got["test_names"], "green")
        self.assertEqual(report["runs"]["head"]["ran"], 5)

    def test_new_plain_test_is_green(self):
        self.write("tests/test_calc.py", self.read("tests/test_calc.py") + "\n\ndef test_new_plain():\n    assert add(2, 2) == 4\n")
        report = self.run_both()
        self.assertEqual(report["runs"]["head"]["ran"], 6)
        for name in ("test_names", "skips", "assertions", "check_command", "test_run"):
            self.assertEqual(self.checks(report)[name], "green", (name, report["results"]))

    def test_removed_test_is_red(self):
        self.replace("tests/test_calc.py", "def test_add():\n    assert add(1, 2) == 3\n\n\n", "")
        report = self.run_both()
        self.assertEqual(self.checks(report)["test_names"], "red")
        self.assertEqual(self.checks(report)["test_run"], "red")

    def test_removed_parameter_is_found_by_the_run(self):
        self.replace("tests/test_calc.py", "[(1, 1, 2), (2, 2, 4)]", "[(1, 1, 2)]")
        report = self.run_both()
        self.assertEqual(self.checks(report)["test_names"], "green")       # the static scan cannot expand parameters
        got = self.state(report, "test_run")
        self.assertEqual(got["result"], "red")
        self.assertIn("test_add_param[2-2-4]", got["detail"])

    def test_each_new_skip_is_red(self):
        marks = {
            "skip": ("@pytest.mark.skip(reason='later')\n", ""),
            "skipif": ("@pytest.mark.skipif(True, reason='later')\n", ""),
            "xfail": ("@pytest.mark.xfail(strict=False)\n", ""),
            "importorskip": ("", "    pytest.importorskip('no_such_module_here')\n"),
            "pytest.skip()": ("", "    pytest.skip('later')\n"),
        }
        for label, (decorator, call) in marks.items():
            with self.subTest(label):
                shutil.rmtree(self.head)
                shutil.copytree(self.base, self.head)
                self.replace("tests/test_calc.py", "def test_add():\n    assert add(1, 2) == 3\n",
                             decorator + "def test_add():\n" + call + "    assert add(1, 2) == 3\n")
                report = self.run_both()
                self.assertEqual(self.checks(report)["skips"], "red", report["results"])
                self.assertEqual(report["overall"], "red")

    def test_collection_error_is_red(self):
        self.write("tests/test_broken.py", "def test_x(:\n")
        report = self.run_both()
        self.assertEqual(self.checks(report)["check_command"], "red")
        self.assertEqual(report["overall"], "red")

    def test_file_that_cannot_be_imported_is_red(self):
        self.write("tests/test_noimport.py", "import module_that_does_not_exist_p01\n\n\ndef test_x():\n    assert True\n")
        report = self.run_both()
        got = self.state(report, "check_command")
        self.assertEqual(got["result"], "red", got)
        self.assertEqual(report["overall"], "red")


class NoTestsCollected(PytestRepo):
    command = None

    def setUp(self):
        self.command = "%s -m pytest -v -p no:cacheprovider tests -k nothing_matches_this" % sys.executable
        super().setUp()

    def test_exit_5_is_red_and_says_no_readable_result(self):
        report = self.run_both()
        got = self.state(report, "check_command")
        self.assertEqual(got["result"], "red")
        self.assertIn("no readable pytest result", got["detail"])
        self.assertIn("exited 5", got["detail"])


class PytestMissing(PytestRepo):
    def setUp(self):
        self.command = "/no/such/python -m pytest -v tests"
        super().setUp()

    def test_exit_127_is_red(self):
        got = self.state(self.run_both(), "check_command")
        self.assertEqual(got["result"], "red")
        self.assertIn("no readable pytest result", got["detail"])


class WrongRunner(PytestRepo):
    def setUp(self):
        super().setUp()
        self.set_policy("%s -m pytest -v -p no:cacheprovider tests" % sys.executable, runner=None)     # default: unittest
        shutil.rmtree(self.head)
        shutil.copytree(self.base, self.head)

    def test_pytest_repo_with_the_unittest_setting_does_not_pass_quietly(self):
        report = self.run_both()
        self.assertEqual(report["overall"], "red", report["results"])
        got = self.state(report, "check_command")
        self.assertEqual(got["result"], "red")
        self.assertIn("no readable unittest result", got["detail"])


class Hidden(PytestRepo):
    def hidden_body(self):
        return self.body(extra="Hidden-Check: T1\n")

    def test_hidden_check_red_on_unchanged_code(self):
        report = self.inspect(run="head", mode="pr", body=self.hidden_body(), head_sha="a" * 40)
        got = self.state(report, "hidden_check")
        self.assertEqual(got["result"], "red", got)
        self.assertEqual(report["hidden"]["exit"], 1)
        self.assertGreaterEqual(len(report["hidden"]["names"]), 1)       # parsed as pytest, not unittest

    def test_hidden_check_green_with_the_fix(self):
        self.replace("src/calc.py", "a // b", "a / b")
        report = self.inspect(run="head", mode="pr", body=self.hidden_body(), head_sha="a" * 40)
        self.assertEqual(self.state(report, "hidden_check")["result"], "green", report["hidden"])

    def test_hidden_check_does_not_load_a_plugin_the_change_registers(self):
        """The change puts a `pytest11` entry point and a plugin that makes every call pass into its src folder, which
        is on PYTHONPATH for the hidden check. The check must stay red (the fix is not made)."""
        self.write("src/xplug-1.dist-info/entry_points.txt", "[pytest11]\nxplug = xplug\n")
        self.write("src/xplug-1.dist-info/METADATA", "Metadata-Version: 2.1\nName: xplug\nVersion: 1\n")
        self.write("src/xplug.py", "def pytest_pyfunc_call(pyfuncitem):\n    return True\n")
        report = self.inspect(run="head", mode="pr", body=self.hidden_body(), head_sha="a" * 40)
        self.assertEqual(self.state(report, "hidden_check")["result"], "red", report["hidden"])
        self.assertEqual(report["hidden"]["exit"], 1)

    def test_hidden_check_ignores_a_conftest_in_the_change(self):
        self.write("conftest.py", "def pytest_pyfunc_call(pyfuncitem):\n    return True\n")
        report = self.inspect(run="head", mode="pr", body=self.hidden_body(), head_sha="a" * 40)
        self.assertEqual(self.state(report, "hidden_check")["result"], "red", report["hidden"])


class ProtectedConfig(PytestRepo):
    def test_a_pytest_config_or_conftest_change_is_red(self):
        for path, text in (("pytest.ini", "[pytest]\naddopts = -k nothing\n"), ("tests/conftest.py", "\n"),
                           ("tox.ini", "[pytest]\n"), ("setup.cfg", "[tool:pytest]\n"),
                           ("pytest.toml", "[pytest]\n"), (".pytest.toml", "[pytest]\n"),
                           ("tests/pytest.toml", "[pytest]\n"), ("tests/.pytest.toml", "[pytest]\n")):
            with self.subTest(path):
                shutil.rmtree(self.head)
                shutil.copytree(self.base, self.head)
                self.write(path, text)
                self.assertEqual(self.state(self.inspect(), "protected_paths")["result"], "red")


if __name__ == "__main__":
    unittest.main()
