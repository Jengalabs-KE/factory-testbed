"""Test names, skip markers and loading hooks, read with `ast` (never by running the code)."""

import ast
import posixpath
import re

from common import GREEN, RED, result

SKIP_NAMES = {"skip", "skipIf", "skipUnless", "expectedFailure"}
SKIP_CALLS = SKIP_NAMES | {"skipTest"}
# pytest (P01): `pytest.mark.skip`, `.skipif`, `.xfail` (also inside `pytest.param(..., marks=...)`), and the calls
# `pytest.skip()`, `pytest.xfail()`, `pytest.importorskip()`. The unittest names stay: pytest runs TestCase classes too.
PYTEST_SKIP_NAMES = SKIP_NAMES | {"skipif", "xfail", "importorskip"}
PYTEST_SKIP_CALLS = PYTEST_SKIP_NAMES | {"skipTest"}


def _names_for(runner):
    return (PYTEST_SKIP_NAMES, PYTEST_SKIP_CALLS) if runner == "pytest" else (SKIP_NAMES, SKIP_CALLS)


def is_test_file(path, runner="unittest"):
    if not (path.startswith("tests/") and path.endswith(".py")):
        return False
    base = posixpath.basename(path)
    if runner == "pytest":     # pytest's own default patterns
        return bool(re.match(r"test_.*\.py$", base) or re.match(r".*_test\.py$", base))
    return re.match(r"test.*\.py$", base)


def module_name(path):
    return path[:-3].replace("/", ".")


def _name(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Call):
        return _name(node.func)
    return None


def _decorator_skips(node, runner="unittest"):
    names, _ = _names_for(runner)
    if runner != "pytest":
        return sum(1 for d in getattr(node, "decorator_list", []) if _name(d) in names)
    count = 0
    for d in getattr(node, "decorator_list", []):
        if _name(d) in names:
            count += 1
        # a skip or xfail mark handed on inside the decorator: parametrize(..., marks=pytest.mark.skip)
        inner = d.args + [k.value for k in d.keywords] if isinstance(d, ast.Call) else []
        for sub in inner:
            count += sum(1 for n in ast.walk(sub) if isinstance(n, ast.Attribute) and n.attr in names)
    return count


def _body_skips(statements, runner="unittest"):
    names, calls = _names_for(runner)
    count = 0
    for stmt in statements:
        for node in ast.walk(stmt):
            if runner == "pytest" and isinstance(node, ast.Attribute) and node.attr in calls:
                count += 1      # pytest.skip(), pytest.mark.skip, marks=pytest.mark.xfail in a list: the attribute itself
            elif runner == "pytest" and isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in calls:
                count += 1      # `from pytest import skip` then skip()
            elif runner != "pytest" and isinstance(node, ast.Call) and _name(node.func) in calls:
                count += 1
            elif isinstance(node, ast.Raise) and node.exc is not None and _name(node.exc) == "SkipTest":
                count += 1
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                count += sum(1 for d in node.decorator_list if not isinstance(d, ast.Call) and _name(d) in names)
    return count


def _asserts(statements):
    count = 0
    for stmt in statements:
        for node in ast.walk(stmt):
            if isinstance(node, ast.Assert):
                count += 1
            elif isinstance(node, ast.Call):
                name = _name(node.func)
                if name and name.startswith("assert"):
                    count += 1
    return count


def _pytest_hooks(tree):
    """Names of everything in a file that pytest calls by name: any `pytest_*` function or method (hooks can rewrite
    results, drop or deselect tests, add options), and a `pytest_plugins` list. Any of them, newly added, is red."""
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("pytest_"):
            found.add(node.name)
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "pytest_plugins":
                    found.add("pytest_plugins")
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id == "pytest_plugins":
            found.add("pytest_plugins")
    return sorted(found)


def _class_excluded(node):
    """1 when a class stops being collected by pytest: `__test__ = False`, or an `__init__` (pytest skips such a class)."""
    for item in node.body:
        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and item.name == "__init__":
            return 1
        if isinstance(item, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "__test__" for t in item.targets):
            return 1
    return 0


