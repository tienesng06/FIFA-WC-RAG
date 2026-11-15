"""Score citations and build the V1 error analysis for frozen prediction runs.

Joins each run's predictions with the benchmark, its claim-level citation
annotation, and the manual root-cause labels, then writes citation metrics,
per-example records, the retrieval × answer × citation cross-table, and a
Markdown report.

Examples:
    python scripts/run_error_analysis.py --config configs/eval.yaml
    python scripts/run_error_analysis.py --config configs/eval.yaml --make-pilot 10
"""
import argparse
import hashlib
import json
from pathlib import Path
import random
import sys

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.evaluation.citation_metrics import (
    citation_report, load_citation_annotations, validate_annotations,
)
from src.evaluation.error_analysis import (
    CATEGORY_DESCRIPTIONS, build_error_table, build_examples, failures,
    markdown_table, per_category_table,
)
from src.utils.io_utils import load_jsonl


def _resolve(path: str | Path) -> Path:
    path = Path(path)
    return path if path.is_absolute() else PROJECT_ROOT / path


def load_run(run_dir: Path) -> tuple[dict, list[dict], str]:
    predictions_file = run_dir / "predictions.jsonl"
    manifest = json.loads((run_dir / "run_manifest.json").read_text(encoding="utf-8"))
    digest = hashlib.sha256(predictions_file.read_bytes()).hexdigest()
    return manifest, load_jsonl(str(predictions_file)), digest


def check_frozen_inputs(config: dict, manifest: dict, annotation: dict, digest: str) -> list[str]:
    problems = []
    expected = config.get("benchmark_file_sha256")
    if expected and manifest.get("benchmark_file_sha256") != expected:
        problems.append(f"{manifest['run_id']}: benchmark SHA-256 differs from configs/eval.yaml")
    if annotation.get("predictions_sha256") != digest:
        problems.append(f"{manifest['run_id']}: predictions.jsonl changed since it was annotated")
    if annotation.get("run_id") != manifest.get("run_id"):
        problems.append(f"{manifest['run_id']}: annotation file is for {annotation.get('run_id')}")
    return problems


