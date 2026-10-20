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
    args = parser.parse_args()

    with Path(args.config).open(encoding="utf-8") as file:
        config = yaml.safe_load(file)

    settings = config[args.method]
    params = settings.get("params", {})

    if args.method == "bm25":
        from src.retrieval.bm25_retriever import BM25Retriever
        retriever = BM25Retriever(**params)
    else:
        from src.retrieval.dense_retriever import DenseRetriever
        retriever = DenseRetriever(**params) 

    if not callable(getattr(retriever,"save",None)):
        raise NotImplementedError(
            f"{args.method} must implement save(index_dir) before building."
        )

    corpus_path = Path(config["corpus_path"])

    with corpus_path.open(encoding="utf-8") as file:
        chunks = [json.loads(line) for line in file if line.strip()]
    
    if not chunks:
        raise ValueError("Corpus contains no chunks.")

    retriever.build_index(chunks)
    retriever.save(settings["index_dir"])

    print("Method:", args.method)
    print("Chunks indexed:", len(chunks))
    print("Index directory:", settings["index_dir"])    


if __name__ == "__main__":
    main()
