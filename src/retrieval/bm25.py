"""
bm25.py — BM25 sparse retriever using rank-bm25.
"""

from __future__ import annotations
from .base import BaseRetriever, RetrievedPassage

# TODO (Phase 3 – Baseline A):
#   1. Load corpus JSONL; tokenize each chunk (lowercase + split or NLTK).
#   2. Build a BM25Okapi index (rank_bm25.BM25Okapi).
#   3. Implement retrieve(): tokenize query, call BM25.get_scores(), return
#      top-k RetrievedPassage objects sorted by score descending.
#   4. Persist the index (pickle) so it can be reloaded without re-indexing.


class BM25Retriever(BaseRetriever):
    """Lexical BM25 retriever."""

    def index(self, corpus_path: str) -> None:
        raise NotImplementedError("TODO: implement BM25 indexing (Phase 3)")

    def retrieve(self, query: str, top_k: int = 5) -> list[RetrievedPassage]:
        raise NotImplementedError("TODO: implement BM25 retrieval (Phase 3)")
