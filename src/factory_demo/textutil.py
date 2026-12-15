"""Text helpers."""

import re
import unicodedata


def slugify(text):
    """Lower-case words joined by dashes; accents removed, other characters dropped."""
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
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
