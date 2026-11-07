"""Run the Week 4 RAG V1 baseline.

Examples, from the project root:
    python -m scripts.run_rag --retriever bm25 --limit 5 --dry-run
    python -m scripts.run_rag --retriever bm25 --model dsv4flash --limit 5
    python -m scripts.run_rag --retriever dense --model gpt54mini
    python -m scripts.run_rag --retriever hybrid --model dsv4flash

An empty configs/rag_v1.yaml uses defaults. Optional YAML keys:
retrieval_config, benchmark_path, retriever, top_k, output_path, models,
model, timeout_s, max_retries, output_mode. Each models: entry, merged with the
shared timeout_s/max_retries/output_mode, supplies Generator keyword
arguments; --model (or model:) picks one. A legacy generator: mapping is still
accepted. Generator.generate(prompt, passages) returns
answer/citations/raw_response/metadata.
--dry-run performs retrieval and prompt construction without calling an LLM.
"""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import time
from zoneinfo import ZoneInfo

import yaml


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.generation.prompt_builder import PromptBuilder
from src.generation.rag_pipeline import RAGPipelineV1
from src.utils.io_utils import corpus_paths, create_run_manifest


def project_path(value: str | Path) -> Path:
    path = Path(value)
    return path if path.is_absolute() else PROJECT_ROOT / path


def load_yaml(path: Path) -> dict:
    with path.open(encoding="utf-8") as file:
        data = yaml.safe_load(file)
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ValueError(f"Configuration must be a YAML mapping: {path}")
    return data


def load_retriever(method: str, retrieval_config: dict, corpus_version: str):
    paths = corpus_paths(corpus_version)
    if method == "hybrid":
        from src.retrieval.hybrid_retriever import HybridRetriever
        params = (retrieval_config.get("hybrid") or {}).get("params") or {}
        return HybridRetriever.load(
            paths["bm25_index"], paths["dense_index"],
            rrf_k=params.get("rrf_k", 60),
            candidate_k=params.get("candidate_k", 50),
            corpus_version=corpus_version,
        )
    index_dir = paths[f"{method}_index"]
    if method == "bm25":
        from src.retrieval.bm25_retriever import BM25Retriever
        return BM25Retriever.load(index_dir, corpus_version=corpus_version)
    from src.retrieval.dense_retriever import DenseRetriever
    return DenseRetriever.load(index_dir, corpus_version=corpus_version)


GENERATOR_RUN_KEYS = ("timeout_s", "max_retries", "output_mode")


