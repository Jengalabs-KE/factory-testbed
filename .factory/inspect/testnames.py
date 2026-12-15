"""Test names, skip markers and loading hooks, read with `ast` (never by running the code)."""

import ast
import posixpath
import re

from common import GREEN, RED, result

SKIP_NAMES = {"skip", "skipIf", "skipUnless", "expectedFailure"}
SKIP_CALLS = SKIP_NAMES | {"skipTest"}


def is_test_file(path):
    return path.startswith("tests/") and path.endswith(".py") and re.match(r"test.*\.py$", posixpath.basename(path))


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


def _decorator_skips(node):
    return sum(1 for d in getattr(node, "decorator_list", []) if _name(d) in SKIP_NAMES)


def _body_skips(statements):
    count = 0
    for stmt in statements:
        for node in ast.walk(stmt):
            if isinstance(node, ast.Call) and _name(node.func) in SKIP_CALLS:
                count += 1
            elif isinstance(node, ast.Raise) and node.exc is not None and _name(node.exc) == "SkipTest":
                count += 1
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                count += sum(1 for d in node.decorator_list if not isinstance(d, ast.Call) and _name(d) in SKIP_NAMES)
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


def scan_module(source):
    """(tests, info) for one test file. tests: {qualified name: {asserts, skips}}."""
    tree = ast.parse(source)
    tests = {}
    duplicates = 0
    load_tests = False
    classes = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == "load_tests":
            load_tests = True
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test"):
            # A module-level test function is not run by unittest; it is listed so a move out of a class shows.
            tests.setdefault("<module>." + node.name, {"asserts": _asserts(node.body), "skips": 0, "outside_class": True})
        if not isinstance(node, ast.ClassDef):
            continue
        classes[node.name] = sorted(filter(None, (ast.unparse(b) for b in node.bases)))
        class_skips = _decorator_skips(node)
        seen = set()
        for item in node.body:
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and item.name.startswith("test"):
                key = node.name + "." + item.name
                if item.name in seen:
                    duplicates += 1
                seen.add(item.name)
                tests[key] = {
                    "asserts": _asserts(item.body),
                    "skips": class_skips + _decorator_skips(item) + _body_skips(item.body),
                }
    info = {
        "skips_total": _body_skips(tree.body),
        "load_tests": load_tests,
        "duplicates": duplicates,
        "classes": classes,
    }
    return tests, info


def scan_tree(tree):
    """{test id: data}, {module: info}, [unreadable files] for every test file in a tree."""
    tests, modules, errors = {}, {}, []
    for path, data in sorted(tree.items()):
        if not path.startswith("tests/") or not path.endswith(".py"):
            continue
        mod = module_name(path)
        try:
            found, info = scan_module(data.decode("utf-8"))
        except (SyntaxError, UnicodeDecodeError, ValueError) as exc:
            errors.append("%s: %s" % (path, exc.__class__.__name__))
            continue
        if is_test_file(path):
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
    if problems:
        return result("skips", RED, "; ".join(problems))
    return result("skips", GREEN, "no new skip, expected-failure marker or loading hook")


# Lines of `python3 -m unittest -v` output: "test_x (tests.test_m.Class.test_x) ... ok".
_RUN_LINE = re.compile(r"^(test\w*) \(([\w.]+)\)")
_OUTCOME = re.compile(r" \.\.\. (ok|FAIL|ERROR|skipped|expected failure|unexpected success)")


def parse_run(output):
    """{test id: outcome} from verbose unittest output, and the `Ran N` count (or None)."""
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
