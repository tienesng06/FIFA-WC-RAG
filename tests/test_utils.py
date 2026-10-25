import pytest
from datetime import datetime
from zoneinfo import ZoneInfo

from src.utils import io_utils
from src.utils.io_utils import corpus_paths, verify_corpus_manifest, write_corpus_manifest


def test_corpus_paths_returns_versioned_layout(tmp_path):
    paths = corpus_paths("v1.1", root=tmp_path)
    assert paths["raw"] == tmp_path / "data/raw/wikipedia"
    assert paths["documents"] == tmp_path / "data/corpus/v1.1/documents.jsonl"
    assert paths["chunks"] == tmp_path / "data/processed/v1.1/chunks.jsonl"
    assert paths["bm25_index"] == tmp_path / "data/indices/v1.1/bm25"


def test_corpus_manifest_verifies_and_detects_mismatch(tmp_path):
    chunks = tmp_path / "chunks.jsonl"
    chunks.write_text('{"chunk_id":"c1"}\n', encoding="utf-8")
    manifest_dir = tmp_path / "manifests"
    manifest = write_corpus_manifest(
        "v1",
        chunks,
        num_docs=1,
        num_chunks=1,
        chunker_config={"max_tokens": 400, "overlap": 50},
        source="test",
        manifest_dir=manifest_dir,
    )

    assert manifest["sha256"]
    assert verify_corpus_manifest("v1", chunks, manifest_dir)["num_chunks"] == 1

    chunks.write_text('{"chunk_id":"changed"}\n', encoding="utf-8")
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        verify_corpus_manifest("v1", chunks, manifest_dir)


def test_run_manifest_creation_returns_manifest_without_writing(monkeypatch, tmp_path):
    now = datetime(2026, 10, 26, 10, 30, tzinfo=ZoneInfo("Asia/Ho_Chi_Minh"))
    monkeypatch.setattr(io_utils, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(io_utils, "verify_corpus_manifest", lambda version: {"sha256": "abc123"})
    benchmark = tmp_path / "questions.json"
    benchmark.write_text("[]", encoding="utf-8")
    run = io_utils.create_run_manifest(
        corpus_version="v1",
        benchmark_version="v1",
        benchmark_file=benchmark,
        retriever="bm25",
        top_k=5,
        pipeline="v1",
        model_name="test-model",
        temperature=0.0,
        seed=17,
        prompt_version="v1",
        now=now,
    )
    assert run["run_id"] == "20261026-103000_v1_bm25_k5"
    assert run["corpus_sha256"] == "abc123"
    assert run["benchmark_file_sha256"]
    assert not (tmp_path / "outputs").exists()
