"""
io_utils.py — JSON/JSONL read-write helpers and path utilities.
"""
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, List
from zoneinfo import ZoneInfo

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MANIFEST_DIR = PROJECT_ROOT / "manifests"


def corpus_paths(version: str, root: str | Path = PROJECT_ROOT) -> dict[str, Path]:
    """Return the canonical data locations for a corpus release."""
    if not version or Path(version).name != version or version in {".", ".."}:
        raise ValueError(f"Invalid corpus version: {version!r}")
    root = Path(root)
    raw = root / "data" / "raw" / ("kaggle" if version == "v1" else "wikipedia")
    corpus = root / "data" / "corpus" / version
    processed = root / "data" / "processed" / version
    indices = root / "data" / "indices" / version
    return {
        "raw": raw,
        "corpus": corpus,
        "documents": corpus / "documents.jsonl",
        "processed": processed,
        "chunks": processed / "chunks.jsonl",
        "indices": indices,
        "bm25_index": indices / "bm25",
        "dense_index": indices / "dense",
    }


def load_json(path: str) -> Any:
    with Path(path).open(encoding="utf-8") as file:
        return json.load(file)


def save_json(data: Any, path: str, indent: int = 2) -> None:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", encoding="utf-8", newline="\n") as file:
        json.dump(data, file, ensure_ascii=False, indent=indent)
        file.write("\n")


def load_jsonl(path: str) -> List[dict]:
    with Path(path).open(encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


def save_jsonl(data: List[dict], path: str) -> None:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", encoding="utf-8", newline="\n") as file:
        for record in data:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_corpus_manifest(
    version: str,
    chunks_path: str | Path,
    num_docs: int,
    num_chunks: int,
    chunker_config: dict,
    source: str,
    manifest_dir: str | Path = MANIFEST_DIR,
) -> dict:
    """Write a tracked manifest describing one processed corpus version."""
    chunks = Path(chunks_path)
    manifest = {
        "corpus_version": version,
        "sha256": sha256_file(chunks),
        "num_docs": num_docs,
        "num_chunks": num_chunks,
        "chunker_config": chunker_config,
        "source": source,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    save_json(manifest, Path(manifest_dir) / f"corpus_{version}.json")
    return manifest


def verify_corpus_manifest(
    version: str,
    chunks_path: str | Path | None = None,
    manifest_dir: str | Path = MANIFEST_DIR,
) -> dict:
    """Verify the current chunks file against its recorded SHA-256."""
    manifest_path = Path(manifest_dir) / f"corpus_{version}.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Corpus manifest not found: {manifest_path}")
    manifest = load_json(str(manifest_path))
    if chunks_path is None:
        chunks_path = corpus_paths(version)["chunks"]
    actual = sha256_file(chunks_path)
    expected = manifest.get("sha256")
    if actual != expected:
        raise ValueError(
            f"Corpus {version} SHA-256 mismatch for {chunks_path}: "
            f"manifest={expected}, actual={actual}"
        )
    return manifest


def create_run_manifest(
    *,
    corpus_version: str,
    benchmark_version: str,
    benchmark_file: str | Path,
    retriever: str,
    top_k: int,
    pipeline: str,
    model_name: str | None = None,
    temperature: float | None = None,
    seed: int | None = None,
    prompt_version: str | None = None,
    outputs_root: str | Path = PROJECT_ROOT / "outputs",
    now: datetime | None = None,
) -> dict:
    """Create a reproducibility manifest in per-run prediction/result folders."""
    if top_k < 1:
        raise ValueError("top_k must be >= 1")
    local_now = now or datetime.now(ZoneInfo("Asia/Ho_Chi_Minh"))
    run_id = f"{local_now:%Y%m%d-%H%M%S}_{pipeline}_{retriever}_k{top_k}"
    corpus_manifest = verify_corpus_manifest(corpus_version)
    benchmark_file = Path(benchmark_file)
    try:
        git_commit = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=PROJECT_ROOT,
            check=True, capture_output=True, text=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        git_commit = None
    manifest = {
        "run_id": run_id,
        "corpus_version": corpus_version,
        "corpus_sha256": corpus_manifest["sha256"],
        "benchmark_version": benchmark_version,
        "benchmark_file_sha256": sha256_file(benchmark_file),
        "retriever": retriever,
        "top_k": top_k,
        "pipeline": pipeline,
        "model_name": model_name,
        "temperature": temperature,
        "seed": seed,
        "prompt_version": prompt_version,
        "git_commit": git_commit,
        "created_at": local_now.isoformat(),
    }
    root = Path(outputs_root)
    for kind in ("predictions", "results"):
        run_dir = root / kind / run_id
        run_dir.mkdir(parents=True, exist_ok=True)
        save_json(manifest, run_dir / "run_manifest.json")
    return manifest
