import re
from typing import Optional


def normalize_name(name: str) -> str:
    """Lowercase, strip, collapse whitespace."""
    return re.sub(r"\s+", " ", name.strip().lower())


def resolve_entity(text: str, entity_name: str, aliases: list[str]) -> bool:
    """
    Simple name-based entity resolution.
    Returns True if entity_name or any alias appears in the text.
    """
    text_lower = text.lower()
    candidates = [entity_name.lower()] + [a.strip().lower() for a in aliases if a.strip()]

    for candidate in candidates:
        # Word-boundary match to avoid partial matches
        pattern = r"\b" + re.escape(candidate) + r"\b"
        if re.search(pattern, text_lower):
            return True
    return False


def extract_snippet(text: str, max_chars: int = 500) -> str:
    """Return first N chars, preferably breaking at a sentence boundary."""
    if len(text) <= max_chars:
        return text
    truncated = text[:max_chars]
    # Try to break at a period
    last_period = truncated.rfind(".")
    if last_period > max_chars * 0.7:  # only if a significant portion is kept
        return text[: last_period + 1]
    return truncated + "..."
