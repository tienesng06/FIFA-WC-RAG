"""Evaluate frozen predictions using Member B's Week 5 configuration."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from uuid import uuid4

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.evaluation.answer_metrics import ABSTENTION, score_answer
from src.evaluation.citation_metrics import citation_precision, citation_recall, validate_annotations
from src.evaluation.error_analysis import relevant_passages
from src.evaluation.retrieval_metrics import all_support_recall, mrr, recall_at_k
from src.utils.io_utils import load_json, load_jsonl, sha256_file

METRIC_VERSION = "week5-a-002"


def resolve(path):
    path = Path(path)
    return path if path.is_absolute() else PROJECT_ROOT / path


def run_manifest_for(path):
    path = Path(path)
    candidate = path / "run_manifest.json" if path.is_dir() else path
    if candidate.name != "run_manifest.json":
        candidate = candidate.parent / "run_manifest.json"
    return load_json(str(candidate)) if candidate.is_file() else None


def create_result_run(manifest, results_root=PROJECT_ROOT / "outputs/results"):
    run_id = manifest["run_id"]
    if not isinstance(run_id, str) or Path(run_id).name != run_id or run_id in {".", ".."}:
        raise ValueError("Invalid run_id")
    directory = Path(results_root) / run_id
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / "run_manifest.json"
    if target.exists():
        if load_json(str(target)) != manifest:
            raise ValueError("A different result manifest already exists")
    else:
        target.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return directory


def validate_compatible_runs(paths, allow_mismatch=False):
    manifests = [run_manifest_for(path) for path in paths]
    known = [item for item in manifests if item is not None]
    keys = ("corpus_version", "corpus_sha256", "benchmark_version",
            "benchmark_file_sha256", "model_name", "temperature", "seed",
            "prompt_version", "top_k", "pipeline")
    for key in keys:
        if len({item.get(key) for item in known}) > 1 and not allow_mismatch:
            raise ValueError(f"Cannot compare runs: different {key}")
    return manifests


def average(rows):
    result = {"n_questions": len(rows)}
    keys = sorted({key for row in rows for key in row if key not in {"question_id", "question_type", "status"}})
    for key in keys:
        values = [row[key] for row in rows if row.get(key) is not None]
        result[key] = {"value": sum(values) / len(values) if values else None, "n": len(values)}
    return result


def score_records(questions, predictions, cutoffs, depth):
    if type(depth) is not int or depth < 1:
        raise ValueError("Manifest top_k must be a positive integer")
    if not cutoffs or any(type(k) is not int or k < 1 for k in cutoffs):
        raise ValueError("retrieval_cutoffs must contain positive integers")
    by_id = {}
    question_ids = {question["id"] for question in questions}
    for record in predictions:
        qid = record["question_id"]
        if qid not in question_ids or qid in by_id:
            raise ValueError(f"Unknown or duplicate prediction: {qid}")
        if record.get("status") not in {"success", "error"}:
            raise ValueError(f"{qid}: real success/error predictions required; dry-run is not scoreable")
        by_id[qid] = record
    rows = []
    counts = Counter()
    for question in questions:
        record = by_id.get(question["id"])
        status = record["status"] if record else "missing"
        passages = record.get("retrieved_passages", []) if record else []
        if not isinstance(passages, list) or len(passages) > depth:
            raise ValueError("Invalid retrieved_passages or ranking exceeds manifest top_k")
        for passage in passages:
            if not isinstance(passage, dict) or not all(
                isinstance(passage.get(key), str) and passage[key].strip() for key in ("chunk_id", "doc_id")
            ):
                raise ValueError("Each passage needs chunk_id and doc_id")
        ids = [passage["chunk_id"] for passage in passages]
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate chunk IDs in saved ranking")
        relevant = relevant_passages(question)
        row = {"question_id": question["id"], "question_type": question["question_type"], "status": status}
        for k in cutoffs:
            available = k <= depth
            docs = list(dict.fromkeys(passage["doc_id"] for passage in passages[:k]))
            gold_p, gold_d = question["gold_passages"], question["gold_documents"]
            row[f"recall@{k}"] = recall_at_k(ids, relevant, k) if available and relevant else None
            row[f"all_gold_passages@{k}"] = all_support_recall(ids, gold_p, k) if available and gold_p else None
            row[f"all_gold_documents@{k}"] = all_support_recall(docs, gold_d, k) if available and gold_d else None
        row[f"mrr@{depth}"] = mrr(ids, relevant) if relevant else None
        answer = record.get("answer", "") if record else ""
        row.update(score_answer(answer, question["gold_answer"], question.get("accepted_answers"), status))
        counts[status] += 1
        counts["abstained"] += int(status == "success" and answer.strip() == ABSTENTION)
        rows.append(row)
    categories = sorted({row["question_type"] for row in rows})
    return {
        "overall": average(rows),
        "per_category": {name: average([row for row in rows if row["question_type"] == name]) for name in categories},
        "counts": {name: counts[name] for name in ("success", "error", "missing", "abstained")},
        "per_question": rows,
    }


def validate_questions(questions):
    if not isinstance(questions, list) or not questions:
        raise ValueError("Benchmark must be a non-empty list")
    seen = set()
    for question in questions:
        for key in ("id", "question", "question_type", "gold_answer"):
            if not isinstance(question.get(key), str) or not question[key].strip():
                raise ValueError(f"Invalid benchmark {key}")
        if question["id"] in seen:
            raise ValueError("Duplicate benchmark ID")
        seen.add(question["id"])
        for key in ("gold_passages", "gold_documents", "accepted_answers", "acceptable_passages"):
            values = question.get(key, [])
            if not isinstance(values, list) or not all(isinstance(x, str) and x.strip() for x in values):
                raise ValueError(f"Invalid benchmark {key}")
            if len(values) != len(set(values)):
                raise ValueError(f"Duplicate benchmark {key}")


def score_run(config, questions, run, benchmark_hash):
    directory = resolve(run["predictions"])
    source = directory / "predictions.jsonl"
    manifest = load_json(str(directory / "run_manifest.json"))
    annotation = load_json(str(resolve(run["citations"])))
    predictions = load_jsonl(str(source))
    if manifest.get("benchmark_file_sha256") != benchmark_hash:
        raise ValueError("Run benchmark hash differs from the frozen benchmark")
    if manifest.get("corpus_version") != config["corpus_version"] or not manifest.get("corpus_sha256"):
        raise ValueError("Missing/mismatched corpus provenance")
    if manifest.get("retriever") != run["retriever"]:
        raise ValueError("Configured retriever differs from run manifest")
    if not manifest.get("model_name") or not manifest.get("prompt_version"):
        raise ValueError("Run manifest needs model_name and prompt_version")
    if "temperature" not in manifest:
        raise ValueError("Run manifest needs an explicit temperature")
    if annotation.get("run_id") != manifest.get("run_id"):
        raise ValueError("Citation annotation run_id mismatch")
    if annotation.get("benchmark_file_sha256") != benchmark_hash:
        raise ValueError("Citation annotation benchmark hash mismatch")
    if annotation.get("predictions_sha256") != sha256_file(source):
        raise ValueError("Predictions changed since annotation; use B's original files")
    problems = validate_annotations(annotation, predictions)
    if problems:
        raise ValueError("Citation annotation mismatch: " + "; ".join(problems[:5]))
    result = score_records(questions, predictions, config["retrieval_cutoffs"], manifest["top_k"])
    eligible = {record["question_id"] for record in predictions
                if record["status"] == "success" and record["answer"].strip() != ABSTENTION}
    items = [item for item in annotation["items"] if item["question_id"] in eligible]
    result["citations"] = {
        "review_status": annotation.get("review_status", "unknown"),
        "provisional": annotation.get("review_status") != "reviewed",
        "n_eligible_answers": len(items),
        "n_claims": sum(len(item["claims"]) for item in items),
        "n_pairs": sum(len(claim["support"]) for item in items for claim in item["claims"]),
        "precision_strict": citation_precision([], items, 2),
        "recall_strict": citation_recall([], items, 2),
        "precision_lenient": citation_precision([], items, 1),
        "recall_lenient": citation_recall([], items, 1),
    }
    result["inputs"] = {
        "manifest": manifest, "predictions_sha256": sha256_file(source),
        "annotations_sha256": sha256_file(resolve(run["citations"])),
    }
    result["retriever"] = run["retriever"]
    return result


def render_report(reports):
    lines = ["# Week 5 V1 evaluation", "",
             "Citation annotations may be drafts; check review_status before publishing.",
             "Recall uses acceptable_passages (any hit). All-gold metrics use required gold IDs.",
             "Cutoffs deeper than saved top_k are N/A; MRR is bounded by saved depth.", "",
             "| Retriever | Metric | Value | N |", "|---|---|---:|---:|"]
    for report in reports:
        for key, score in report["overall"].items():
            if isinstance(score, dict):
                value = "N/A" if score["value"] is None else f'{score["value"]:.4f}'
                lines.append(f'| {report["retriever"]} | {key} | {value} | {score["n"]} |')
        lines.extend(["", f'{report["retriever"]} counts: {report["counts"]}',
                      f'Citation metrics: {report["citations"]}', ""])
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/eval.yaml")
    parser.add_argument("--out", default="outputs/results/week5_v1_metrics")
    parser.add_argument("--check-inputs", action="store_true")
    args = parser.parse_args(argv)
    config = yaml.safe_load(resolve(args.config).read_text(encoding="utf-8"))
    if config.get("relevance") != "acceptable_passages":
        raise ValueError("This V1 scorer requires acceptable_passages relevance")
    if config.get("answer_normalization") != "lowercase, strip punctuation and articles, collapse whitespace":
        raise ValueError("Unsupported answer normalization; agree changes with B first")
    runs = config["prediction_runs"]
    needed = [resolve(config["benchmark"])]
    for run in runs:
        needed.extend([resolve(run["predictions"]) / "predictions.jsonl",
                       resolve(run["predictions"]) / "run_manifest.json", resolve(run["citations"])])
    missing = [path for path in needed if not path.is_file()]
    if missing:
        print("Missing frozen input files:")
        for path in missing:
            print(" ", path)
        print("Ask B for the two original run folders; no API key is needed.")
        return 1
    benchmark = resolve(config["benchmark"])
    benchmark_hash = sha256_file(benchmark)
    if benchmark_hash != config["benchmark_file_sha256"]:
        raise ValueError("Benchmark SHA-256 differs from configs/eval.yaml")
    questions = load_json(str(benchmark))
    validate_questions(questions)
    validate_compatible_runs([resolve(run["predictions"]) for run in runs])
    reports = [score_run(config, questions, run, benchmark_hash) for run in runs]
    if args.check_inputs:
        print("Frozen inputs validated for", len(reports), "runs")
        return 0
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    output = resolve(args.out) / f"{stamp}_{uuid4().hex[:8]}"
    output.mkdir(parents=True, exist_ok=False)
    payload = {
        "metric_version": METRIC_VERSION, "config": config,
        "benchmark_sha256": benchmark_hash,
        "evaluator_sha256": sha256_file(Path(__file__)),
        "metric_sources_sha256": {
            name: sha256_file(resolve(name)) for name in (
                "src/evaluation/retrieval_metrics.py",
                "src/evaluation/answer_metrics.py",
                "src/utils/text_utils.py",
            )
        },
        "notes": [
            "Handoff reports a source git_commit mismatch; manifests are preserved verbatim.",
            "Citation labels require pilot agreement and human review before final reporting.",
        ],
        "reports": reports,
    }
    (output / "metrics.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output / "report.md").write_text(render_report(reports), encoding="utf-8")
    for report in reports:
        print(report["retriever"], report["counts"])
    print("Results:", output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())