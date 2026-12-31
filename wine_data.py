"""Shared normalization for wine metadata."""


def normalize_grape(value):
    """Return a consistent grape label, preserving punctuation in blends."""
    if not isinstance(value, str):
        return ""
    return " ".join(value.split()).lower()