def make_pilot(runs: list[tuple[dict, list[dict]]], size: int, seed: int, out_dir: Path) -> Path:
    """Write a blank form for a second annotator over a seeded shared sample.

    Answered and abstained items are sampled separately (about one in five
    abstentions) so the pilot exercises both paths.
    """
    rng = random.Random(seed)
    pool = [(manifest["run_id"], record) for manifest, records in runs for record in records]
    answered = [item for item in pool if item[1].get("citations")]
    abstained = [item for item in pool if not item[1].get("citations")]
    n_abstained = min(len(abstained), max(1, size // 5))
    sample = rng.sample(answered, min(len(answered), size - n_abstained)) + rng.sample(abstained, n_abstained)
    sample.sort(key=lambda item: (item[0], item[1]["question_id"]))
    form = {
        "schema_version": "citation-claims-pilot-1",
        "guide": "benchmark/annotations/CITATION_GUIDE.md",
        "seed": seed,
        "annotator": "",
        "instructions": "Fill answer_label and claims for every item without looking at the other annotator's file.",
        "items": [{
            "run_id": run_id,
            "question_id": record["question_id"],
            "question": record["question"],
            "answer": record["answer"],
            "output_citations": record.get("citations") or [],
            "answer_label": "",
            "claims": [],
            "notes": "",
        } for run_id, record in sample],
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"pilot_seed{seed}_blank.json"
    path.write_text(json.dumps(form, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def render_report(config: dict, run_rows: list[dict], examples: list[dict],
                  cross: list[dict], categories: list[dict], missing_labels: list[str],
                  error_labels: dict) -> str:
    retrievers = sorted({row["retriever"] for row in run_rows})
    statuses = ", ".join(f"{row['retriever']} = `{row['review_status']}`" for row in run_rows)
    reviewed = all(row["review_status"] == "reviewed" for row in run_rows)
    lines = ["# V1 citation metrics and error analysis", ""]
    lines += [f"Benchmark: `{config.get('benchmark')}` ({config.get('benchmark_revision')}), "
              f"relevance = `{config.get('relevance', 'acceptable_passages')}`.",
              f"Citation annotation review status: {statuses}."
              + ("" if reviewed else " Metrics are **provisional** until every run is reviewed."), ""]
    lines += ["## Citation quality", "",
              "Strict counts a (claim, citation) pair only when labelled 2 (fully supports); "
              "lenient also counts 1. Abstentions have no claims and are excluded.", ""]
    lines.append(markdown_table(run_rows, [
        "retriever", "run_id", "n_items_with_claims", "n_claims", "n_pairs", "uncited_claims",
        "precision_strict", "recall_strict", "precision_lenient", "recall_lenient"]))
    lines += ["## Retrieval × answer × citation", ""]
    lines.append(markdown_table(cross, ["retrieval", "answer", "citation", *retrievers, "total", "interpretation"]))
    lines += ["## Outcome categories", ""]
    counts = [{"category": name, "description": text,
               **{r: sum(e["category"] == name and e["retriever"] == r for e in examples) for r in retrievers}}
              for name, text in CATEGORY_DESCRIPTIONS.items()]
    counts = [row for row in counts if any(row[r] for r in retrievers)]
    lines.append(markdown_table(counts, ["category", *retrievers, "description"]))
    lines += ["## Per question type", ""]
    lines.append(markdown_table(categories, [
        "question_type", "retriever", "n", "retrieval_hit", "correct", "abstained", "fully_cited", "success"]))
    lines += ["## Root causes of failures", ""]
    taxonomy = error_labels.get("taxonomy", {})
    root_rows = []
    for code, text in taxonomy.items():
        hits = [e for e in examples if e.get("root_cause") == code]
        if hits:
            root_rows.append({"root_cause": code, **{r: sum(e["retriever"] == r for e in hits) for r in retrievers},
                              "definition": text})
    lines.append(markdown_table(root_rows, ["root_cause", *retrievers, "definition"]))
    lines += ["## Failure records", ""]
    failure_rows = [{
        "retriever": e["retriever"], "question_id": e["question_id"], "type": e["question_type"],
        "category": e["category"], "root_cause": e.get("root_cause"),
        "rank@k": e["first_relevant_rank"], "rank@100": e.get("first_relevant_rank_top100"), "notes": e.get("root_cause_notes", ""),
    } for e in failures(examples)]
    lines.append(markdown_table(failure_rows))
    at_risk = [item for item in error_labels.get("items", []) if item.get("kind") == "at_risk_success"]
    if at_risk:
        lines += ["## At-risk successes", ""]
        lines.append(markdown_table([{
            "run_id": item["run_id"], "question_id": item["question_id"],
            "root_cause": item["root_cause"], "notes": item["notes"]} for item in at_risk]))
    if missing_labels:
        lines += ["## Failures without a root-cause label", ""] + [f"- {label}" for label in missing_labels] + [""]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--config", default="configs/eval.yaml")
    parser.add_argument("--out", help="Output directory (default: error_analysis.output_dir in the config)")
    parser.add_argument("--make-pilot", type=int, metavar="N",
                        help="Write a blank N-item pilot form for double annotation and exit")
    args = parser.parse_args()

    config = yaml.safe_load(_resolve(args.config).read_text(encoding="utf-8")) or {}
    section = config.get("error_analysis", {})
    questions = {q["id"]: q for q in json.loads(_resolve(config["benchmark"]).read_text(encoding="utf-8"))}
    runs = []
    for run in config["prediction_runs"]:
        run_dir = _resolve(run["predictions"])
        manifest, predictions, digest = load_run(run_dir)
        runs.append((run, manifest, predictions, digest))

    if args.make_pilot:
        path = make_pilot([(m, p) for _, m, p, _ in runs], args.make_pilot,
                          section.get("pilot_seed", 2026), _resolve(section["pilot_dir"]))
        print(f"Pilot form: {path}")
        return 0

    # error_labels may list several files (e.g. frozen V1 labels + an ablation run's labels).
    label_paths = section["error_labels"]
    label_files = [json.loads(_resolve(p).read_text(encoding="utf-8"))
                   for p in ([label_paths] if isinstance(label_paths, str) else label_paths)]
    error_labels = {**label_files[0], "items": [i for f in label_files for i in f["items"]]}
    root_causes = {(item["run_id"], item["question_id"]): item
                   for item in error_labels["items"] if item.get("kind", "failure") == "failure"}
    problems: list[str] = []
    run_rows: list[dict] = []
    examples: list[dict] = []
    for run, manifest, predictions, digest in runs:
        annotation = load_citation_annotations(_resolve(run["citations"]))
        problems += check_frozen_inputs(config, manifest, annotation, digest)
        problems += [f"{manifest['run_id']}: {p}" for p in validate_annotations(annotation, predictions)]
        report = citation_report(predictions, annotation)
        run_rows.append({"retriever": manifest["retriever"], "run_id": manifest["run_id"],
                         "review_status": annotation.get("review_status"), **report})
        examples += build_examples(predictions, questions, annotation["items"], root_causes, manifest["run_id"])
    if problems:
        print("Input problems:", *problems, sep="\n  ", file=sys.stderr)
        return 1

    missing = [f"{e['run_id']} {e['question_id']} ({e['category']})"
               for e in failures(examples) if not e.get("root_cause")]
    cross = build_error_table(examples)
    categories = per_category_table(examples)
    out_dir = _resolve(args.out or section["output_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "citation_metrics.json").write_text(json.dumps(run_rows, indent=2) + "\n", encoding="utf-8")
    (out_dir / "cross_table.json").write_text(json.dumps(cross, indent=2) + "\n", encoding="utf-8")
    (out_dir / "per_question_type.json").write_text(json.dumps(categories, indent=2) + "\n", encoding="utf-8")
    with (out_dir / "examples.jsonl").open("w", encoding="utf-8") as file:
        for example in examples:
            file.write(json.dumps(example, ensure_ascii=False) + "\n")
    (out_dir / "report.md").write_text(
        render_report(config, run_rows, examples, cross, categories, missing, error_labels), encoding="utf-8")

    for row in run_rows:
        print(f"{row['retriever']:6} citation P={row['precision_strict']:.3f} R={row['recall_strict']:.3f} "
              f"(strict; {row['n_claims']} claims, {row['n_pairs']} pairs)")
    print(f"Failures: {len(failures(examples))} of {len(examples)} examples; unlabelled: {len(missing)}")
    print(f"Report: {out_dir / 'report.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
