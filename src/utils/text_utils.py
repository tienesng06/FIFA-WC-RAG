"""Shared text helpers; BM25 tokenization stays unchanged."""
import re
import unicodedata


def normalise_answer(text: str) -> str:
    if not isinstance(text, str):
        raise TypeError("answer must be a string")
    text = "".join(c for c in text.lower() if not unicodedata.category(c).startswith("P"))
    text = re.sub(r"\b(a|an|the)\b", " ", text)
    return " ".join(text.split())


def tokenise(text: str) -> list[str]:
    return re.findall(r"[^\W_]+", text.lower())