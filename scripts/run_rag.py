"""RAG pipeline entry point, with corpus-version selection."""
import argparse
from pathlib import Path
import sys

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.utils.io_utils import corpus_paths, create_run_manifest


def main():
    parser = argparse.ArgumentParser(description="Run a configured RAG pipeline.")
    parser.add_argument("--config", default="configs/rag_v1.yaml")
    parser.add_argument("--corpus-version")
    parser.add_argument("--benchmark", default="benchmark/v1/questions.json")
    parser.add_argument("--pipeline", choices=["v1", "v2"])
    parser.add_argument("--retriever")
    parser.add_argument("--top-k", type=int)
    args = parser.parse_args()
    with Path(args.config).open(encoding="utf-8") as file:
        config = yaml.safe_load(file) or {}
    version = args.corpus_version or config.get("corpus_version", "v1")
    benchmark = Path(args.benchmark)
    pipeline = args.pipeline or config.get("pipeline", "v1")
    retriever = args.retriever or config.get("retriever", "bm25")
    top_k = args.top_k or config.get("top_k", 5)
    run = create_run_manifest(
        corpus_version=version,
        benchmark_version=benchmark.parent.name,
        benchmark_file=benchmark,
        retriever=retriever,
        top_k=top_k,
        pipeline=pipeline,
        model_name=config.get("model_name"),
        temperature=config.get("temperature"),
        seed=config.get("seed"),
        prompt_version=config.get("prompt_version", pipeline),
    )
    print(f"Corpus version: {version}")
    print(f"Chunks: {corpus_paths(version)['chunks']}")
    print(f"Run manifest prepared: outputs/predictions/{run['run_id']}/run_manifest.json")
    print("Generation is not configured in this repository skeleton; no predictions were written.")


if __name__ == "__main__":
    main()
