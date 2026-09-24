"""
citation_metrics.py — Citation correctness (precision) and completeness (recall).

Annotation scale:
    0 = citation does not support the claim
    1 = partially supports
    2 = fully supports

Binary version:
    supported     = cited passage id is in gold_chunk_ids
    not supported = otherwise
"""

from __future__ import annotations


def citation_precision(cited_ids: list[str], gold_ids: set[str]) -> float:
    """
    Fraction of cited passages that are in the gold supporting set.

    Citation Precision = |cited ∩ gold| / |cited|
    """
    # TODO (Phase 5.3): implement
    raise NotImplementedError


def citation_recall(cited_ids: list[str], gold_ids: set[str]) -> float:
    """
    Fraction of gold passages that were cited.

    Citation Recall = |cited ∩ gold| / |gold|
    """
    # TODO (Phase 5.3): implement
    raise NotImplementedError


def compute_citation_metrics(results: list[dict]) -> dict:
    """
    Aggregate citation precision and recall over a list of result dicts.

    Each result dict must contain:
        "cited_chunk_ids": list[str]
        "gold_chunk_ids":  list[str]

    Returns {"citation_precision": float, "citation_recall": float}.
    """
    # TODO (Phase 5.3): implement aggregation
    raise NotImplementedError
