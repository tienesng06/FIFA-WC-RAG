"""
bm25_retriever.py — Phase 3, Baseline A.
Sparse lexical retrieval using BM25 (rank-bm25).
"""
from typing import List, Dict, Any
from src.retrieval.base_retriever import BaseRetriever


class BM25Retriever(BaseRetriever):
    """BM25-based sparse retriever."""

    def build_index(self, chunks: List[Dict[str, Any]]) -> None:
        pass

    def retrieve(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        pass
