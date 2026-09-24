"""
hybrid.py — Hybrid retriever combining BM25 and dense scores (optional).

Strategy: Reciprocal Rank Fusion (RRF) or linear score combination.
"""

from __future__ import annotations
from .base import BaseRetriever, RetrievedPassage

# TODO (Phase 3 – Optional Baseline C):
#   1. Instantiate a BM25Retriever and a DenseRetriever.
#   2. Retrieve top-k candidates from each.
#   3. Merge using Reciprocal Rank Fusion:
#         RRF_score(d) = Σ 1 / (k_rrf + rank_i(d))
#      where k_rrf is typically 60.
#   4. Re-sort by combined score and return top-k RetrievedPassage objects.


class HybridRetriever(BaseRetriever):
    """RRF-based hybrid of BM25 and dense retrieval."""

    def index(self, corpus_path: str) -> None:
        raise NotImplementedError("TODO: implement hybrid indexing (Phase 3, optional)")

    def retrieve(self, query: str, top_k: int = 5) -> list[RetrievedPassage]:
        raise NotImplementedError("TODO: implement hybrid retrieval (Phase 3, optional)")
