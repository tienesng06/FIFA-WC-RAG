import json

from scripts import resolve_gold, validate_benchmark


def _fake_paths(monkeypatch, tmp_path):
    paths = {
        "chunks": tmp_path / "processed/chunks.jsonl",
        "documents": tmp_path / "corpus/documents.jsonl",
    }
    paths["chunks"].parent.mkdir(parents=True)
    paths["chunks"].write_text(
        json.dumps({"chunk_id": "c1", "doc_id": "d1", "text": "The winner was Team X."}) + "\n"
        + json.dumps({"chunk_id": "c2", "doc_id": "d1", "text": "The final score was 2–1."}) + "\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(validate_benchmark, "corpus_paths", lambda version: paths)
    monkeypatch.setattr(resolve_gold, "corpus_paths", lambda version: paths)
    return paths


def test_validate_real_v1_and_v2_benchmarks():
    assert validate_benchmark.validate_benchmark("benchmark/v1", "v1") == []
    assert validate_benchmark.validate_benchmark("benchmark/v2", "v1") == []


def test_validate_benchmark_rejects_corrupted_fixture(monkeypatch, tmp_path):
    _fake_paths(monkeypatch, tmp_path)
    benchmark = tmp_path / "benchmark/questions.json"
    benchmark.parent.mkdir()
    benchmark.write_text(json.dumps([{
        "id": "q1", "gold_passage": "c1", "gold_document": "d1", "num_hops": 0,
    }]), encoding="utf-8")
    errors = validate_benchmark.validate_benchmark(benchmark, "v1")
    assert any("gold_passages" in error["error"] for error in errors)
    assert any("num_hops" in error["error"] for error in errors)


def test_resolve_gold_finds_quote_in_tiny_fixture(monkeypatch, tmp_path):
    _fake_paths(monkeypatch, tmp_path)
    benchmark = tmp_path / "benchmark/questions.json"
    benchmark.parent.mkdir()
    benchmark.write_text(json.dumps([{
        "id": "q1", "gold_answer": "Team X", "gold_documents": ["d1"],
        "gold_passages": ["old_chunk"], "num_hops": 1,
        "gold_evidence": [{"doc_id": "d1", "quote": "winner was Team X", "corpus_version": "old"}],
    }]), encoding="utf-8")
    output, unresolved = resolve_gold.resolve_gold(benchmark, "v1.1", tmp_path / "out")
    assert not unresolved
    resolved = json.loads(output.read_text(encoding="utf-8"))
    assert resolved[0]["gold_passages"] == ["c1"]
    assert json.loads(benchmark.read_text(encoding="utf-8"))[0]["gold_passages"] == ["old_chunk"]
