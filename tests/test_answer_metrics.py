"""
tests/test_answer_metrics.py — Unit tests for answer evaluation functions.
"""

import pytest
from src.evaluation.answer_metrics import normalize_answer, exact_match, token_f1


class TestNormalizeAnswer:
    def test_lowercase(self):
        assert normalize_answer("Argentina") == "argentina"

    def test_removes_articles(self):
        assert normalize_answer("The Argentina") == "argentina"

    def test_removes_punctuation(self):
        assert normalize_answer("Argentina!") == "argentina"

    def test_normalizes_whitespace(self):
        assert normalize_answer("  argentina  ") == "argentina"


class TestExactMatch:
    def test_exact(self):
        assert exact_match("Argentina", "Argentina") == 1

    def test_case_insensitive(self):
        assert exact_match("argentina", "Argentina") == 1

    def test_wrong(self):
        assert exact_match("France", "Argentina") == 0


class TestTokenF1:
    def test_perfect(self):
        assert token_f1("Argentina", "Argentina") == pytest.approx(1.0)

    def test_partial(self):
        score = token_f1("Argentina won the cup", "Argentina")
        assert 0.0 < score < 1.0

    def test_no_overlap(self):
        assert token_f1("France", "Argentina") == pytest.approx(0.0)
