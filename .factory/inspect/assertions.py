"""Weakened assertions: fewer assertions in a test function present at base and head."""

from common import GREEN, RED, result


def check_assertions(base_scan, head_scan):
    base_tests = base_scan[0]
    head_tests = head_scan[0]
    weaker = []
    for test in sorted(set(base_tests) & set(head_tests)):
        before, after = base_tests[test]["asserts"], head_tests[test]["asserts"]
        if after < before:
            weaker.append("%s (%d assertions, was %d)" % (test, after, before))
    if weaker:
        return result("assertions", RED, "fewer assertions: " + ", ".join(weaker))
    return result("assertions", GREEN, "no test that exists at base has fewer assertions at head")
