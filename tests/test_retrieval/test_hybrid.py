"""Unit tests for HybridRetriever using fixed-ranking stub retrievers."""

import pytest

from src.retrieval.base_retriever import BaseRetriever
from src.retrieval.hybrid_retriever import HybridRetriever


class StubRetriever(BaseRetriever):
    def __init__(self, order: list[str]):
        self.order = order
        self.built_with = None
        self.requested_k = None

    def build_index(self, chunks):
        self.built_with = chunks

    def retrieve(self, query, top_k=5):
        self.requested_k = top_k
        return [
            {"chunk_id": cid, "doc_id": cid[0], "text": f"text {cid}", "score": 100.0 - i}
            for i, cid in enumerate(self.order[:top_k])
        ]


def test_rrf_scores_and_order() -> None:
    hybrid = HybridRetriever(StubRetriever(["a", "b", "c"]), StubRetriever(["c", "a", "d"]), rrf_k=60)
    results = hybrid.retrieve("q", top_k=4)

    assert [r["chunk_id"] for r in results] == ["a", "c", "b", "d"]
    assert results[0]["score"] == pytest.approx(1 / 61 + 1 / 62)
    assert results[1]["score"] == pytest.approx(1 / 63 + 1 / 61)
    assert (results[0]["bm25_rank"], results[0]["dense_rank"]) == (1, 2)
    assert (results[3]["bm25_rank"], results[3]["dense_rank"]) == (None, 3)
    assert results[0]["text"] == "text a"


def test_chunk_in_both_lists_beats_top_of_one() -> None:
    hybrid = HybridRetriever(StubRetriever(["x", "y"]), StubRetriever(["z", "y"]), rrf_k=60)
    assert hybrid.retrieve("q", top_k=1)[0]["chunk_id"] == "y"


def test_tie_breaks_on_best_rank_then_chunk_id() -> None:
    hybrid = HybridRetriever(StubRetriever(["b", "q"]), StubRetriever(["a", "p"]), rrf_k=60)
    assert [r["chunk_id"] for r in hybrid.retrieve("q", top_k=4)] == ["a", "b", "p", "q"]


def test_candidate_depth_is_used_for_both_retrievers() -> None:
    sparse, dense = StubRetriever(["a"]), StubRetriever(["b"])
    HybridRetriever(sparse, dense, candidate_k=20).retrieve("q", top_k=5)
    assert sparse.requested_k == dense.requested_k == 20
    HybridRetriever(sparse, dense, candidate_k=3).retrieve("q", top_k=5)
    assert sparse.requested_k == 5


def test_empty_sparse_result_falls_back_to_dense() -> None:
    hybrid = HybridRetriever(StubRetriever([]), StubRetriever(["a", "b"]))
    assert [r["chunk_id"] for r in hybrid.retrieve("q", top_k=5)] == ["a", "b"]


def test_build_index_builds_both() -> None:
    sparse, dense = StubRetriever([]), StubRetriever([])
    chunks = [{"chunk_id": "a", "doc_id": "d", "text": "t"}]
    HybridRetriever(sparse, dense).build_index(chunks)
    assert sparse.built_with is chunks and dense.built_with is chunks


@pytest.mark.parametrize("kwargs", [{"rrf_k": -1}, {"candidate_k": 0}, {"rrf_k": 1.5}])
def test_invalid_params(kwargs) -> None:
    with pytest.raises(ValueError):
        HybridRetriever(StubRetriever([]), StubRetriever([]), **kwargs)


def test_invalid_top_k() -> None:
    with pytest.raises(ValueError):
        HybridRetriever(StubRetriever([]), StubRetriever([])).retrieve("q", top_k=0)
