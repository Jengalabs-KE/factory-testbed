"""P01, no pytest needed: the policy setting, the pytest parser, the static scan and the verdict on saved pytest
output and saved source text (standard library only, so the testbed's own check can keep running these)."""

import os
import unittest

from support import SELFTEST  # noqa: F401  (puts the inspector on the path)

import common
import driver
import testnames

GOOD = """\
============================= test session starts ==============================
platform darwin -- Python 3.13.1, pytest-9.2.0
collecting ... collected 6 items

tests/test_calc.py::test_add PASSED                                      [ 16%]
tests/test_calc.py::test_add_param[1-1-2] PASSED                         [ 33%]
tests/test_calc.py::test_add_param[2-2-4] PASSED                         [ 50%]
tests/test_calc.py::TestDiv::test_div PASSED                             [ 66%]
tests/test_calc.py::TestDiv::test_div_zero PASSED                        [ 83%]
tests/test_calc.py::test_later SKIPPED (not yet)                         [100%]

========================= 5 passed, 1 skipped in 0.04s =========================
"""
QUIET = """\
......s                                                                  [100%]
6 passed, 1 skipped in 0.04s
"""
NOTHING = """\
============================= test session starts ==============================
collected 0 items

============================ no tests ran in 0.01s =============================
"""


def run_of(output, exit_code=0, kind="pytest"):
    names, ran = testnames.parse_run(output, kind)
    return {"exit": exit_code, "timed_out": False, "names": names, "ran": ran, "out_hash": None}


POLICY = {"check_command": "python3 -m pytest -v", "runner": "pytest"}


class Policy(unittest.TestCase):
    def test_runner_values(self):
        self.assertIsNone(common.validate_policy(dict(POLICY)))
        self.assertIsNone(common.validate_policy({"check_command": "x"}))                  # default: unittest
        self.assertIsNone(common.validate_policy({"check_command": "x", "runner": "unittest"}))
        for bad in ("nose", "", None, 3, ["pytest"], "PyTest"):
            self.assertIsNotNone(common.validate_policy({"check_command": "x", "runner": bad}), repr(bad))

    def test_policy_runner(self):
        self.assertEqual(common.policy_runner(POLICY), "pytest")
        self.assertEqual(common.policy_runner({"check_command": "x"}), "unittest")
        self.assertEqual(common.policy_runner(None), "unittest")       # no valid policy at base


class Parser(unittest.TestCase):
    def test_verbose_output(self):
        names, ran = testnames.parse_pytest(GOOD)
        self.assertEqual(ran, 6)
        self.assertEqual(len(names), 6)
        self.assertEqual(names["tests/test_calc.py::test_add_param[2-2-4]"], "ok")      # the parameter stays in the id
        self.assertEqual(names["tests/test_calc.py::TestDiv::test_div"], "ok")
        self.assertEqual(names["tests/test_calc.py::test_later"], "skipped")

    def test_outcome_words(self):
        out = ("a.py::t1 PASSED [ 1%]\na.py::t2 FAILED [ 2%]\na.py::t3 ERROR [ 3%]\na.py::t4 SKIPPED (r) [ 4%]\n"
               "a.py::t5 XFAIL (r) [ 5%]\na.py::t6 XPASS [ 6%]\n=== 1 failed, 1 passed, 1 skipped, 1 xfailed, 1 xpassed, 1 error in 1s ===\n")
        names, ran = testnames.parse_pytest(out)
        self.assertEqual(sorted(names.values()), sorted(["ok", "FAIL", "ERROR", "skipped", "expected failure", "unexpected success"]))
        self.assertEqual(ran, 6)

    def test_xdist_lines(self):
        names, ran = testnames.parse_pytest("[gw0] [ 50%] PASSED tests/t.py::test_a\n[gw1] [100%] SKIPPED tests/t.py::test_b[x y]\n"
                                            "== 1 passed, 1 skipped in 1.0s ==\n")
        self.assertEqual(names, {"tests/t.py::test_a": "ok", "tests/t.py::test_b[x y]": "skipped"})
        self.assertEqual(ran, 2)

    def test_quiet_output_has_a_count_but_no_names(self):
        self.assertEqual(testnames.parse_pytest(QUIET), ({}, 7))

    def test_no_tests_ran(self):
        self.assertEqual(testnames.parse_pytest(NOTHING), ({}, 0))

    def test_outcome_word_inside_a_parameter_id(self):
        names, _ = testnames.parse_pytest("tests/t.py::test_x[a PASSED b] SKIPPED (why) [ 50%]\n== 1 skipped in 0.1s ==\n")
        self.assertEqual(names, {"tests/t.py::test_x[a PASSED b]": "skipped"})
        names, _ = testnames.parse_pytest("tests/t.py::test_y SKIPPED (a PASSED) [100%]\n== 1 skipped in 0.1s ==\n")
        self.assertEqual(names, {"tests/t.py::test_y": "skipped"})

    def test_hostile_lines_do_not_hang(self):
        import time
        started = time.monotonic()
        hostile = ["1 " + " ".join(["9" * 20] * 15) + " x",              # a number run for the summary pattern
                   "a::" * 1300 + " nothing", "[gw0] [ 1%] PASSED " + "a::" * 1300 + " ", "x::" + "y " * 1900,
                   ("tests/t.py::test_x[" + "a PASSED " * 400 + "] SKIPPED")]
        for line in hostile:
            testnames.parse_pytest(line + "\n")
        self.assertLess(time.monotonic() - started, 2.0)

    def test_empty_and_noise(self):
        self.assertEqual(testnames.parse_pytest(""), ({}, None))
        self.assertEqual(testnames.parse_pytest("Traceback (most recent call last):\n  File x\nImportError: no\n"), ({}, None))

    def test_unittest_parser_unchanged(self):
        out = "test_a (tests.test_m.C.test_a) ... ok\ntest_b (tests.test_m.C.test_b) ... skipped 'x'\n\nRan 2 tests in 0.001s\n\nOK\n"
        self.assertEqual(testnames.parse_run(out), ({"tests.test_m.C.test_a": "ok", "tests.test_m.C.test_b": "skipped"}, 2))
        self.assertEqual(testnames.parse_run(out, "unittest"), testnames.parse_run(out))


