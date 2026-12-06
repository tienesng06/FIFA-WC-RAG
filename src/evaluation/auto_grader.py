"""Automatic answer grading for the synthetic benchmark (version ``auto-grade-1``).

A question has ``answer_parts``: a list of parts, each a list of accepted strings
(aliases). The answer is graded after removing inline citations, folding accents and
case, and unifying dashes:

* ``correct``   every part is matched by one of its strings;
* ``partial``   some but not all parts are matched;
* ``incorrect`` no part is matched (and the answer is not the abstention string);
* ``abstained`` the answer is exactly the abstention string;
* ``error``     the prediction has ``status != "success"``.

Matching rules: a score ``a–b`` matches ``a-b`` / ``a – b`` with no digit on either side;
a number matches with no digit, comma or point on either side; a name matches at word
boundaries. Strings in ``exclude`` (e.g. "West Germany" for the answer "Germany") are
masked before matching. The grader does not detect hedged or contradictory answers that
also name the right entity; that limit is measured by a manual audit sample.
"""
import re
import unicodedata

from src.evaluation.answer_metrics import ABSTENTION, strip_citations

VERSION = "auto-grade-1"
DASHES = "‐‑‒–—―−"


def normalise(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    for dash in DASHES:
        text = text.replace(dash, "-")
    text = text.replace("’", "'").replace("‘", "'")
    return " ".join(text.casefold().split())


def _pattern(alias: str) -> re.Pattern:
    value = normalise(alias)
    score = re.fullmatch(r"(\d+)-(\d+)", value)
    if score:
        return re.compile(rf"(?<!\d){score.group(1)}\s*-\s*{score.group(2)}(?!\d)")
    if value.isdigit():
        return re.compile(rf"(?<![\d.,]){value}(?![\d])(?!,\d)")
    return re.compile(rf"(?<!\w){re.escape(value)}(?!\w)")


def match_parts(answer: str, answer_parts: list[list[str]], exclude: list[str] | None = None) -> list[bool]:
    text = normalise(strip_citations(answer))
    for item in exclude or []:
        text = re.sub(rf"(?<!\w){re.escape(normalise(item))}(?!\w)", " ", text)
    return [any(_pattern(alias).search(text) for alias in part) for part in answer_parts]


def grade(answer: str, answer_parts: list[list[str]], exclude: list[str] | None = None,
          status: str = "success") -> dict:
    if not answer_parts or not all(answer_parts):
        raise ValueError("answer_parts must be a non-empty list of non-empty lists")
    if status != "success":
        return {"label": "error", "parts": [False] * len(answer_parts)}
    if strip_citations(answer or "").strip() == ABSTENTION:
        return {"label": "abstained", "parts": [False] * len(answer_parts)}
    parts = match_parts(answer or "", answer_parts, exclude)
    label = "correct" if all(parts) else "partial" if any(parts) else "incorrect"
    return {"label": label, "parts": parts}
