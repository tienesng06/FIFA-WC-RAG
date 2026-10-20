"""
text_utils.py — Text normalisation helpers shared across corpus, retrieval, and evaluation.
"""
import re

def normalise_answer(text: str) -> str:
    """Lowercase, strip punctuation and extra whitespace."""
    pass


def tokenise(text: str) -> list[str]:
    """Lowercase and extract Unicode words/numbers, excluding underscores."""
    return re.findall(r"[^\W_]+", text.lower())