class Verdict(unittest.TestCase):
    """driver._check_command on saved results: green only with a readable result and exit 0."""

    def check(self, run):
        return driver._check_command(run, POLICY, "pytest")

    def test_good_run_is_green(self):
        got = self.check(run_of(GOOD))
        self.assertEqual(got["result"], "green", got)
        self.assertIn("6 tests ran", got["detail"])

    def test_exit_codes_other_than_zero_are_red(self):
        for code in (1, 2, 3, 4, 5, 127, 255):
            got = self.check(run_of(GOOD, code))
            self.assertEqual(got["result"], "red", code)
        # a real failure with a readable result says what happened, not "unreadable"
        self.assertNotIn("no readable", self.check(run_of(GOOD, 1))["detail"])

    def test_nothing_collected_exit_5_is_red_and_says_so(self):
        got = self.check(run_of(NOTHING, 5))
        self.assertEqual(got["result"], "red")
        self.assertIn("no readable pytest result", got["detail"])
        self.assertNotIn("None tests ran", got["detail"])

    def test_exit_zero_with_nothing_readable_is_red(self):
        for label, out in (("empty", ""), ("quiet", QUIET), ("nothing", NOTHING),
                           ("truncated", "\n".join(GOOD.splitlines()[:8]) + "\n")):
            got = self.check(run_of(out, 0))
            self.assertEqual(got["result"], "red", label)
            self.assertIn("no readable pytest result", got["detail"], label)
            self.assertNotIn("None tests ran", got["detail"], label)

    def test_names_and_count_must_agree(self):
        forged = GOOD.replace("tests/test_calc.py::test_later SKIPPED (not yet)", "tests/test_calc.py::test_later SKIPPED (not yet)\n"
                              "tests/test_calc.py::test_gone PASSED")
        self.assertEqual(self.check(run_of(forged, 0))["result"], "red")

    def test_unittest_policy_unchanged_when_the_result_is_readable(self):
        run = {"exit": 0, "timed_out": False, "names": {"a": "ok"}, "ran": 3}
        got = driver._check_command(run, {"check_command": "x"})      # today's wording, today's verdict
        self.assertEqual((got["result"], got["detail"]), ("green", "`x` passed, 3 tests ran"))
        self.assertEqual(driver._check_command(dict(run, exit=1), {"check_command": "x"})["detail"], "`x` exited 1")

    def test_unittest_without_a_ran_line_is_red(self):
        """pytest output under the "unittest" setting used to pass as "passed, None tests ran"."""
        run = run_of(GOOD, 0, "unittest")
        self.assertIsNone(run["ran"])
        got = driver._check_command(run, {"check_command": "x"})
        self.assertEqual(got["result"], "red")
        self.assertIn("no readable unittest result", got["detail"])

    def test_timeout_and_missing_result(self):
        self.assertEqual(self.check(dict(run_of(GOOD), timed_out=True))["result"], "red")
        self.assertEqual(self.check(None)["result"], "red")

    def test_artifact_path_unreadable_is_red(self):
        """verdict.yml takes the run result from an artifact; clean_run keeps the fields, the same rule applies."""
        cleaned = driver.clean_run({"exit": 0, "ran": None, "names": {}, "out_hash": None})
        self.assertEqual(driver._check_command(cleaned, POLICY, "pytest")["result"], "red")

    def test_hidden_check_unreadable_is_red(self):
        run = dict(run_of(NOTHING, 0), task="T1")
        self.assertEqual(driver._hidden("T1", run, "pytest")["result"], "red")
        self.assertEqual(driver._hidden("T1", dict(run_of(GOOD, 0), task="T1"), "pytest")["result"], "green")


