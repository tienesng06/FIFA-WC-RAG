"""
tests/test_retrieval_metrics.py — Unit tests for retrieval metric functions.
"""

import pytest
from src.evaluation.retrieval_metrics import recall_at_k, precision_at_k, reciprocal_rank


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

RETRIEVED = ["c1", "c2", "c3", "c4", "c5"]
GOLD = {"c3", "c5"}


# ---------------------------------------------------------------------------
# Recall@k
# ---------------------------------------------------------------------------

class TestRecallAtK:
    def test_recall_at_1_miss(self):
        assert recall_at_k(RETRIEVED, GOLD, k=1) == 0.0

    def test_recall_at_3_partial(self):
        # c3 is in top-3; c5 is not → recall = 1/2
        assert recall_at_k(RETRIEVED, GOLD, k=3) == pytest.approx(0.5)

    def test_recall_at_5_full(self):
        # Both c3 and c5 retrieved in top-5 → recall = 1.0
        assert recall_at_k(RETRIEVED, GOLD, k=5) == pytest.approx(1.0)

    def test_recall_empty_retrieved(self):
        assert recall_at_k([], GOLD, k=5) == 0.0

    def test_recall_empty_gold(self):
        # Undefined — convention: return 0.0 or 1.0; document your choice.
        assert recall_at_k(RETRIEVED, set(), k=5) in (0.0, 1.0)


# ---------------------------------------------------------------------------
# MRR
# ---------------------------------------------------------------------------

class TestReciprocalRank:
    def test_first_position(self):
        assert reciprocal_rank(["c3", "c1", "c5"], {"c3"}) == pytest.approx(1.0)

    def test_second_position(self):
        assert reciprocal_rank(["c1", "c3", "c5"], {"c3"}) == pytest.approx(0.5)

    def test_not_found(self):
        assert reciprocal_rank(["c1", "c2"], {"c3"}) == pytest.approx(0.0)
