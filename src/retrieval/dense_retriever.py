"""
dense_retriever.py — Phase 3, Baseline B.
Dense embedding retrieval using Sentence Transformers + FAISS.
"""
from typing import List, Dict, Any
from src.retrieval.base_retriever import BaseRetriever


class DenseRetriever(BaseRetriever):
    """Dense passage retriever using bi-encoder embeddings and a vector index."""

    def build_index(self, chunks: List[Dict[str, Any]]) -> None:
        pass

    def retrieve(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        pass
