"""
reranker.py — Phase 3, Optional Baseline D.
Cross-encoder reranker applied on top of a first-stage retrieval candidate set.
"""
from typing import List, Dict, Any


class Reranker:
    """Reranks a candidate set of retrieved passages using a cross-encoder."""

    def rerank(
        self,
        query: str,
        candidates: List[Dict[str, Any]],
        top_k: int = 5,
    ) -> List[Dict[str, Any]]:
        pass
