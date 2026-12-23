"""Shared helpers for the factory inspector (Python standard library only)."""

import difflib
import json
import os
import re

INSPECTOR_VERSION = "f03.1"

# One version per rule, printed in every summary, so a verdict can be tied to the rules that made it.
RULE_VERSIONS = {
    "policy": "1",
    "protected_paths": "1",
    "changed_files": "1",
    "import_shadowing": "1",
    "test_names": "1",
    "skips": "1",
    "assertions": "1",
    "secrets": "1",
    "risk_floor": "1",
    "fresh": "1",
    "check_command": "1",
    "test_run": "1",
    "hidden_check": "1",
}

# With runner "pytest" these also decide what runs (options, plugins, hooks, collection): protected like the policy.
PYTEST_PROTECTED = ["pytest.ini", "pyproject.toml", "setup.cfg", "tox.ini", "conftest.py", "**/conftest.py", "**/pytest.ini",
                    "**/pyproject.toml", "**/setup.cfg", "**/tox.ini", ".pytest.ini", "**/*.pth", "**/*.dist-info/entry_points.txt",
                    "**/*.egg-info/entry_points.txt", "**/pytest.toml", "**/.pytest.toml"]

# Always protected, whatever the policy says, so an empty or loosened policy cannot open them.
# A .gitattributes in any folder can hide files from GitHub's tarballs, or change their content there.
HARD_PROTECTED = [".github/**", ".factory/**", "factory/hidden/**", "scripts/check.sh", ".gitattributes", "**/.gitattributes"]

RISK_LEVELS = ["low", "medium", "high"]

# The test runner the policy names (P01). "unittest" is the default and keeps every result as it was.
RUNNERS = ("unittest", "pytest")


def policy_runner(policy):
    """"unittest" or "pytest" from a valid policy; "unittest" when there is no valid policy."""
    runner = policy.get("runner", "unittest") if isinstance(policy, dict) else "unittest"
    return runner if runner in RUNNERS else "unittest"

GREEN, RED, SKIPPED = "green", "red", "skipped"

POLICY_PATH = ".factory/policy.json"


def result(name, state, detail, **extra):
    out = {"name": name, "result": state, "detail": detail, "rule_version": RULE_VERSIONS.get(name, "?")}
    out.update(extra)
    return out


def glob_to_regex(glob):
    """Glob to regex: `**` crosses folders, `*` and `?` stay inside one folder."""
    out = []
    i = 0
    while i < len(glob):
        if glob.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
        elif glob.startswith("**", i):
            out.append(".*")
            i += 2
        elif glob[i] == "*":
            out.append("[^/]*")
            i += 1
        elif glob[i] == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(glob[i]))
            i += 1
    return re.compile("^" + "".join(out) + "$")


def match_any(path, globs):
    return [g for g in globs if glob_to_regex(g).match(path)]


MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_TREE_FILES = 5000


def read_tree(root):
    """Every file under root (not .git) as {relative path: bytes}. Links are kept as their target text."""
    tree = {}
    root = os.path.abspath(root)
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if d != ".git")
        for d in list(dirnames):
            full = os.path.join(dirpath, d)
            if os.path.islink(full):
                rel = os.path.relpath(full, root).replace(os.sep, "/")
                tree[rel] = b"link:" + os.readlink(full).encode("utf-8", "replace")
                dirnames.remove(d)
        for name in sorted(filenames):
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            if rel == ".git":
                continue
            if os.path.islink(full):
                tree[rel] = b"link:" + os.readlink(full).encode("utf-8", "replace")
                continue
            size = os.path.getsize(full)
            if size > MAX_FILE_BYTES:
                tree[rel] = b"\0too-large:%d" % size
                continue
            with open(full, "rb") as fh:
                tree[rel] = fh.read()
            if len(tree) > MAX_TREE_FILES:
                raise ValueError("more than %d files under %s" % (MAX_TREE_FILES, root))
    return tree


def changed_files(base_tree, head_tree):
    """Paths added, removed or changed between the two trees (a rename counts as both names)."""
    paths = set(base_tree) | set(head_tree)
    return sorted(p for p in paths if base_tree.get(p) != head_tree.get(p))


def is_text(data):
    return data is not None and b"\0" not in data[:8192]


def added_lines(base_data, head_data):
    """[(line number at head, text)] for lines the head adds."""
    if head_data is None or not is_text(head_data):
        return []
    head_lines = head_data.decode("utf-8", "replace").splitlines()
    base_lines = base_data.decode("utf-8", "replace").splitlines() if base_data and is_text(base_data) else []
    out = []
    matcher = difflib.SequenceMatcher(None, base_lines, head_lines, autojunk=False)
    for tag, _i1, _i2, j1, j2 in matcher.get_opcodes():
        if tag in ("replace", "insert"):
            for j in range(j1, j2):
                out.append((j + 1, head_lines[j]))
    return out


def load_policy(path):
    """(policy, error). The policy is always read from the base commit, never the head."""
    if not path or not os.path.isfile(path):
        return None, "no policy at base (%s missing)" % POLICY_PATH
    try:
        with open(path, "rb") as fh:
            policy = json.loads(fh.read().decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as exc:
        return None, "policy at base cannot be read: %s" % exc
    error = validate_policy(policy)
    if error:
        return None, "policy at base is not valid: %s" % error
    return policy, None


def validate_policy(policy):
    if not isinstance(policy, dict):
        return "not a JSON object"
    if not isinstance(policy.get("check_command"), str) or not policy["check_command"].strip():
        return "check_command missing"
    for key in ("protected_paths", "secret_allow"):
        value = policy.get(key, [])
        if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
            return "%s must be a list of strings" % key
    floors = policy.get("risk_floors", [])
    if not isinstance(floors, list):
        return "risk_floors must be a list"
    for floor in floors:
        if not isinstance(floor, dict) or not isinstance(floor.get("glob"), str) or floor.get("min_risk") not in RISK_LEVELS:
            return "each risk floor needs glob and min_risk (low, medium or high)"
    if policy.get("runner", "unittest") not in RUNNERS:
        return "runner must be \"unittest\" or \"pytest\""
    limit = policy.get("max_changed_files", 40)
    if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
        return "max_changed_files must be a whole number above 0"
    for pattern in policy.get("secret_allow", []):
        try:
            re.compile(pattern)
        except re.error as exc:
            return "secret_allow pattern %r: %s" % (pattern, exc)
    return None


DEFAULT_POLICY = {
    "check_command": "./scripts/check.sh",
    "protected_paths": list(HARD_PROTECTED),
    "risk_floors": [{"glob": "tests/**", "min_risk": "medium"}, {"glob": ".github/**", "min_risk": "high"}],
    "secret_allow": [],
    "max_changed_files": 40,
}


def body_marker(body, key):
    """Value of a `Key: value` line in a PR body, or None."""
    if not body:
        return None
    match = re.search(r"(?im)^\s*" + re.escape(key) + r"\s*:\s*(\S+)\s*$", body)
    return match.group(1) if match else None
