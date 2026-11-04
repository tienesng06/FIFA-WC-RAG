"""Unit tests for DenseRetriever using a deterministic injected encoder."""

import numpy as np
import pytest

from src.retrieval.dense_retriever import DenseRetriever


class FakeEncoder:
    def encode(self, texts, **kwargs):
        vectors = []
        for text in texts:
            lowered = text.lower()
            if "uruguay" in lowered:
                vectors.append([1.0, 0.0, 0.0])
            elif "brazil" in lowered:
                vectors.append([0.0, 1.0, 0.0])
            elif "spain" in lowered:
                vectors.append([0.0, 0.0, 1.0])
            else:
                vectors.append([0.1, 0.1, 0.1])
        return np.asarray(vectors, dtype="float32")


@pytest.fixture
def chunks() -> list[dict]:
    return [
        {"chunk_id": "c1", "doc_id": "d1", "text": "Uruguay won the 1930 tournament."},
        {"chunk_id": "c2", "doc_id": "d2", "text": "Brazil won the 1958 tournament."},
        {"chunk_id": "c3", "doc_id": "d3", "text": "Spain won the 2010 tournament."},
    ]


@pytest.fixture
def retriever() -> DenseRetriever:
    return DenseRetriever(model=FakeEncoder())


def test_retrieve_returns_ranked_contract(retriever: DenseRetriever, chunks: list[dict]) -> None:
    retriever.build_index(chunks)

    results = retriever.retrieve("Who won Uruguay?", top_k=2)

    assert [item["chunk_id"] for item in results] == ["c1", "c2"]
    assert all({"chunk_id", "doc_id", "text", "score"} <= item.keys() for item in results)
    assert all(isinstance(item["score"], float) for item in results)
    assert results[0]["score"] >= results[1]["score"]


@pytest.mark.parametrize(
    ("query", "expected_chunk_id"),
    [
        ("Uruguay 1930", "c1"),
        ("Brazil 1958", "c2"),
        ("Spain 2010", "c3"),
        ("Uruguay host country", "c1"),
        ("Brazil tournament winner", "c2"),
    ],
)
def test_five_queries_return_reasonable_results(
    retriever: DenseRetriever,
    chunks: list[dict],
    query: str,
    expected_chunk_id: str,
) -> None:
    retriever.build_index(chunks)

    results = retriever.retrieve(query, top_k=1)

    assert results[0]["chunk_id"] == expected_chunk_id


def test_top_k_and_empty_query(retriever: DenseRetriever, chunks: list[dict]) -> None:
    retriever.build_index(chunks)

    assert len(retriever.retrieve("Brazil", top_k=100)) == len(chunks)
    assert retriever.retrieve("   ") == []


def test_invalid_corpus_and_parameters(retriever: DenseRetriever) -> None:
    with pytest.raises(ValueError):
        retriever.build_index([])
    retriever.build_index([
        {"chunk_id": "c1", "doc_id": "d1", "text": "Brazil won."}
    ])
    with pytest.raises(ValueError):
        retriever.retrieve("Brazil", top_k=0)


def test_unbuilt_index() -> None:
    with pytest.raises(RuntimeError):
        DenseRetriever(model=FakeEncoder()).retrieve("Brazil")


def test_duplicate_chunk_ids_are_rejected(retriever: DenseRetriever, chunks: list[dict]) -> None:
    with pytest.raises(ValueError, match="Duplicate"):
        retriever.build_index([chunks[0], chunks[0]])


def test_save_and_load(retriever: DenseRetriever, chunks: list[dict], tmp_path) -> None:
    retriever.build_index(chunks)
    before = retriever.retrieve("Brazil", top_k=2)
    retriever.save(tmp_path)

    restored = DenseRetriever.load(tmp_path, model=FakeEncoder())

    assert restored.retrieve("Brazil", top_k=2) == before


def test_load_rejects_different_corpus_version(
    retriever: DenseRetriever, chunks: list[dict], tmp_path
) -> None:
    retriever.build_index(chunks)
    retriever.save(tmp_path)
    with pytest.raises(ValueError, match="corpus_version mismatch"):
        DenseRetriever.load(tmp_path, model=FakeEncoder(), corpus_version="v1.1")
