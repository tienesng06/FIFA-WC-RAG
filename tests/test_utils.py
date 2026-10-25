import pytest

from src.utils.io_utils import verify_corpus_manifest, write_corpus_manifest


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
