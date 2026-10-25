"""
build_index.py — Phase 3 entry point.
Builds BM25 or dense vector index from the processed corpus.
Usage:
    python scripts/build_index.py --method bm25  --config configs/retrieval.yaml
    python scripts/build_index.py --method dense --config configs/retrieval.yaml
"""

import argparse
import json
from pathlib import Path
import sys

import yaml


# Allow `python scripts/build_index.py` to resolve the project-level `src` package.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def main():
    parser = argparse.ArgumentParser(description="Build a retrieval index.")
    parser.add_argument("--method", choices=["bm25","dense"], required=True)
    parser.add_argument("--config", default="configs/retrieval.yaml")
    parser.add_argument("--corpus-version")
    args = parser.parse_args()

    with Path(args.config).open(encoding="utf-8") as file:
        config = yaml.safe_load(file)

    version = args.corpus_version or config.get("corpus_version", "v1")
    from src.utils.io_utils import corpus_paths
    paths = corpus_paths(version)

    settings = config[args.method]
    params = settings.get("params", {})

    if args.method == "bm25":
        from src.retrieval.bm25_retriever import BM25Retriever
        retriever = BM25Retriever(corpus_version=version, **params)
    else:
        from src.retrieval.dense_retriever import DenseRetriever
        retriever = DenseRetriever(corpus_version=version, **params)

    if not callable(getattr(retriever,"save",None)):
        raise NotImplementedError(
            f"{args.method} must implement save(index_dir) before building."
        )

    corpus_path = paths["chunks"]

    with corpus_path.open(encoding="utf-8") as file:
        chunks = [json.loads(line) for line in file if line.strip()]
    
    if not chunks:
        raise ValueError("Corpus contains no chunks.")

    retriever.build_index(chunks)
    index_dir = paths[f"{args.method}_index"]
    retriever.save(index_dir)

    print("Method:", args.method)
    print("Chunks indexed:", len(chunks))
    print("Corpus version:", version)
    print("Index directory:", index_dir)


if __name__ == "__main__":
    main()