def select_generator_params(
    config: dict, model_key: str | None, required: bool,
) -> tuple[dict, str | None]:
    """Return Generator kwargs from a models: entry plus shared run settings.

    A legacy generator: mapping is used as-is when models: is absent.
    """
    models = config.get("models")
    if models is None:
        generator_params = config.get("generator", {})
        if not isinstance(generator_params, dict):
            raise ValueError("generator configuration must be a mapping.")
        return generator_params, None
    if not isinstance(models, dict) or not models:
        raise ValueError("models must be a non-empty mapping.")
    if model_key is None:
        model_key = config.get("model")
    if model_key is None and len(models) == 1:
        model_key = next(iter(models))
    if model_key is None:
        if required:
            raise ValueError(f"Choose a generator with --model: {sorted(models)}")
        return {}, None
    if model_key not in models or not isinstance(models[model_key], dict):
        raise ValueError(f"Unknown model {model_key!r}; choose from {sorted(models)}")
    shared = {key: config[key] for key in GENERATOR_RUN_KEYS if key in config}
    return {**shared, **models[model_key]}, model_key


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the RAG V1 benchmark.")
    parser.add_argument("--config", default="configs/rag_v1.yaml")
    parser.add_argument("--retriever", choices=["bm25", "dense", "hybrid"])
    parser.add_argument("--model", help="Key under models: in the config.")
    parser.add_argument("--corpus-version")
    parser.add_argument("--top-k", type=int)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--output")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    config = load_yaml(project_path(args.config))
    corpus_version = args.corpus_version or config.get("corpus_version", "v1")
    paths = corpus_paths(corpus_version)
    method = args.retriever or config.get("retriever", "bm25")
    if method not in ("bm25", "dense", "hybrid"):
        raise ValueError("retriever must be bm25, dense or hybrid.")
    top_k = args.top_k if args.top_k is not None else config.get("top_k", 5)
    if type(top_k) is not int or top_k <= 0:
        raise ValueError("top_k must be a positive integer.")
    if args.limit is not None and args.limit <= 0:
        raise ValueError("limit must be a positive integer.")

    benchmark_path = project_path(
        config.get("benchmark_path", "benchmark/v1/questions.json")
    )
    with benchmark_path.open(encoding="utf-8") as file:
        questions = json.load(file)
    if not isinstance(questions, list) or not questions:
        raise ValueError("Benchmark must contain a non-empty list of questions.")
    seen_ids = set()
    for item in questions:
        if not isinstance(item, dict):
            raise ValueError("Every benchmark item must be a dictionary.")
        for field in ("id", "question"):
            if not isinstance(item.get(field), str) or not item[field].strip():
                raise ValueError(f"Missing or invalid benchmark field: {field}")
        if item["id"] in seen_ids:
            raise ValueError(f"Duplicate benchmark question ID: {item['id']}")
        seen_ids.add(item["id"])
    selected = questions[:args.limit] if args.limit is not None else questions

    retrieval_config = load_yaml(project_path( config.get("retrieval_config", "configs/retrieval.yaml")
    ))
    retriever = load_retriever(method, retrieval_config, corpus_version)
    prompt_builder = PromptBuilder()
    generator_params, model_key = select_generator_params(
        config, args.model, required=not args.dry_run,
    )

    generator = None
    if not args.dry_run:
        from src.generation.generator import Generator
        generator = Generator(**generator_params)
    pipeline = RAGPipelineV1(retriever, generator, prompt_builder)

    started_at = datetime.now(timezone.utc).isoformat()

    public_keys = (
        "provider", "model", "model_name", "base_url", "temperature", "seed",
        "timeout", "timeout_seconds", "timeout_s", "max_retries", "output_mode",
        "price_in_per_m", "price_out_per_m",
    )
    public_settings = {
        key: generator_params[key] for key in public_keys if key in generator_params
    }
    model_name = getattr(generator, "model_name", None) or public_settings.get("model_name") or public_settings.get("model")
    temperature = getattr(generator, "temperature", public_settings.get("temperature"))
    seed = getattr(generator, "seed", public_settings.get("seed"))
    prompt_version = prompt_builder.VERSION
    run_time = datetime.now(ZoneInfo("Asia/Ho_Chi_Minh"))
    run_id = f"{run_time:%Y%m%d-%H%M%S}_v1_{method}_k{top_k}"
    prediction_root = project_path("outputs/logs" if args.dry_run else "outputs/predictions")
    while (prediction_root / run_id).exists():
        time.sleep(0.2)
        run_time = datetime.now(ZoneInfo("Asia/Ho_Chi_Minh"))
        run_id = f"{run_time:%Y%m%d-%H%M%S}_v1_{method}_k{top_k}"
    run_manifest = create_run_manifest(
        corpus_version=corpus_version,
        benchmark_version=benchmark_path.parent.name,
        benchmark_file=benchmark_path,
        retriever=method,
        top_k=top_k,
        pipeline="v1",
        model_name=model_name,
        temperature=temperature,
        seed=seed,
        prompt_version=prompt_version,
        now=run_time,
    )
    output_dir = prediction_root / run_manifest["run_id"]
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "run_manifest.json").write_text(
        json.dumps(run_manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    requested_output = args.output or config.get("output_path")
    output_name = Path(requested_output).name if requested_output else "predictions.jsonl"
    output = output_dir / output_name

    metadata = {
        "started_at": started_at,
        "retriever": method,
        "top_k": top_k,
        "corpus_version": corpus_version,
        "index_dir": (
            {"bm25": str(paths["bm25_index"]), "dense": str(paths["dense_index"])}
            if method == "hybrid" else str(paths[f"{method}_index"])
        ),
        "retriever_params": (retrieval_config.get(method) or {}).get("params"),
        "benchmark_sha256": hashlib.sha256(benchmark_path.read_bytes()).hexdigest(),
        "model_name": model_name,
        "temperature": temperature,
        "seed": seed,
        "prompt_version": prompt_version,
        "model_key": model_key,
        "generator_settings": public_settings,
        "run_manifest": run_manifest,
    }

    failures = 0
    total_cost = 0.0
    with output.open("x", encoding="utf-8", newline="\n") as file:
        for number, item in enumerate(selected, start=1):
            if args.dry_run:
                record = {
                    "question": item["question"], "retrieved_passages": [],
                    "prompt": "", "answer": "", "citations": [],
                    "raw_response": "", "status": "dry_run", "error": None,
                }
                try:
                    passages = retriever.retrieve(item["question"], top_k=top_k)
                    record["retrieved_passages"] = passages
                    record["prompt"] = prompt_builder.build(item["question"], passages)
                except Exception as exc:
                    record["status"] = "error"
                    record["error"] = f"{type(exc).__name__}: {exc}"
            else:
                record = pipeline.run(item["question"], top_k=top_k)

            record["question_id"] = item["id"]
            record["question_type"] = item.get("question_type")
            record["model_name"] = model_name
            record["temperature"] = temperature
            record["seed"] = seed
            record["prompt_version"] = prompt_version
            record["run_metadata"] = metadata
            file.write(json.dumps(record, ensure_ascii=False, allow_nan=False) + "\n")
            file.flush()
            failures += int(record["status"] == "error")
            total_cost += (record.get("generation_metadata") or {}).get("cost_usd") or 0.0
            print(f"[{number}/{len(selected)}] {item['id']}: {record['status']}")
            if record["error"]:
                print("  ", record["error"])

    print("Output:", output)
    print("Records:", len(selected))
    print("Failures:", failures)
    if not args.dry_run:
        print(f"Estimated cost (USD): {total_cost:.6f}")
    if args.dry_run:
        print("Dry run only: no LLM was called and no answers were generated.")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
