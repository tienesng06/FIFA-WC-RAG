"""Normalized EM/F1, independently supplied aliases, and explicit non-answers."""
import re
from collections import Counter

from src.utils.text_utils import normalise_answer

ABSTENTION = "Cannot be determined from the given evidence."


def strip_citations(text: str) -> str:
    return re.sub(r"\[[^\[\]\r\n]+\]", " ", text).strip()


def exact_match(prediction: str, gold: str) -> float:
    return float(normalise_answer(prediction) == normalise_answer(gold))


def token_f1(prediction: str, gold: str) -> float:
    predicted = normalise_answer(prediction).split()
    expected = normalise_answer(gold).split()
    if not predicted or not expected:
        return float(predicted == expected)
    common = sum((Counter(predicted) & Counter(expected)).values())
    return 2.0 * common / (len(predicted) + len(expected))


def normalised_match(prediction: str, gold: str) -> float:
    return exact_match(prediction, gold)


def score_answer(prediction: str, gold: str, accepted_answers=None, status="success") -> dict:
    aliases = [] if accepted_answers is None else accepted_answers
    if not isinstance(gold, str) or not gold.strip():
        raise ValueError("gold_answer must be a non-empty string")
    if not isinstance(aliases, list) or not all(isinstance(x, str) and x.strip() for x in aliases):
        raise ValueError("accepted_answers must be a list of non-empty strings")
    if not isinstance(prediction, str):
        raise TypeError("prediction must be a string")
    answer = strip_citations(prediction)
    if status != "success" or not answer or answer == ABSTENTION:
        return {"em": 0.0, "token_f1": 0.0}
    references = [gold, *aliases]
    return {
        "em": max(exact_match(answer, reference) for reference in references),
        "token_f1": max(token_f1(answer, reference) for reference in references),
    }