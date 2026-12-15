"""Split a list into pages."""


def page_count(total, per_page):
    """Number of pages needed for total items, per_page on each page."""
    if per_page < 1:
        raise ValueError("per_page must be at least 1")
    if total <= 0:
        return 0
    return (total + per_page - 1) // per_page


def paginate(items, page, per_page):
    """Items on the given page, counted from 1."""
    if page < 1:
        raise ValueError("page must be at least 1")
    if per_page < 1:
        raise ValueError("per_page must be at least 1")
    start = (page - 1) * per_page
    end = start + per_page - 1
    return list(items[start:end])