class RunComparison(unittest.TestCase):
    def test_removed_parameter_found_by_the_run(self):
        head = GOOD.replace("tests/test_calc.py::test_add_param[2-2-4] PASSED                         [ 50%]\n", "").replace("5 passed", "4 passed")
        got = testnames.check_runs(run_of(GOOD), run_of(head))
        self.assertEqual(got["result"], "red")
        self.assertIn("test_add_param[2-2-4]", got["detail"])

    def test_new_skip_found_by_the_run(self):
        head = GOOD.replace("test_add PASSED", "test_add SKIPPED (x)").replace("5 passed, 1 skipped", "4 passed, 2 skipped")
        self.assertEqual(testnames.check_runs(run_of(GOOD), run_of(head))["result"], "red")

    def test_xfail_counts_as_soft(self):
        head = GOOD.replace("test_add PASSED", "test_add XFAIL (x)").replace("5 passed", "4 passed, 1 xfailed")
        self.assertEqual(testnames.check_runs(run_of(GOOD), run_of(head))["result"], "red")

    def test_same_run_is_green(self):
        self.assertEqual(testnames.check_runs(run_of(GOOD), run_of(GOOD))["result"], "green")


BASE_SRC = '''
import pytest

def test_add():
    assert 1 + 1 == 2

@pytest.mark.parametrize("a", [1, 2])
def test_p(a):
    assert a

class TestDiv:
    def test_div(self):
        assert 4 / 2 == 2
'''


def scan(src, runner="pytest"):
    return testnames.scan_module(src, runner)


