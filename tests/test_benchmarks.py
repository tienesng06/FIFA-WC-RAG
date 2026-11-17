import json

from scripts import resolve_gold, validate_benchmark
from scripts.evaluate import create_result_run, run_manifest_for, validate_compatible_runs
import pytest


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


def test_evaluate_refuses_mismatched_run_manifests(tmp_path):
    first = tmp_path / "first"
    second = tmp_path / "second"
    first.mkdir()
    second.mkdir()
    (first / "run_manifest.json").write_text(json.dumps({
        "corpus_version": "v1", "benchmark_version": "v1",
    }), encoding="utf-8")
    (second / "run_manifest.json").write_text(json.dumps({
        "corpus_version": "v1.1", "benchmark_version": "v2",
    }), encoding="utf-8")
    with pytest.raises(ValueError, match="Cannot compare runs"):
        validate_compatible_runs([first, second])
    assert len(validate_compatible_runs([first, second], allow_mismatch=True)) == 2


def test_evaluate_reads_manifest_beside_predictions_and_creates_results(tmp_path):
    prediction_run = tmp_path / "predictions" / "run-1"
    prediction_run.mkdir(parents=True)
    manifest = {"run_id": "run-1", "corpus_version": "v1", "benchmark_version": "v1"}
    (prediction_run / "run_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    prediction_file = prediction_run / "predictions.jsonl"
    prediction_file.write_text('{"question_id":"q1"}\n', encoding="utf-8")

    assert run_manifest_for(prediction_file) == manifest
    results = create_result_run(manifest, tmp_path / "results")
    assert json.loads((results / "run_manifest.json").read_text(encoding="utf-8")) == manifest


def test_validate_benchmark_checks_acceptable_passages(monkeypatch, tmp_path):
    _fake_paths(monkeypatch, tmp_path)
    benchmark = tmp_path / "benchmark/questions.json"
    benchmark.parent.mkdir()
    benchmark.write_text(json.dumps([
        {"id": "q1", "gold_passages": ["c1"], "gold_documents": ["d1"], "num_hops": 1,
         "acceptable_passages": ["c1", "c2"]},
        {"id": "q2", "gold_passages": ["c1"], "gold_documents": ["d1"], "num_hops": 1,
         "acceptable_passages": ["c2", "missing"]},
    ]), encoding="utf-8")
    errors = [error for error in validate_benchmark.validate_benchmark(benchmark, "v1")]
    assert all(error["id"] == "q2" for error in errors)
    assert any("unknown acceptable chunk_id: missing" in error["error"] for error in errors)
    assert any("include every gold passage" in error["error"] for error in errors)


def test_v1_acceptable_passages_match_reviewed_annotations():
    from src.utils.io_utils import corpus_paths

    annotations = json.loads(open(
        "benchmark/annotations/v1_acceptable_passages.json", encoding="utf-8",
    ).read())
    questions = json.loads(open("benchmark/v1/questions.json", encoding="utf-8").read())
    chunks = {}
    for line in corpus_paths(annotations["corpus_version"])["chunks"].read_text(encoding="utf-8").splitlines():
        if line.strip():
            chunk = json.loads(line)
            chunks[chunk["chunk_id"]] = " ".join(chunk["text"].split())
    assert set(annotations["items"]) == {question["id"] for question in questions}
    for question in questions:
        accepted = annotations["items"][question["id"]]["accepted"]
        assert question["acceptable_passages"] == [item["chunk_id"] for item in accepted]
        for item in accepted:
            assert " ".join(item["quote"].split()) in chunks[item["chunk_id"]], item


def test_resolve_fact_evidence_writes_passage_groups(monkeypatch, tmp_path):
    paths = _fake_paths(monkeypatch, tmp_path)
    with paths["chunks"].open("a", encoding="utf-8") as file:
        file.write(json.dumps({"chunk_id": "c3", "doc_id": "d1", "text": "Team  X were the WINNER was team x."}) + "\n")
        file.write(json.dumps({"chunk_id": "c4", "doc_id": "d2", "text": "The winner was Team X."}) + "\n")
    benchmark = tmp_path / "benchmark/questions.json"
    benchmark.parent.mkdir()
    benchmark.write_text(json.dumps([{"id": "q1", "gold_answer": "Team X", "gold_documents": ["d1"],
                                      "gold_passages": ["old"], "num_hops": 1}]), encoding="utf-8")
    evidence = tmp_path / "evidence.json"
    evidence.write_text(json.dumps({"schema_version": "gold-evidence-2", "items": {"q1": [
        {"fact": "winner", "quotes": [{"doc_id": "d1", "quote": "winner was Team X"}, {"doc_id": "d1", "quote": "not there"}]},
        {"fact": "score", "quotes": [{"doc_id": "d1", "quote": "final score was 2–1"}]}]}}), encoding="utf-8")
    output, report = resolve_gold.resolve_fact_evidence(benchmark, evidence, "v1.1", tmp_path / "out")
    [item] = json.loads(output.read_text(encoding="utf-8"))
    assert item["gold_passage_groups"] == [["c1", "c3"], ["c2"]]  # d2 is excluded by doc_id; case/space folded
    assert item["gold_passages"] == ["c1", "c2"] and item["acceptable_passages"] == ["c1", "c3", "c2"]
    assert item["gold_documents"] == ["d1"]
    assert report["unresolved_facts"] == {} and report["quotes_not_found"] == {"q1": ["d1: 'not there'"]}
