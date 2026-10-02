"""Build a reproducible JSONL chunk corpus from local World Cup text files.

Usage (from any working directory):
    python scripts/build_corpus.py --config configs/corpus.yaml
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from dataclasses import asdict
from pathlib import Path

import yaml


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.corpus.chunker import DocumentChunker  # noqa: E402
from src.corpus.cleaner import TextCleaner  # noqa: E402
from src.corpus.collector import TxtFileLoader  # noqa: E402


def _repo_path(value: str) -> Path:
    path = Path(value).expanduser()
    return path if path.is_absolute() else REPO_ROOT / path


def build_corpus(config_path: str | Path) -> dict:
    """Load, clean, chunk and write JSONL; return a small build summary."""
    with Path(config_path).open(encoding="utf-8") as source:
        config = yaml.safe_load(source)
    if not isinstance(config, dict) or config.get("data_source") != "local":
        raise ValueError("Corpus config must be a mapping with data_source: local")

    raw_dir = _repo_path(config["raw_dir"])
    output = _repo_path(config["processed_path"])
    chunk_config = config.get("chunking", {})
    if not isinstance(chunk_config, dict):
        raise ValueError("chunking must be a YAML mapping")

    loader = TxtFileLoader(raw_dir)
    cleaner = TextCleaner()
    chunker = DocumentChunker(
        max_tokens=int(chunk_config.get("max_tokens", 200)),
        overlap=int(chunk_config.get("overlap", 30)),
    )

    documents = loader.load()
    records: list[dict] = []
    for document in documents:
        cleaned_text = cleaner.clean(document["text"])
        if not cleaned_text:
            raise ValueError(f"No usable text after cleaning: {document['source_file']}")
        clean_document = {**document, "text": cleaned_text}
        for chunk in chunker.chunk(clean_document):
            records.append(
                {
                    **asdict(chunk),
                    "year": document["year"],
                    "source_file": document["source_file"],
                    "source_sha256": document["source_sha256"],
                }
            )

    if not records:
        raise ValueError("No chunks generated from the input documents")

    output.parent.mkdir(parents=True, exist_ok=True)
    temp_name: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=output.parent,
            prefix=f".{output.name}.", suffix=".tmp", delete=False,
        ) as target:
            temp_name = target.name
            for record in records:
                target.write(json.dumps(record, ensure_ascii=False) + "\n")
        os.replace(temp_name, output)
    finally:
        if temp_name is not None and os.path.exists(temp_name):
            os.unlink(temp_name)

    return {"documents": len(documents), "chunks": len(records), "output": str(output)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(REPO_ROOT / "configs/corpus.yaml"))
    args = parser.parse_args()
    summary = build_corpus(_repo_path(args.config))
    print(
        f"Built {summary['chunks']} chunks from {summary['documents']} documents "
        f"-> {summary['output']}"
    )


if __name__ == "__main__":
    main()
