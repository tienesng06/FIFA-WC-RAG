"""
answer_metrics.py — Phase 5.2.
Computes answer evaluation metrics:
  - Exact Match (EM)
  - Token-level F1
  - Normalised string match
"""


def exact_match(prediction: str, gold: str) -> float:
    """Binary exact match after normalisation (lower, strip punctuation)."""
    pass


def token_f1(prediction: str, gold: str) -> float:
    """Token-level F1 between predicted and gold answer strings."""
    pass


def normalised_match(prediction: str, gold: str) -> float:
    """Flexible string match allowing minor surface variations."""
    pass