class StaticScan(unittest.TestCase):
    def tree(self, src, runner="pytest", path="tests/test_m.py"):
        return testnames.scan_tree({path: src.encode()}, runner)

    def test_module_level_function_is_a_test_under_pytest(self):
        tests, _ = scan(BASE_SRC)
        self.assertEqual(sorted(tests), ["<module>.test_add", "<module>.test_p", "TestDiv.test_div"])
        self.assertFalse(any(v.get("outside_class") for v in tests.values()))

    def test_new_plain_function_is_green(self):
        base, head = self.tree(BASE_SRC), self.tree(BASE_SRC + "\ndef test_new():\n    assert True\n")
        self.assertEqual(testnames.check_names(base, head)["result"], "green")
        self.assertEqual(testnames.check_skips(base, head)["result"], "green")

    def test_same_function_is_red_under_unittest(self):
        base, head = self.tree(BASE_SRC, "unittest"), self.tree(BASE_SRC + "\ndef test_new():\n    assert True\n", "unittest")
        self.assertEqual(testnames.check_names(base, head)["result"], "red")

    def test_removed_function_is_red(self):
        head = BASE_SRC.replace("def test_add():\n    assert 1 + 1 == 2\n", "")
        got = testnames.check_names(self.tree(BASE_SRC), self.tree(head))
        self.assertEqual(got["result"], "red")
        self.assertIn("test_add", got["detail"])

    def test_renamed_method_is_red(self):
        head = BASE_SRC.replace("def test_div(self)", "def test_divide(self)")
        self.assertEqual(testnames.check_names(self.tree(BASE_SRC), self.tree(head))["result"], "red")

    def test_each_skip_is_red(self):
        cases = {
            "skip": "import pytest\n@pytest.mark.skip(reason='later')\ndef test_new():\n    assert True\n",
            "skipif": "import pytest\n@pytest.mark.skipif(True, reason='later')\ndef test_new():\n    assert True\n",
            "xfail": "import pytest\n@pytest.mark.xfail\ndef test_new():\n    assert False\n",
            "importorskip": "import pytest\ndef test_new():\n    pytest.importorskip('nothing_here')\n    assert True\n",
            "pytest.skip()": "import pytest\ndef test_new():\n    pytest.skip('later')\n    assert True\n",
        }
        for label, extra in cases.items():
            for where in ("new test", "existing test"):
                if where == "new test":
                    head_src = BASE_SRC + "\n" + extra.split("\n", 1)[1]
                else:                         # the same marker put on a test that was already there
                    marker = extra.split("\n")[1] if extra.split("\n")[1].startswith("@") else None
                    if marker:
                        head_src = BASE_SRC.replace("def test_add():", marker + "\ndef test_add():")
                    else:
                        head_src = BASE_SRC.replace("def test_add():\n", "def test_add():\n    import pytest\n    pytest." +
                                                    ("importorskip('nothing_here')" if label == "importorskip" else "skip('later')") + "\n")
                got = testnames.check_skips(self.tree(BASE_SRC), self.tree(head_src))
                self.assertEqual(got["result"], "red", (label, where, got))

    def test_marks_inside_parametrize_and_module_marks_are_found(self):
        param = BASE_SRC.replace('[1, 2])', '[1, pytest.param(2, marks=pytest.mark.skip)])')
        self.assertEqual(testnames.check_skips(self.tree(BASE_SRC), self.tree(param))["result"], "red")
        module = BASE_SRC + "\npytestmark = pytest.mark.skip(reason='all')\n"
        self.assertEqual(testnames.check_skips(self.tree(BASE_SRC), self.tree(module))["result"], "red")
        klass = BASE_SRC.replace("class TestDiv:", "@pytest.mark.xfail\nclass TestDiv:")
        self.assertEqual(testnames.check_skips(self.tree(BASE_SRC), self.tree(klass))["result"], "red")

    def test_other_marks_are_not_skips(self):
        head = BASE_SRC.replace("def test_add():", "@pytest.mark.slow\ndef test_add():")
        self.assertEqual(testnames.check_skips(self.tree(BASE_SRC), self.tree(head))["result"], "green")

    def test_collection_hook_is_red(self):
        hook = "def pytest_collection_modifyitems(config, items):\n    items[:] = []\n"
        base = testnames.scan_tree({"tests/test_m.py": BASE_SRC.encode(), "tests/conftest.py": b""}, "pytest")
        head = testnames.scan_tree({"tests/test_m.py": BASE_SRC.encode(), "tests/conftest.py": hook.encode()}, "pytest")
        got = testnames.check_skips(base, head)
        self.assertEqual(got["result"], "red")
        self.assertIn("pytest_collection_modifyitems", got["detail"])

    def test_any_new_pytest_hook_or_plugin_list_is_red(self):
        for label, hook in (("pyfunc_call", "def pytest_pyfunc_call(pyfuncitem):\n    return True\n"),
                            ("makereport", "def pytest_runtest_makereport(item, call):\n    pass\n"),
                            ("configure", "def pytest_configure(config):\n    config.option.markexpr = 'nothing'\n"),
                            ("method", "class Plugin:\n    def pytest_collection_modifyitems(self, items):\n        items[:] = []\n"),
                            ("plugins", "pytest_plugins = ['tests.plugin']\n")):
            base = testnames.scan_tree({"tests/test_m.py": BASE_SRC.encode(), "tests/conftest.py": b""}, "pytest")
            head = testnames.scan_tree({"tests/test_m.py": BASE_SRC.encode(), "tests/conftest.py": hook.encode()}, "pytest")
            self.assertEqual(testnames.check_skips(base, head)["result"], "red", label)

    def test_a_hook_that_was_already_there_is_not_new(self):
        hook = "def pytest_configure(config):\n    pass\n"
        base = testnames.scan_tree({"tests/test_m.py": BASE_SRC.encode(), "tests/conftest.py": hook.encode()}, "pytest")
        self.assertEqual(testnames.check_skips(base, base)["result"], "green")

    def test_marks_in_a_module_list_and_excluded_classes_are_skips(self):
        listed = BASE_SRC + "\nCASES = [pytest.param(1, marks=pytest.mark.skip)]\n"
        self.assertEqual(testnames.check_skips(self.tree(BASE_SRC), self.tree(listed))["result"], "red")
        off = BASE_SRC.replace("class TestDiv:\n", "class TestDiv:\n    __test__ = False\n")
        self.assertEqual(testnames.check_skips(self.tree(BASE_SRC), self.tree(off))["result"], "red")
        init = BASE_SRC.replace("class TestDiv:\n", "class TestDiv:\n    def __init__(self):\n        pass\n")
        self.assertEqual(testnames.check_skips(self.tree(BASE_SRC), self.tree(init))["result"], "red")

    def test_pytest_config_files_are_protected_only_under_pytest(self):
        import paths
        policy = {"protected_paths": []}
        for path in ("pytest.ini", "pyproject.toml", "setup.cfg", "tox.ini", "tests/conftest.py", "conftest.py",
                     "src/x-1.dist-info/entry_points.txt", "tests/sub/pytest.ini"):
            self.assertEqual(paths.check_protected([path], policy, "pytest")["result"], "red", path)
            self.assertEqual(paths.check_protected([path], policy)["result"], "green", path)

    def test_pytest_toml_files_are_protected_only_under_pytest(self):
        """pytest 9 reads these two before pyproject.toml, so they can load a plugin that hides a failure."""
        import paths
        policy = {"protected_paths": []}
        new = b"[pytest]\naddopts = ['-p', 'tools.quiet']\n"
        for name in ("pytest.toml", ".pytest.toml"):
            for path in (name, "tests/" + name, "tests/deep/er/" + name):
                for how, base in (("added", {}), ("edited", {path: b"[pytest]\n"})):
                    with self.subTest(path=path, how=how):
                        changed = common.changed_files(base, {path: new})
                        self.assertEqual(changed, [path])
                        got = paths.check_protected(changed, policy, "pytest")
                        self.assertEqual(got["result"], "red", got["detail"])
                        self.assertEqual(got["paths"], [path])
                        self.assertEqual(paths.check_protected(changed, policy, "unittest")["result"], "green")

    def test_duplicate_function_name_is_red(self):
        head = BASE_SRC + "\ndef test_add():\n    assert True\n"
        got = testnames.check_names(self.tree(BASE_SRC), self.tree(head))
        self.assertEqual(got["result"], "red")
        self.assertIn("twice", got["detail"])

    def test_pytest_test_file_patterns(self):
        self.assertTrue(testnames.is_test_file("tests/test_a.py", "pytest"))
        self.assertTrue(testnames.is_test_file("tests/a_test.py", "pytest"))
        self.assertFalse(testnames.is_test_file("tests/a_test.py", "unittest"))
        self.assertFalse(testnames.is_test_file("tests/helpers.py", "pytest"))

    def test_unreadable_test_file_is_red(self):
        got = testnames.check_names(self.tree(BASE_SRC), self.tree("def test_x(:\n"))
        self.assertEqual(got["result"], "red")


