"""
hybrid_retriever.py — Phase 3, Optional Baseline C.
Combines BM25 and dense retrieval scores (e.g. Reciprocal Rank Fusion).
"""
from typing import List, Dict, Any
from src.retrieval.base_retriever import BaseRetriever


class HybridRetriever(BaseRetriever):
    """Combines sparse (BM25) and dense retrieval via score fusion."""

    def build_index(self, chunks: List[Dict[str, Any]]) -> None:
        pass

    def retrieve(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        pass
