"""The PR body's Inspected-SHA must be the PR's head commit."""

import re

from common import GREEN, RED, SKIPPED, body_marker, result


def check_fresh(body, head_sha, mode):
    if mode != "pr":
        return result("fresh", SKIPPED, "test mode, no PR body")
    if not head_sha or not re.fullmatch(r"[0-9a-f]{40}", head_sha):
        return result("fresh", RED, "head commit not known")
    stated = (body_marker(body, "Inspected-SHA") or "").lower()
    if not re.fullmatch(r"[0-9a-f]{40}", stated):
        return result("fresh", RED, "PR body has no `Inspected-SHA: <40 hex>` line")
    if stated != head_sha:
        return result("fresh", RED, "PR head is %s but the body says Inspected-SHA %s: a push came after it" % (head_sha[:12], stated[:12]))
    return result("fresh", GREEN, "Inspected-SHA matches the head %s" % head_sha[:12])