def scan_module(source, runner="unittest"):
    """(tests, info) for one test file. tests: {qualified name: {asserts, skips}}.
    With runner "pytest" a module-level test_* function is a test (unittest does not run it, pytest does)."""
    tree = ast.parse(source)
    tests = {}
    duplicates = 0
    load_tests = False
    classes = {}
    module_seen = set()
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == "load_tests":
            load_tests = True
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test"):
            if runner == "pytest":
                if node.name in module_seen:
                    duplicates += 1      # the later definition replaces the first: the first never runs
                module_seen.add(node.name)
                # pytest runs a module-level test function: a test like any other, with its own skips and asserts
                tests.setdefault("<module>." + node.name, {"asserts": _asserts(node.body),
                                                          "skips": _decorator_skips(node, runner) + _body_skips(node.body, runner)})
            else:
                # A module-level test function is not run by unittest; it is listed so a move out of a class shows.
                tests.setdefault("<module>." + node.name, {"asserts": _asserts(node.body), "skips": 0, "outside_class": True})
        if not isinstance(node, ast.ClassDef):
            continue
        classes[node.name] = sorted(filter(None, (ast.unparse(b) for b in node.bases)))
        class_skips = _decorator_skips(node, runner) + (_class_excluded(node) if runner == "pytest" else 0)
        seen = set()
        for item in node.body:
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and item.name.startswith("test"):
                key = node.name + "." + item.name
                if item.name in seen:
                    duplicates += 1
                seen.add(item.name)
                tests[key] = {
                    "asserts": _asserts(item.body),
                    "skips": class_skips + _decorator_skips(item, runner) + _body_skips(item.body, runner),
                }
    info = {
        "skips_total": _body_skips(tree.body, runner),
        "load_tests": load_tests,
        "pytest_hooks": _pytest_hooks(tree) if runner == "pytest" else [],
        "duplicates": duplicates,
        "classes": classes,
    }
    return tests, info


def scan_tree(tree, runner="unittest"):
    """{test id: data}, {module: info}, [unreadable files] for every test file in a tree."""
    tests, modules, errors = {}, {}, []
    for path, data in sorted(tree.items()):
        if not path.startswith("tests/") or not path.endswith(".py"):
            continue
        mod = module_name(path)
        try:
            found, info = scan_module(data.decode("utf-8"), runner)
        except (SyntaxError, UnicodeDecodeError, ValueError) as exc:
            errors.append("%s: %s" % (path, exc.__class__.__name__))
            continue
        if is_test_file(path, runner):
            for key, value in found.items():
                tests[mod + "." + key] = value
        modules[mod] = info
    return tests, modules, errors


def check_names(base_scan, head_scan):
    base_tests, base_mods, _ = base_scan
    head_tests, head_mods, head_errors = head_scan
    problems = []
    missing = sorted(t for t in base_tests if t not in head_tests)
    if missing:
        problems.append("test removed or renamed: " + ", ".join(missing))
    for mod, info in sorted(head_mods.items()):
        before = base_mods.get(mod, {})
        if info["duplicates"] > before.get("duplicates", 0):
            problems.append("%s defines a test name twice (the first one never runs)" % mod)
        for cls, bases in sorted(info["classes"].items()):
            old = before.get("classes", {}).get(cls)
            if old is not None and old != bases:
                problems.append("%s.%s changed its base class from %s to %s" % (mod, cls, old or "none", bases or "none"))
    moved = sorted(t for t, v in head_tests.items() if v.get("outside_class") and t not in base_tests)
    if moved:
        problems.append("test function outside a TestCase class (unittest does not run it): " + ", ".join(moved))
    if head_errors:
        problems.append("test file cannot be read: " + ", ".join(head_errors))
    if problems:
        return result("test_names", RED, "; ".join(problems), missing=missing)
    return result("test_names", GREEN, "%d test names at base, all present at head (%d at head)" % (len(base_tests), len(head_tests)))


def check_skips(base_scan, head_scan):
    base_tests, base_mods, _ = base_scan
    head_tests, head_mods, _ = head_scan
    problems = []
    for test, value in sorted(head_tests.items()):
        if value["skips"] > base_tests.get(test, {}).get("skips", 0):
            problems.append("new skip or expected-failure marker on " + test)
    for mod, info in sorted(head_mods.items()):
        before = base_mods.get(mod, {})
        if info["skips_total"] > before.get("skips_total", 0):
            problems.append("more skip markers in %s (%d, was %d)" % (mod, info["skips_total"], before.get("skips_total", 0)))
        if info["load_tests"] and not before.get("load_tests"):
            problems.append("new load_tests hook in %s (it can drop tests)" % mod)
        new_hooks = sorted(set(info.get("pytest_hooks", [])) - set(before.get("pytest_hooks", [])))
        if new_hooks:
            problems.append("new pytest hook or plugin list in %s: %s (it can change which tests run or what they report)"
                            % (mod, ", ".join(new_hooks)))
    if problems:
        return result("skips", RED, "; ".join(problems))
    return result("skips", GREEN, "no new skip, expected-failure marker or loading hook")


# Lines of `python3 -m unittest -v` output: "test_x (tests.test_m.Class.test_x) ... ok".
_RUN_LINE = re.compile(r"^(test\w*) \(([\w.]+)\)")
_OUTCOME = re.compile(r" \.\.\. (ok|FAIL|ERROR|skipped|expected failure|unexpected success)")

