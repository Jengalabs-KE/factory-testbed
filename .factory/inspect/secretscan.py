"""Scan the lines a change adds for things that look like keys and tokens."""

import re

from common import GREEN, RED, added_lines, result

# Patterns are written so that this file does not match itself.
PATTERNS = [
    ("aws access key id", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("github token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    ("github fine-grained token", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{60,}\b")),
    ("private key block", re.compile("-----BEGIN " + r"[A-Z0-9 ]*PRIVATE KEY-----")),
    ("slack token", re.compile(r"\bxox[abposr]-[A-Za-z0-9-]{10,}")),
    ("google api key", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b")),
    ("stripe live key", re.compile(r"\b[rs]k_live_[0-9A-Za-z]{16,}\b")),
    ("anthropic or openai key", re.compile(r"\bsk-(?:ant-|proj-)?[A-Za-z0-9_\-]{32,}")),
    ("json web token", re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}")),
    ("credential in a url", re.compile(r"[a-z][a-z0-9+.\-]*://[^/\s:@]+:[^/\s:@]{8,}@")),
    (
        "key or password assignment",
        re.compile(
            r"(?i)(?<![A-Za-z0-9])(?:api[_-]?key|secret(?:[_-]?key)?|access[_-]?key|auth[_-]?token|token|"
            r"passw(?:or)?d|client[_-]?secret)(?![A-Za-z0-9])[\"']?\s*[:=]\s*[\"'][^\"'\s]{16,}[\"']"
        ),
    ),
]


def scan_text(lines, allow=()):
    """[(line number, pattern name)] for each hit not covered by an allow pattern."""
    allowed = [re.compile(a) for a in allow]
    hits = []
    for number, text in lines:
        for name, pattern in PATTERNS:
            if pattern.search(text) and not any(a.search(text) for a in allowed):
                hits.append((number, name))
                break
    return hits


def check_secrets(changed, base_tree, head_tree, policy):
    findings = []
    for path in changed:
        if path not in head_tree:
            continue
        for number, name in scan_text(added_lines(base_tree.get(path), head_tree[path]), policy.get("secret_allow", [])):
            findings.append("%s:%d (%s)" % (path, number, name))
    if findings:
        # The matching text is never printed, only where it is.
        return result("secrets", RED, "possible key or token in added lines: " + ", ".join(findings))
    return result("secrets", GREEN, "no key or token pattern in the added lines")