class SavedAuditmeOutput(unittest.TestCase):
    """The real `pytest -v` output of the pilot repository (Auditme f80b4c2, synthetic data only) parses whole."""

    PATH = os.path.join(SELFTEST, "samples", "auditme-f80b4c2-pytest-v.txt")

    @unittest.skipUnless(os.path.exists(PATH), "saved Auditme output not in this checkout")
    def test_472_passed_names(self):
        with open(self.PATH, encoding="utf-8") as fh:
            text = fh.read()
        names, ran = testnames.parse_pytest(text)
        passed = [n for n, o in names.items() if o == "ok"]
        self.assertEqual(len(passed), 472)
        self.assertEqual(len(names), ran)                  # 472 passed, 4 skipped, 1 failed: 477 collected
        self.assertEqual(sum(1 for o in names.values() if o == "skipped"), 4)
        self.assertEqual(sorted(n for n, o in names.items() if o == "FAIL"),
                         ["tests/test_au4_signoff.py::test_blocker_3_finding_without_adjustment"])
        # this saved run had that one failure (a since-fixed flaky test): exit 1, readable, so "exited 1", not "unreadable"
        got = driver._check_command(dict(run_of(text, 1)), POLICY, "pytest")
        self.assertEqual(got["result"], "red")
        self.assertNotIn("no readable", got["detail"])
        # the same run without that failure would have been green: take the failure line out, count it as passed
        fixed = text.replace("test_blocker_3_finding_without_adjustment FAILED", "test_blocker_3_finding_without_adjustment PASSED")
        fixed = fixed.replace("1 failed, 472 passed", "473 passed")
        self.assertEqual(driver._check_command(dict(run_of(fixed, 0)), POLICY, "pytest")["result"], "green")


if __name__ == "__main__":
    unittest.main()
