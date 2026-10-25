"""RAG pipeline entry point, with corpus-version selection."""
import argparse
from pathlib import Path
import sys

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.utils.io_utils import corpus_paths, verify_corpus_manifest


def main():
    parser = argparse.ArgumentParser(description="Run a configured RAG pipeline.")
    parser.add_argument("--config", default="configs/rag_v1.yaml")
    parser.add_argument("--corpus-version")
    args = parser.parse_args()
    with Path(args.config).open(encoding="utf-8") as file:
        config = yaml.safe_load(file) or {}
    version = args.corpus_version or config.get("corpus_version", "v1")
    verify_corpus_manifest(version)
    print(f"Corpus version: {version}")
    print(f"Chunks: {corpus_paths(version)['chunks']}")
    print("RAG pipeline execution requires generator/retriever settings in the config.")


if __name__ == "__main__":
    main()
