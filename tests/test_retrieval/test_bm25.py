"""
test_bm25.py — Unit tests for BM25Retriever.
"""
import json
from pathlib import Path

import pytest

from src.retrieval.bm25_retriever import BM25Retriever
from src.utils.text_utils import tokenise
from src.utils.io_utils import corpus_paths



CASES = [
    ("Uruguay won the 1930 tournament.", "Who won in 1930?"),
    ("Brazil won the 1958 tournament.", "Who won in 1958?"),
    ("Qatar hosted the 2022 tournament.", "Who hosted in 2022?"),
    ("Zidane received the Golden Ball in 2006.", "Zidane Golden Ball"),
    ("Spain won the 2010 tournament.", "Who won in 2010?"),
]

@pytest.fixture
def retriever():
    chunks = [
        {"chunk_id":f"c{i}", "doc_id":f"d{i}", "text": text}
        for i, (text,_) in enumerate(CASES)
    ]

    model = BM25Retriever()
    model.build_index(chunks)
    return model

@pytest.mark.parametrize("index",range(5))
def test_five_known_queries(retriever, index):
    results = retriever.retrieve(CASES[index][1], top_k=3)

    assert results[0]["chunk_id"] == f"c{index}"
    assert len(results) == 3

    assert all(
        {"chunk_id","doc_id","text","score"}<=item.keys()
        for item in results
    )

    scores = [item["score"] for item in results]

    assert all(isinstance(score, float) for score in scores)
    assert scores == sorted(scores, reverse=True)

def test_tokenise():
    assert tokenise("FIFA 2022: Argentina-France!") == [
        "fifa","2022","argentina","france"
    ]

def test_empty_and_unknown_queries(retriever):
    assert retriever.retrieve(" ") == []
    assert retriever.retrieve("zzzzunknownterm") == []

def test_invalid_top_k(retriever):
    with pytest.raises(ValueError):
        retriever.retrieve("1930",top_k=0)

def test_top_k_larger_than_corpus(retriever):
    assert len(retriever.retrieve("1930",top_k=100)) == 5

def test_unbuilt_index():
    with pytest.raises(RuntimeError):
        BM25Retriever().retrieve("1930")

def test_invalid_corpus():
    model = BM25Retriever()

    with pytest.raises(ValueError):
        model.build_index([])

    chunk = {
        "chunk_id": "c1",
        "doc_id": "d1",
        "text": "Football"
    }

    with pytest.raises(ValueError,match="Duplicate"):
        model.build_index([chunk, chunk])

def test_save_load(retriever, tmp_path):
    before = retriever.retrieve("1930", top_k=3)

    retriever.save(tmp_path)
    restored = BM25Retriever.load(tmp_path)

    assert restored.retrieve("1930", top_k=3) == before


def test_load_rejects_different_corpus_version(retriever, tmp_path):
    retriever.save(tmp_path)
    with pytest.raises(ValueError, match="corpus_version mismatch"):
        BM25Retriever.load(tmp_path, corpus_version="v1.1")


def test_load_rejects_different_corpus_version(retriever, tmp_path):
    retriever.save(tmp_path)
    with pytest.raises(ValueError, match="corpus_version mismatch"):
        BM25Retriever.load(tmp_path, corpus_version="v1.1")

def test_real_corpus_five_queries():
    root = Path(__file__).resolve().parents[2]

    with corpus_paths("v1")["chunks"].open(encoding="utf-8") as file:
        chunks = [json.loads(line) for line in file if line.strip()]

    model = BM25Retriever()
    model.build_index(chunks)

    queries = [
        "Which team won the 2022 FIFA World Cup?",
        "Which country hosted the 1966 FIFA World Cup?",
        "Where was the 2014 FIFA World Cup final played?",
        "Who won the Golden Ball at the 2006 FIFA World Cup?",
        "How many teams participated in the 1998 FIFA World Cup?",
    ]

    corpus_by_id = {chunk["chunk_id"]: chunk for chunk in chunks}
    report = []

    for query in queries:
        results = model.retrieve(query, top_k=5)

        assert len(results) == 5
        assert len({item["chunk_id"] for item in results}) == 5

        for item in results:
            original = corpus_by_id[item["chunk_id"]]
            assert item["text"] == original["text"]
            assert item["doc_id"] == original["doc_id"]

        report.append({"query": query,"results": results})

        print(f"\n{query}\nTop 1:{results[0]['chunk_id']}")

        output = root / "outputs/logs/bm25_smoke.json"
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            json.dumps(report, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )











