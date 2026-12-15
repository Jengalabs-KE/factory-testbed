"""Dates written as YYYY-MM-DD."""

import datetime
import re

_PATTERN = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")


def parse_date(text):
    """Read YYYY-MM-DD and return (year, month, day)."""
    match = _PATTERN.match(text.strip())
    if not match:
        raise ValueError("expected YYYY-MM-DD: %r" % text)
    return tuple(int(part) for part in match.groups())


def days_between(first, second):
    """Days from first to second, both YYYY-MM-DD."""
    start = datetime.date(*parse_date(first))
    end = datetime.date(*parse_date(second))
    return (end - start).days
