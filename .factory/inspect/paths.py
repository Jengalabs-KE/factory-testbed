"""Changed paths: protected paths, the size cap, and files that could stand in for the test runner."""

import posixpath
import sys

from common import GREEN, HARD_PROTECTED, PYTEST_PROTECTED, RED, match_any, result

STDLIB = set(getattr(sys, "stdlib_module_names", ())) | {"unittest", "tests", "test"}


def check_protected(changed, policy, kind="unittest"):
    extra = PYTEST_PROTECTED if kind == "pytest" else []
    globs = list(dict.fromkeys(list(policy.get("protected_paths", [])) + HARD_PROTECTED + extra))
    hits = [p for p in changed if match_any(p, globs)]
    if hits:
        return result("protected_paths", RED, "protected path changed: " + ", ".join(hits), paths=hits)
    return result("protected_paths", GREEN, "no protected path changed (%s)" % ", ".join(globs))


def check_size(changed, policy):
    limit = policy.get("max_changed_files", 40)
    if len(changed) > limit:
        return result("changed_files", RED, "%d files changed, the limit is %d" % (len(changed), limit))
    return result("changed_files", GREEN, "%d files changed (limit %d)" % (len(changed), limit))


def _top_module(part):
    return part[:-3] if part.endswith(".py") else part


def check_shadowing(changed, head_tree):
    """A new or changed file that Python could load in place of the runner or a standard module is red."""
    hits = []
    for path in changed:
        if path not in head_tree:
            continue
        parts = path.split("/")
        name = posixpath.basename(path)
        if name in ("sitecustomize.py", "usercustomize.py") or name.endswith(".pth"):
            hits.append(path + " (loaded by Python at start-up)")
        elif name.endswith((".pyc", ".pyo")) or "__pycache__" in parts:
            hits.append(path + " (compiled Python can run in place of the source)")
        elif len(parts) == 1 and name.endswith(".py"):
            hits.append(path + " (Python file at the repository root)")
        elif len(parts) >= 2 and parts[0] not in ("src", "tests") and _top_module(parts[0]) in STDLIB:
            hits.append(path + " (folder named like a standard module)")
        elif parts[0] == "src" and len(parts) >= 2 and _top_module(parts[1]) in STDLIB:
            hits.append(path + " (src module named like a standard module)")
    if hits:
        return result("import_shadowing", RED, "; ".join(hits))
    return result("import_shadowing", GREEN, "no file that could replace the test runner or a standard module")
