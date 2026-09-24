"""
retrieval_metrics.py — Recall@k, MRR, Precision@k, nDCG@k.

All functions operate on lists of chunk_ids and sets of gold chunk_ids.
"""

from __future__ import annotations
import math


def recall_at_k(retrieved: list[str], gold: set[str], k: int) -> float:
    """Recall@k: fraction of gold passages found in the top-k retrieved."""
    # TODO (Phase 5.1): implement
    raise NotImplementedError


def precision_at_k(retrieved: list[str], gold: set[str], k: int) -> float:
    """Precision@k: fraction of top-k retrieved that are gold passages."""
    # TODO (Phase 5.1): implement
    raise NotImplementedError


def reciprocal_rank(retrieved: list[str], gold: set[str]) -> float:
    """MRR contribution for one query: 1/rank of first relevant passage."""
    # TODO (Phase 5.1): implement
    raise NotImplementedError


def ndcg_at_k(retrieved: list[str], gold: set[str], k: int) -> float:
    """nDCG@k with binary relevance (1 if in gold, 0 otherwise)."""
    # TODO (Phase 5.1, optional): implement
    raise NotImplementedError


def compute_retrieval_metrics(
    results: list[dict],
    k_values: list[int] = [1, 3, 5, 10],
) -> dict:
    """
    Aggregate retrieval metrics over a list of result dicts.

    Each result dict must contain:
        "retrieved_chunk_ids": list[str]   — ordered by score
        "gold_chunk_ids":      list[str]   — gold supporting passages

    Returns a dict with Recall@k, Precision@k, MRR for each k.
    """
    # TODO (Phase 5.1): implement aggregation loop
    raise NotImplementedError
