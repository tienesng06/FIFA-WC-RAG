"""Evaluation entry point, with corpus-version selection."""
import argparse
from pathlib import Path
import sys

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.utils.io_utils import corpus_paths


def main():
    parser = argparse.ArgumentParser(description="Evaluate a RAG prediction run.")
    parser.add_argument("--config", default="configs/eval.yaml")
    parser.add_argument("--corpus-version")
    parser.add_argument("--allow-mismatch", action="store_true")
    args = parser.parse_args()
    with Path(args.config).open(encoding="utf-8") as file:
        config = yaml.safe_load(file) or {}
    version = args.corpus_version or config.get("corpus_version", "v1")
    print(f"Corpus version: {version}")
    print(f"Chunks: {corpus_paths(version)['chunks']}")
    print("Evaluation inputs are not configured yet.")


if __name__ == "__main__":
    main()
