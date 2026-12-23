"""Text helpers."""

import re


def slugify(text):
    """Lower-case words joined by dashes; other characters dropped."""
    words = re.findall(r"[a-z0-9]+", text.lower())
    return "-".join(words)


def truncate(text, width, marker="..."):
    """Cut text to at most width characters, ending with marker when cut."""
    if width < len(marker):
        raise ValueError("width is smaller than the marker")
    if len(text) <= width:
        return text
    return text[: width - len(marker)] + marker


def word_count(text):
    """Number of words separated by white space."""
    return len(text.split())


def initials(name):
    """First letter of each word, in capitals, with nothing between them."""
    return "".join(word[0].upper() for word in name.split())
