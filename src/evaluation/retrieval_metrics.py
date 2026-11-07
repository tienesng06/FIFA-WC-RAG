"""Deterministic binary relevance metrics for one ranked question."""
from math import log2


def _validate(retrieved_ids, gold_ids, k=None):
    for values in (retrieved_ids, gold_ids):
        if not isinstance(values, list) or not all(isinstance(x, str) and x.strip() for x in values):
            raise ValueError("IDs must be lists of non-empty strings")
    if k is not None and (type(k) is not int or k < 1):
        raise ValueError("k must be a positive integer")


def recall_at_k(retrieved_ids: list[str], gold_ids: list[str], k: int) -> float:
    """Project Recall@k = any relevant hit, not fraction of alternatives."""
    _validate(retrieved_ids, gold_ids, k)
    return float(bool(set(retrieved_ids[:k]) & set(gold_ids)))


def mrr(retrieved_ids: list[str], gold_ids: list[str]) -> float:
    """Per-question reciprocal rank; average these values for MRR."""
    _validate(retrieved_ids, gold_ids)
    gold = set(gold_ids)
    return next((1.0 / rank for rank, value in enumerate(retrieved_ids, 1) if value in gold), 0.0)


def all_support_recall(retrieved_ids: list[str], gold_ids: list[str], k: int) -> float:
    """All required gold IDs must occur within the first k ranks."""
    _validate(retrieved_ids, gold_ids, k)
    gold = set(gold_ids)
    return float(bool(gold) and gold <= set(retrieved_ids[:k]))


def precision_at_k(retrieved_ids: list[str], gold_ids: list[str], k: int) -> float:
    _validate(retrieved_ids, gold_ids, k)
    return len(set(retrieved_ids[:k]) & set(gold_ids)) / k


def ndcg_at_k(retrieved_ids: list[str], gold_ids: list[str], k: int) -> float:
    _validate(retrieved_ids, gold_ids, k)
    gold, seen = set(gold_ids), set()
    dcg = 0.0
    for rank, value in enumerate(retrieved_ids[:k], 1):
        if value in gold and value not in seen:
            dcg += 1.0 / log2(rank + 1)
        seen.add(value)
    ideal = sum(1.0 / log2(rank + 1) for rank in range(1, min(k, len(gold)) + 1))
    return dcg / ideal if ideal else 0.0