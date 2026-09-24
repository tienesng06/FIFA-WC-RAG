"""
base.py — Abstract base class for all retrievers.
"""

from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class RetrievedPassage:
    """A passage returned by a retriever with its score and provenance."""

    chunk_id: str
    doc_id: str
    title: str
    url: str
    section: str
    text: str
    score: float


class BaseRetriever(ABC):
    """Common interface that every retrieval backend must implement."""

    @abstractmethod
    def index(self, corpus_path: str) -> None:
        """Build or load an index from the corpus JSONL at *corpus_path*."""
        ...

    @abstractmethod
    def retrieve(self, query: str, top_k: int = 5) -> list[RetrievedPassage]:
        """Return the top-*k* passages most relevant to *query*."""
        ...

    def batch_retrieve(self, queries: list[str], top_k: int = 5) -> list[list[RetrievedPassage]]:
        """Retrieve for multiple queries. Override for efficiency."""
        return [self.retrieve(q, top_k) for q in queries]
