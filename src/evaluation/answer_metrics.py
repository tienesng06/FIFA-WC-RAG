"""
answer_metrics.py — Exact Match and token-level F1 for answer evaluation.

Follows the SQuAD normalization convention:
  - lowercase
  - remove punctuation
  - remove articles (a, an, the)
  - normalize whitespace
"""

from __future__ import annotations
import re
import string


def normalize_answer(text: str) -> str:
    """Lowercase, strip punctuation, remove articles, normalize whitespace."""
    # TODO (Phase 5.2): implement normalization
    raise NotImplementedError


def exact_match(prediction: str, gold: str) -> int:
    """Return 1 if normalized prediction equals normalized gold, else 0."""
    # TODO (Phase 5.2): implement
    raise NotImplementedError


def token_f1(prediction: str, gold: str) -> float:
    """Token-level F1 between prediction and gold (SQuAD style)."""
    # TODO (Phase 5.2): implement
    raise NotImplementedError


def compute_answer_metrics(results: list[dict]) -> dict:
    """
    Aggregate EM and F1 over a list of result dicts.

    Each result dict must contain:
        "predicted_answer": str
        "gold_answer":      str

    Returns {"exact_match": float, "f1": float}.
    """
    # TODO (Phase 5.2): implement aggregation
    raise NotImplementedError
