import pytest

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
