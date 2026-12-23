"""Dates written as YYYY-MM-DD."""

import datetime
import re

_PATTERN = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")


def parse_date(text):
    """Read YYYY-MM-DD and return (year, month, day).

    Raises ValueError for a wrong shape or a date that does not exist.
    """
    match = _PATTERN.match(text.strip())
    if not match:
        raise ValueError("expected YYYY-MM-DD: %r" % text)
    parts = tuple(int(part) for part in match.groups())
    datetime.date(*parts)  # raises ValueError if there is no such date
    return parts


def days_between(first, second):
    """Days from first to second, both YYYY-MM-DD."""
    a = datetime.date(*parse_date(first))
    b = datetime.date(*parse_date(second))
    return (b - a).days
