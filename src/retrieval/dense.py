"""
dense.py — Dense retriever using Sentence Transformers + FAISS.
"""

from __future__ import annotations
from .base import BaseRetriever, RetrievedPassage

# TODO (Phase 3 – Baseline B):
#   1. Load corpus JSONL.
#   2. Encode all chunk texts with a SentenceTransformer model
#      (e.g., "all-MiniLM-L6-v2" or "multi-qa-mpnet-base-dot-v1").
#   3. Build a FAISS flat (or IVF) index over the embeddings.
#   4. Implement retrieve(): encode query, run FAISS search, return top-k
#      RetrievedPassage objects.
#   5. Save/load the FAISS index (.index) and chunk metadata (.pkl) for reuse.

DEFAULT_MODEL = "all-MiniLM-L6-v2"


class DenseRetriever(BaseRetriever):
    """Dense embedding retriever backed by FAISS."""

    def __init__(self, model_name: str = DEFAULT_MODEL) -> None:
        self.model_name = model_name

    def index(self, corpus_path: str) -> None:
        raise NotImplementedError("TODO: implement dense indexing (Phase 3)")

    def retrieve(self, query: str, top_k: int = 5) -> list[RetrievedPassage]:
        raise NotImplementedError("TODO: implement dense retrieval (Phase 3)")
