"""
retrieval_metrics.py — Phase 5.1.
Computes retrieval evaluation metrics:
  - Recall@k (primary metric for RAG)
  - MRR (Mean Reciprocal Rank)
  - Precision@k  (optional)
  - nDCG@k       (optional)
"""
from typing import List


def recall_at_k(retrieved_ids: List[str], gold_ids: List[str], k: int) -> float:
    """Whether any gold passage appears in the top-k retrieved passages."""
    pass


def mrr(retrieved_ids: List[str], gold_ids: List[str]) -> float:
    """Mean Reciprocal Rank of the first relevant passage."""
    pass


def precision_at_k(retrieved_ids: List[str], gold_ids: List[str], k: int) -> float:
    pass


def ndcg_at_k(retrieved_ids: List[str], gold_ids: List[str], k: int) -> float:
    pass
