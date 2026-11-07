"""
hybrid_retriever.py — Phase 3, Optional Baseline C.
Combines BM25 and dense retrieval with Reciprocal Rank Fusion (RRF).

RRF score of a chunk = sum over retrievers of 1 / (rrf_k + rank), rank 1-based,
over each retriever's top `candidate_k`. Raw scores are not mixed, so BM25 and
cosine scales never need normalising.
"""
from pathlib import Path
from typing import Any

from src.retrieval.base_retriever import BaseRetriever


class HybridRetriever(BaseRetriever):
    """Combines sparse (BM25) and dense retrieval via rank fusion."""

    def __init__(
        self,
        sparse: BaseRetriever,
        dense: BaseRetriever,
        rrf_k: int = 60,
        candidate_k: int = 50,
        corpus_version: str = "v1",
    ):
        if type(rrf_k) is not int or rrf_k < 0:
            raise ValueError("rrf_k must be a non-negative integer.")
        if type(candidate_k) is not int or candidate_k <= 0:
            raise ValueError("candidate_k must be a positive integer.")
        self.sparse = sparse
        self.dense = dense
        self.rrf_k = rrf_k
        self.candidate_k = candidate_k
        self.corpus_version = corpus_version

    def build_index(self, chunks: list[dict[str, Any]]) -> None:
        self.sparse.build_index(chunks)
        self.dense.build_index(chunks)

    def retrieve(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        if type(top_k) is not int or top_k <= 0:
            raise ValueError("top_k must be a positive integer.")
        depth = max(self.candidate_k, top_k)
        runs = {
            "bm25": self.sparse.retrieve(query, top_k=depth),
            "dense": self.dense.retrieve(query, top_k=depth),
        }

        fused: dict[str, dict[str, Any]] = {}
        for name, results in runs.items():
            for rank, chunk in enumerate(results, start=1):
                entry = fused.setdefault(chunk["chunk_id"], {
                    "chunk": {k: v for k, v in chunk.items() if k != "score"},
                    "score": 0.0, "bm25_rank": None, "dense_rank": None,
                })
                entry["score"] += 1.0 / (self.rrf_k + rank)
                entry[f"{name}_rank"] = rank

        # Ties (e.g. rank 3 in one list vs rank 3 in the other) break on the
        # best single rank, then chunk_id, so output order is deterministic.
        ordered = sorted(
            fused.items(),
            key=lambda item: (
                -item[1]["score"],
                min(r for r in (item[1]["bm25_rank"], item[1]["dense_rank"]) if r is not None),
                item[0],
            ),
        )[:top_k]
        return [
            {**entry["chunk"], "score": entry["score"],
             "bm25_rank": entry["bm25_rank"], "dense_rank": entry["dense_rank"]}
            for _, entry in ordered
        ]

    @classmethod
    def load(
        cls,
        bm25_dir: str | Path,
        dense_dir: str | Path,
        rrf_k: int = 60,
        candidate_k: int = 50,
        corpus_version: str = "v1",
    ) -> "HybridRetriever":
        from src.retrieval.bm25_retriever import BM25Retriever
        from src.retrieval.dense_retriever import DenseRetriever
        return cls(
            BM25Retriever.load(bm25_dir, corpus_version=corpus_version),
            DenseRetriever.load(dense_dir, corpus_version=corpus_version),
            rrf_k=rrf_k,
            candidate_k=candidate_k,
            corpus_version=corpus_version,
        )
