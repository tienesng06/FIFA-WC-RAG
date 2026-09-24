"""
base_retriever.py — Abstract base class for all retrieval strategies.
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any


class BaseRetriever(ABC):
    """Common interface for BM25, Dense, Hybrid, and Reranking retrievers."""

    @abstractmethod
    def build_index(self, chunks: List[Dict[str, Any]]) -> None:
        """Build (or load) the retrieval index from a list of chunks."""
        pass

    @abstractmethod
    def retrieve(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Return the top-k chunks most relevant to the query.

        Each returned dict should contain at least:
            chunk_id, doc_id, text, score
        """
        pass