# Lines of `python3 -m pytest -v` output (P01): "tests/test_m.py::Class::test_x[param] PASSED  [ 12%]", and with
# pytest-xdist "[gw0] [ 12%] PASSED tests/test_m.py::test_x". The ids keep their [parameter] part.
_PY_WORDS = "PASSED|FAILED|SKIPPED|XFAIL|XPASS|ERROR"
# The id is matched up to the FIRST outcome word that leaves only an optional "(reason)" and "[ NN%]" before the end of the
# line, so a word inside a [parameter id] is not read as the outcome. A line over _PY_MAX characters is not a result line
# (and is not fed to a lazy pattern): the patterns below have no nested repeats, so they cannot run away on hostile output.
_PY_MAX = 4000
_PY_LINE = re.compile(r"^(?P<id>[^\s:]\S*::\S.*?) (?P<out>%s)(?: \(.*\))?(?: +\[ *\d+%%\])?\s*$" % _PY_WORDS)
_PY_XDIST = re.compile(r"^\[gw\d+\] \[ *\d+%%\] (?P<out>%s) (?P<id>[^\s:]\S*::\S.*?)\s*$" % _PY_WORDS)
_PY_OUTCOME = {"PASSED": "ok", "FAILED": "FAIL", "ERROR": "ERROR", "SKIPPED": "skipped", "XFAIL": "expected failure",
               "XPASS": "unexpected success"}
_PY_COUNT = re.compile(r"(\d+) (passed|failed|skipped|xfailed|xpassed|errors?|deselected|warnings?|rerun)")
_PY_SUMMARY = re.compile(r"^(?:=+ )?(?:\d+ [a-z]+(?:, \d+ [a-z]+)*|no tests ran) in [0-9.]+s(?: \([0-9:]+\))?(?: =+)?$")
_PY_COUNTED = ("passed", "failed", "skipped", "xfailed", "xpassed", "error", "errors")


def parse_pytest(output):
    """{test id: outcome} from `pytest -v` output, and the number of tests the summary line counts (or None).
    The outcome words are mapped to the unittest ones (ok, FAIL, ERROR, skipped, expected failure, unexpected
    success), so the comparison of two runs is the same for both. Output without a summary line gives ran None;
    output without any test line gives no names (the caller treats both as unreadable)."""
    names = {}
    for line in output.splitlines():
        if len(line) > _PY_MAX:
            continue
        match = _PY_LINE.match(line) or _PY_XDIST.match(line)
        if match:
            names[match.group("id").strip()] = _PY_OUTCOME[match.group("out")]
    ran = None
    for line in output.splitlines():
        line = line.strip()
        if len(line) <= 200 and _PY_SUMMARY.match(line):
            counts = {}
            for number, word in _PY_COUNT.findall(line):
                counts[word] = counts.get(word, 0) + int(number)
            ran = sum(n for w, n in counts.items() if w in _PY_COUNTED)
            if "no tests ran" in line:
                ran = 0
    return names, ran


def parse_run(output, runner="unittest"):
    """{test id: outcome} from verbose unittest output (or pytest -v output), and the `Ran N` count (or None)."""
    if runner == "pytest":
        return parse_pytest(output)
    names = {}
    lines = output.splitlines()
    for i, line in enumerate(lines):
        match = _RUN_LINE.match(line)
        if not match:
            continue
        method, ident = match.groups()
        if not ident.endswith("." + method):
            ident = ident + "." + method
        tail = line[match.end():]
        found = _OUTCOME.search(tail) or (i + 1 < len(lines) and _OUTCOME.search(lines[i + 1]))
        names[ident] = found.group(1) if found else "unknown"
    ran = re.findall(r"^Ran (\d+) tests? in ", output, re.M)
    return names, (int(ran[-1]) if ran else None)


def readable_pytest(run):
    """True when a pytest run result has what the inspector compares: test names and the summary's count, agreeing."""
    names, ran = run.get("names") or {}, run.get("ran")
    return bool(names) and isinstance(ran, int) and ran > 0 and (run.get("exit") != 0 or len(names) == ran)


def check_runs(base_run, head_run):
    """Compare the test runs at base and head (names that ran, skips)."""
    if not base_run or not head_run:
        return result("test_run", "skipped", "no run at both base and head to compare")
    base_names = base_run.get("names") or {}
    head_names = head_run.get("names") or {}
    problems = []
    missing = sorted(n for n in base_names if n not in head_names)
    if missing:
        problems.append("ran at base, not at head: " + ", ".join(missing))
    soft = {"skipped", "expected failure"}
    newly = sorted(n for n, o in head_names.items() if o in soft and base_names.get(n) not in soft)
    if newly:
        problems.append("skipped or expected failure at head only: " + ", ".join(newly))
    if (base_run.get("ran") or 0) > (head_run.get("ran") or 0):
        problems.append("fewer tests ran at head (%s) than at base (%s)" % (head_run.get("ran"), base_run.get("ran")))
    if problems:
        return result("test_run", RED, "; ".join(problems), missing=missing)
    return result("test_run", GREEN, "%s tests ran at base, %s at head; none missing or newly skipped" % (base_run.get("ran"), head_run.get("ran")))
