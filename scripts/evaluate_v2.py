"""Evaluate frozen runs on benchmark V2 (PLAN Week 7, Phase 8).

Compares V1-on-V2 and V2-on-V2 runs that share benchmark, corpus, retriever,
generator, temperature and prompt; they may differ only in ``pipeline`` and
``top_k`` (the experimental variables). Reuses the Week 5 metric functions so
answer and citation numbers mean the same thing as for V1.

Retrieval is scored on the evidence the generator actually saw
(``retrieved_passages``: top-k for V1, the merged deduplicated set for V2),
plus fixed cutoffs over that ranking. V2 questions need every passage in
``gold_passages`` (all-support), so a single hit is not counted as success.

Example:
    python -m scripts.evaluate_v2 --config configs/eval_v2.yaml
"""
import argparse
from collections import Counter, defaultdict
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
from src.evaluation.citation_metrics import citation_report, question_citation_scores, validate_annotations
from src.utils.io_utils import load_json, load_jsonl, sha256_file

METRIC_VERSION = "week7-v2-001"
SHARED_KEYS = ("corpus_version", "corpus_sha256", "benchmark_version", "benchmark_file_sha256",
               "retriever", "model_name", "temperature", "seed", "prompt_version")
VARIED_KEYS = ("pipeline", "top_k")

CATEGORY_DESCRIPTIONS = {
    "success": "Answer correct and every claim fully supported by its citations.",
    "citation_error": "Answer correct, but a claim is uncited or only partly supported.",
    "over_abstention": "Every gold passage was in the evidence, yet the model abstained.",
    "reasoning_failure": "Every gold passage was in the evidence, yet the answer is partial or wrong.",
    "retrieval_miss_abstained": "Some gold passage missing from the evidence; the model abstained.",
    "retrieval_miss_partial": "Some gold passage missing; the answer is partial.",
    "retrieval_miss_incorrect": "Some gold passage missing; the answer is wrong.",
    "pipeline_error": "status = error; no answer was produced.",
}


def resolve(path):
    path = Path(path)
    return path if path.is_absolute() else PROJECT_ROOT / path


def check_runs(manifests):
    """Shared settings must match; return the settings that vary across runs."""
    for key in SHARED_KEYS:
        values = {json.dumps(manifest.get(key)) for manifest in manifests}
        if len(values) > 1:
            raise ValueError(f"Cannot compare runs: different {key}")
    return {key: [manifest.get(key) for manifest in manifests] for key in VARIED_KEYS}


def support_groups(question):
    """Needed evidence as groups: every group must be hit, any member of a group suffices.

    Resolved benchmarks (scripts/resolve_gold.py --evidence) carry
    ``gold_passage_groups`` (one group of satisfying chunks per needed fact);
    otherwise every gold passage / document is its own group (original semantics).
    """
    groups = question.get("gold_passage_groups")
    if groups:
        doc_groups = [sorted({chunk_id.rsplit("_chunk_", 1)[0] for chunk_id in group}) for group in groups]
        return groups, doc_groups
    return [[passage] for passage in question["gold_passages"]], [[doc] for doc in question["gold_documents"]]


def evidence_scores(question, passages, cutoffs, depth):
    """Coverage of gold passages/documents in the evidence and at fixed cutoffs.

    ``depth`` is how deep the saved ranking may be read; deeper cutoffs are None.
    """
    ids = [passage["chunk_id"] for passage in passages]
    if len(ids) != len(set(ids)):
        raise ValueError(f"{question['id']}: duplicate chunk IDs in evidence (dedupe failed)")
    groups, doc_groups = support_groups(question)

    def hits(chunk_ids, doc_ids):
        chunk_ids, doc_ids = set(chunk_ids), set(doc_ids)
        return ([bool(chunk_ids & set(group)) for group in groups],
                [bool(doc_ids & set(group)) for group in doc_groups])

    found_p, found_d = hits(ids, (passage["doc_id"] for passage in passages))
    row = {
        "n_evidence": len(ids),
        "any_gold_passage": float(any(found_p)),
        "gold_passage_coverage": sum(found_p) / len(found_p),
        "all_gold_passages": float(all(found_p)),
        "gold_document_coverage": sum(found_d) / len(found_d),
        "all_gold_documents": float(all(found_d)),
    }
    for k in cutoffs:
        if k > depth:
            row[f"all_gold_passages@{k}"] = row[f"all_gold_documents@{k}"] = None
            continue
        top_p, top_d = hits(ids[:k], (passage["doc_id"] for passage in passages[:k]))
        row[f"all_gold_passages@{k}"] = float(all(top_p))
        row[f"all_gold_documents@{k}"] = float(all(top_d))
    return row


def categorise(all_gold, answer_label, citation_label):
    if answer_label == "error":
        return "pipeline_error"
    if answer_label == "correct":
        return "success" if citation_label == "fully_supported" else "citation_error"
    if all_gold:
        return "over_abstention" if answer_label == "abstained" else "reasoning_failure"
    return {"abstained": "retrieval_miss_abstained",
            "partial": "retrieval_miss_partial"}.get(answer_label, "retrieval_miss_incorrect")


def score_run(questions, predictions, annotation, manifest, cutoffs):
    by_id = {}
    for record in predictions:
        qid = record["question_id"]
        if qid not in questions or qid in by_id:
            raise ValueError(f"Unknown or duplicate prediction: {qid}")
        if record.get("status") not in {"success", "error"}:
            raise ValueError(f"{qid}: dry-run predictions are not scoreable")
        by_id[qid] = record
    items = {item["question_id"]: item for item in annotation["items"]}
    pipeline = manifest.get("pipeline", "v1")
    # V1 reads exactly top_k passages; V2 evidence is the merged set, read in full.
    depth = manifest["top_k"] if pipeline == "v1" else max(cutoffs)
    rows = []
    for qid, question in questions.items():
        record = by_id.get(qid)
        status = record["status"] if record else "missing"
        passages = (record or {}).get("retrieved_passages") or []
        if pipeline == "v1" and len(passages) > manifest["top_k"]:
            raise ValueError(f"{qid}: V1 ranking exceeds manifest top_k")
        row = {"question_id": qid, "question_type": question["question_type"],
               "num_hops": question.get("num_hops"), "status": status}
        row.update(evidence_scores(question, passages, cutoffs, depth))
        answer = (record or {}).get("answer", "")
        row.update(score_answer(answer, question["gold_answer"], question.get("accepted_answers"), status))
        item = items.get(qid)
        label = "error" if status != "success" else (item or {}).get("answer_label")
        if label is None:
            raise ValueError(f"{qid}: no citation annotation item")
        citation = question_citation_scores(item or {}, 2)
        row["answer_label"] = label
        row["citation_label"] = citation["label"]
        row["category"] = categorise(row["all_gold_passages"] == 1.0, label, citation["label"])
        stats = (record or {}).get("evidence_stats")
        if stats:
            if stats.get("n_merged") != len(passages):
                raise ValueError(f"{qid}: evidence_stats.n_merged != len(retrieved_passages)")
            row["n_queries"] = stats.get("n_queries")
            row["duplicates_removed"] = stats.get("n_retrieved", 0) - stats.get("n_unique", 0)
            row["decomposition_status"] = (record.get("decomposition") or {}).get("status")
        rows.append(row)
    return rows


NUMERIC_SKIP = {"question_id", "question_type", "num_hops", "status", "answer_label",
                "citation_label", "category", "decomposition_status"}


def summarise(rows):
    result = {"n_questions": len(rows)}
    for key in sorted({key for row in rows for key in row} - NUMERIC_SKIP):
        values = [row[key] for row in rows if row.get(key) is not None]
        result[key] = sum(values) / len(values) if values else None
    labels = Counter(row["answer_label"] for row in rows)
    for name in ("correct", "partial", "incorrect", "abstained", "error"):
        result[f"n_{name}"] = labels.get(name, 0)
    result["n_success"] = sum(row["category"] == "success" for row in rows)
    return result


def grouped(rows, key):
    groups = defaultdict(list)
    for row in rows:
        groups[row[key]].append(row)
    return {str(name): summarise(items) for name, items in sorted(groups.items())}


def load_error_labels(path):
    if not path or not resolve(path).is_file():
        return {}, {}
    data = load_json(str(resolve(path)))
    taxonomy = data.get("taxonomy", {})
    labels = {}
    for item in data.get("items", []):
        if item["root_cause"] not in taxonomy:
            raise ValueError(f"{item['question_id']}: root cause {item['root_cause']} not in taxonomy")
        labels[(item["run_id"], item["question_id"])] = item
    return taxonomy, labels


def fmt(value, digits=2):
    if value is None:
        return "—"
    return f"{value:.{digits}f}" if isinstance(value, float) else str(value)


def render_report(payload):
    runs = payload["runs"]
    lines = [f"# V2 evaluation ({payload['metric_version']})", "",
             f"Benchmark `{payload['config']['benchmark']}` ({payload['questions']} questions); "
             "shared settings: " + ", ".join(f"{k}={runs[0]['manifest'].get(k)}" for k in
                                            ("retriever", "model_name", "temperature", "prompt_version")) + ".",
             "Retrieval columns score the evidence passed to the generator; @k columns read the same ranking "
             "(V2: merged order). Answer labels come from the claim-level citation annotations.", ""]
    review = {run["label"]: run["citations"]["review_status"] for run in runs}
    if any(status != "reviewed" for status in review.values()):
        lines += [f"**Provisional:** citation/answer labels are not all reviewed: {review}.", ""]
    head = ["Run", "Pipeline", "k", "Evidence", "Gold passage cov.", "All gold passages",
            "All gold docs", "All gold passages@5", "Correct", "Partial", "Incorrect", "Abstained",
            "EM", "Token F1", "Cit-P", "Cit-R"]
    lines += ["## Overall", "", "| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for run in runs:
        o, c = run["overall"], run["citations"]
        n = o["n_questions"]
        lines.append("| " + " | ".join([
            run["label"], run["manifest"].get("pipeline", "v1"), str(run["manifest"]["top_k"]),
            fmt(o["n_evidence"], 1), fmt(o["gold_passage_coverage"]), fmt(o["all_gold_passages"]),
            fmt(o["all_gold_documents"]), fmt(o.get("all_gold_passages@5")),
            f"{o['n_correct']}/{n}", str(o["n_partial"]), str(o["n_incorrect"]), str(o["n_abstained"]),
            fmt(o["em"]), fmt(o["token_f1"]), fmt(c["precision_strict"]), fmt(c["recall_strict"]),
        ]) + " |")
    for title, key in (("By question type", "per_question_type"), ("By hop count", "per_num_hops")):
        names = list(runs[0][key])
        lines += ["", f"## {title}", "", "Correct answers / all-gold-passage evidence rate.", "",
                  "| Group | n | " + " | ".join(run["label"] for run in runs) + " |",
                  "|---|---:|" + "---|" * len(runs)]
        for name in names:
            cells = []
            for run in runs:
                group = run[key][name]
                cells.append(f"{group['n_correct']}/{group['n_questions']} · {fmt(group['all_gold_passages'])}")
            lines.append(f"| {name} | {runs[0][key][name]['n_questions']} | " + " | ".join(cells) + " |")
    lines += ["", "## Outcome categories", "",
              "| Category | " + " | ".join(run["label"] for run in runs) + " | Meaning |",
              "|---|" + "---:|" * len(runs) + "---|"]
    for name, meaning in CATEGORY_DESCRIPTIONS.items():
        counts = [run["categories"].get(name, 0) for run in runs]
        if any(counts):
            lines.append(f"| {name} | " + " | ".join(map(str, counts)) + f" | {meaning} |")
    if payload["error_analysis"]["n_labelled"]:
        ea = payload["error_analysis"]
        lines += ["", "## Root causes of non-success examples", "",
                  f"Labels: `{payload['config']['error_analysis']['error_labels']}` "
                  f"({ea['review_status']}); {ea['n_labelled']} labelled, {len(ea['unlabelled'])} unlabelled.", "",
                  "| Root cause | " + " | ".join(run["label"] for run in runs) + " | Total |",
                  "|---|" + "---:|" * (len(runs) + 1)]
        for cause, counts in ea["by_root_cause"].items():
            lines.append(f"| {cause} | " + " | ".join(str(counts.get(run["label"], 0)) for run in runs)
                         + f" | {sum(counts.values())} |")
    for run in runs:
        if run.get("decomposition"):
            d = run["decomposition"]
            lines += ["", f"## Decomposition ({run['label']})", "",
                      f"Status {d['status']}; sub-questions per question {d['n_sub_questions']}; "
                      f"duplicates removed per question {fmt(run['overall'].get('duplicates_removed'), 1)}; "
                      f"evidence size min {d['evidence_min']}, max {d['evidence_max']}."]
    return "\n".join(lines) + "\n"


def repeat_answer_labels(config):
    """Answer labels per (run_id, question_id): citation annotations first, then the repeat-label file."""
    labels, statuses = {}, []
    for spec in config["prediction_runs"]:
        if not spec.get("citations"):
            continue
        annotation = load_json(str(resolve(spec["citations"])))
        statuses.append(annotation.get("review_status", "unknown"))
        for item in annotation["items"]:
            labels[(annotation["run_id"], item["question_id"])] = (item["answer"], item["answer_label"])
    paths = (config.get("repeats") or {}).get("answer_labels") or []
    for path in [paths] if isinstance(paths, str) else paths:
        data = load_json(str(resolve(path)))
        statuses.append(data.get("review_status", "unknown"))
        for item in data["items"]:
            labels.setdefault((item["run_id"], item["question_id"]), (item["answer"], item["answer_label"]))
    review = "reviewed" if statuses and all(s == "reviewed" for s in statuses) else \
        ("missing" if not statuses else "not all reviewed: " + ", ".join(sorted(set(statuses))))
    return labels, review


def gold_questions(spec, questions):
    """Per-configuration gold: a resolved benchmark (scripts/resolve_gold.py --evidence) for the
    run's corpus, which must hold exactly the same questions as the benchmark the runs used."""
    if not spec.get("gold"):
        return questions
    resolved = {q["id"]: q for q in load_json(str(resolve(spec["gold"])))}
    if set(resolved) != set(questions) or any(resolved[i]["question"] != questions[i]["question"] for i in questions):
        raise ValueError(f"{spec['label']}: resolved gold {spec['gold']} has different questions")
    return {qid: resolved[qid] for qid in questions}


def spread(values):
    return {"mean": sum(values) / len(values), "min": min(values), "max": max(values), "values": values}


def summarise_repeats(config, questions):
    """Run-to-run variation: each configuration repeated with identical settings."""
    cutoffs = config["retrieval_cutoffs"]
    labels, review = repeat_answer_labels(config)
    configs = {}
    benchmark_hash = config.get("benchmark_file_sha256")
    for spec in config["prediction_runs"]:
        run_dirs = [spec["predictions"], *((config.get("repeats") or {}).get("runs", {}).get(spec["label"], []))]
        runs, manifests = [], []
        spec_questions = gold_questions(spec, questions)
        for run_dir in run_dirs:
            directory = resolve(run_dir)
            manifest = load_json(str(directory / "run_manifest.json"))
            predictions = load_jsonl(str(directory / "predictions.jsonl"))
            if benchmark_hash and manifest.get("benchmark_file_sha256") != benchmark_hash:
                raise ValueError(f"{manifest['run_id']}: run used a different benchmark file")
            if spec.get("corpus") and manifest.get("corpus_version") != spec["corpus"]:
                raise ValueError(f"{manifest['run_id']}: corpus {manifest.get('corpus_version')} ≠ {spec['corpus']}")
            if spec.get("pipeline") and manifest.get("pipeline", "v1") != spec["pipeline"]:
                raise ValueError(f"{manifest['run_id']}: pipeline differs from the configuration")
            manifests.append(manifest)
            depth = manifest["top_k"] if manifest.get("pipeline", "v1") == "v1" else max(cutoffs)
            per_question = {}
            for record in predictions:
                qid = record["question_id"]
                if record["status"] != "success":
                    label = "error"
                else:
                    known = labels.get((manifest["run_id"], qid))
                    if known is None:
                        raise ValueError(f"{manifest['run_id']}:{qid}: no answer label")
                    if known[0] != record["answer"]:
                        raise ValueError(f"{manifest['run_id']}:{qid}: answer text differs from its label")
                    label = known[1]
                row = evidence_scores(spec_questions[qid], record.get("retrieved_passages") or [], cutoffs, depth)
                row["answer_label"] = label
                if record.get("decomposition"):
                    row["n_sub_questions"] = len(record["decomposition"]["sub_questions"])
                per_question[qid] = row
            if set(per_question) != set(questions):
                raise ValueError(f"{manifest['run_id']}: run does not cover the benchmark")
            runs.append({"run_id": manifest["run_id"], "per_question": per_question})
        check_runs(manifests)
        if len({(m.get("pipeline", "v1"), m["top_k"]) for m in manifests}) > 1:
            raise ValueError(f"{spec['label']}: repeats must share pipeline and top_k")
        count = lambda run, name: sum(row["answer_label"] == name for row in run["per_question"].values())
        mean = lambda run, key: sum(row[key] for row in run["per_question"].values()) / len(questions)
        stability = {}
        for qid in questions:
            outcomes = [run["per_question"][qid]["answer_label"] for run in runs]
            stability[qid] = {"answer_labels": outcomes,
                              "n_correct": outcomes.count("correct"),
                              "sub_questions": [run["per_question"][qid].get("n_sub_questions") for run in runs]}
        configs[spec["label"]] = {
            "runs": [run["run_id"] for run in runs],
            "correct": spread([count(run, "correct") for run in runs]),
            "abstained": spread([count(run, "abstained") for run in runs]),
            "incorrect": spread([count(run, "incorrect") + count(run, "partial") for run in runs]),
            "gold_passage_coverage": spread([mean(run, "gold_passage_coverage") for run in runs]),
            "all_gold_passages": spread([mean(run, "all_gold_passages") for run in runs]),
            "gold_document_coverage": spread([mean(run, "gold_document_coverage") for run in runs]),
            "n_evidence": spread([mean(run, "n_evidence") for run in runs]),
            "unstable_questions": [qid for qid, item in stability.items()
                                   if 0 < item["n_correct"] < len(runs)],
            "per_type_correct": {
                kind: sum(item["n_correct"] for qid, item in stability.items()
                          if questions[qid]["question_type"] == kind) / len(runs)
                for kind in dict.fromkeys(q["question_type"] for q in questions.values())},
            "per_question": stability,
        }
    return {"answer_label_review_status": review, "configs": configs}


def render_repeats(summary, questions, title="V2 evaluation: run-to-run variation"):
    configs = summary["configs"]
    labels = list(configs)
    n = len(next(iter(configs.values()))["runs"])
    show = lambda s, d=2: (f"{s['mean']:.{d}f} ({s['min']:.{d}f}–{s['max']:.{d}f})" if d
                           else f"{s['mean']:.1f} ({s['min']}–{s['max']})")
    lines = [f"Answer labels: {summary['answer_label_review_status']}. Values are mean (min–max) over runs.", "",
             f"# {title} ({n} runs per configuration)", "",
             "| Metric | " + " | ".join(labels) + " |", "|---|" + "---|" * len(labels)]
    for key, name, digits in (("correct", f"Correct (of {len(questions)})", 0), ("abstained", "Abstained", 0),
                               ("incorrect", "Incorrect or partial", 0),
                               ("gold_passage_coverage", "Gold passage coverage", 2),
                               ("all_gold_passages", "All gold passages", 2),
                               ("gold_document_coverage", "Gold document coverage", 2),
                               ("n_evidence", "Evidence passages", 1)):
        lines.append(f"| {name} | " + " | ".join(show(configs[label][key], digits) for label in labels) + " |")
    kinds = list(next(iter(configs.values()))["per_type_correct"])
    counts = {kind: sum(q["question_type"] == kind for q in questions.values()) for kind in kinds}
    lines += ["", "## Correct answers by question type (mean over runs)", "",
              "| Type | n | " + " | ".join(labels) + " |", "|---|---:|" + "---:|" * len(labels)]
    lines += [f"| {kind} | {counts[kind]} | " + " | ".join(f"{configs[label]['per_type_correct'][kind]:.1f}"
                                                         for label in labels) + " |" for kind in kinds]
    lines += ["", "## Per question (correct runs out of " + str(n) + ")", "",
              "| Question | Type | " + " | ".join(labels) + " | V2 sub-questions |",
              "|---|---|" + "---:|" * len(labels) + "---|"]
    for qid, question in questions.items():
        cells = [str(configs[label]["per_question"][qid]["n_correct"]) for label in labels]
        subs = next((configs[label]["per_question"][qid]["sub_questions"] for label in labels
                     if any(configs[label]["per_question"][qid]["sub_questions"])), [])
        lines.append(f"| {qid} | {question['question_type']} | " + " | ".join(cells)
                     + f" | {', '.join(map(str, subs)) if subs else '—'} |")
    lines += ["", "Unstable questions (correct in some runs only): "
              + "; ".join(f"{label}: {', '.join(configs[label]['unstable_questions']) or 'none'}" for label in labels)]
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/eval_v2.yaml")
    parser.add_argument("--check-inputs", action="store_true")
    parser.add_argument("--repeats", action="store_true",
                        help="Summarise run-to-run variation over repeats.runs (answer labels only).")
    args = parser.parse_args(argv)
    config = yaml.safe_load(resolve(args.config).read_text(encoding="utf-8"))
    benchmark = resolve(config["benchmark"])
    benchmark_hash = sha256_file(benchmark)
    if benchmark_hash != config["benchmark_file_sha256"]:
        raise ValueError("Benchmark SHA-256 differs from the config")
    questions = {question["id"]: question for question in load_json(str(benchmark))}
    if args.repeats:
        summary = summarise_repeats(config, questions)
        output = resolve((config.get("repeats") or {}).get("output_dir") or Path(config["output_dir"]) / "repeats")
        output.mkdir(parents=True, exist_ok=True)
        (output / "repeats.json").write_text(json.dumps(
            {"metric_version": METRIC_VERSION, "benchmark_sha256": benchmark_hash, **summary},
            ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (output / "repeats.md").write_text(
            render_repeats(summary, questions, config.get("title", "V2 evaluation: run-to-run variation")), encoding="utf-8")
        for label, item in summary["configs"].items():
            print(f"{label}: correct {item['correct']['values']}, abstained {item['abstained']['values']}")
        print("Results:", output)
        return 0
    cutoffs = config["retrieval_cutoffs"]
    taxonomy, error_labels = load_error_labels(config.get("error_analysis", {}).get("error_labels"))

    manifests, runs = [], []
    for spec in config["prediction_runs"]:
        directory = resolve(spec["predictions"])
        source = directory / "predictions.jsonl"
        manifest = load_json(str(directory / "run_manifest.json"))
        predictions = load_jsonl(str(source))
        annotation = load_json(str(resolve(spec["citations"])))
        if manifest.get("pipeline", "v1") != spec["pipeline"]:
            raise ValueError(f"{spec['label']}: configured pipeline differs from the run manifest")
        if manifest.get("benchmark_file_sha256") != benchmark_hash:
            raise ValueError(f"{spec['label']}: run benchmark hash differs from the frozen benchmark")
        if manifest.get("corpus_version") != config["corpus_version"]:
            raise ValueError(f"{spec['label']}: corpus version mismatch")
        if annotation.get("run_id") != manifest["run_id"]:
            raise ValueError(f"{spec['label']}: citation annotation is for {annotation.get('run_id')}")
        if annotation.get("predictions_sha256") != sha256_file(source):
            raise ValueError(f"{spec['label']}: predictions changed since annotation")
        problems = validate_annotations(annotation, predictions)
        if problems:
            raise ValueError(f"{spec['label']}: citation annotation mismatch: " + "; ".join(problems[:5]))
        manifests.append(manifest)
        runs.append((spec, manifest, predictions, annotation, source))
    varied = check_runs(manifests)
    if args.check_inputs:
        print(f"Frozen inputs validated for {len(runs)} runs; varied settings: {varied}")
        return 0

    reports = []
    all_examples = []
    for spec, manifest, predictions, annotation, source in runs:
        rows = score_run(questions, predictions, annotation, manifest, cutoffs)
        eligible = {record["question_id"] for record in predictions
                    if record["status"] == "success" and record["answer"].strip() != ABSTENTION}
        report = {
            "label": spec["label"], "manifest": manifest,
            "overall": summarise(rows),
            "per_question_type": grouped(rows, "question_type"),
            "per_num_hops": grouped(rows, "num_hops"),
            "categories": dict(Counter(row["category"] for row in rows)),
            "citations": {
                "review_status": annotation.get("review_status", "unknown"),
                "annotator": annotation.get("annotator"),
                **citation_report(predictions, [item for item in annotation["items"]
                                                if item["question_id"] in eligible]),
            },
            "inputs": {"predictions_sha256": sha256_file(source),
                       "annotations_sha256": sha256_file(resolve(spec["citations"]))},
            "per_question": rows,
        }
        decomposed = [record["decomposition"] for record in predictions if record.get("decomposition")]
        if decomposed:
            sizes = [row["n_evidence"] for row in rows]
            report["decomposition"] = {
                "status": dict(Counter(item.get("status") for item in decomposed)),
                "n_sub_questions": dict(sorted(Counter(len(item["sub_questions"]) for item in decomposed).items())),
                "evidence_min": min(sizes), "evidence_max": max(sizes),
            }
        reports.append(report)
        for row in rows:
            if row["category"] != "success":
                label = error_labels.get((manifest["run_id"], row["question_id"]))
                all_examples.append((spec["label"], manifest["run_id"], row, label))

    by_cause = defaultdict(Counter)
    for run_label, _, row, label in all_examples:
        if label:
            by_cause[label["root_cause"]][run_label] += 1
    labels_meta = {}
    path = config.get("error_analysis", {}).get("error_labels")
    if path and resolve(path).is_file():
        labels_meta = load_json(str(resolve(path)))
    payload = {
        "metric_version": METRIC_VERSION, "config": config, "questions": len(questions),
        "benchmark_sha256": benchmark_hash, "varied_settings": varied,
        "evaluator_sha256": sha256_file(Path(__file__)),
        "error_analysis": {
            "review_status": labels_meta.get("review_status", "missing"),
            "taxonomy": taxonomy,
            "n_labelled": sum(label is not None for *_, label in all_examples),
            "unlabelled": [f"{run_id}:{row['question_id']}" for _, run_id, row, label in all_examples if not label],
            "by_root_cause": {cause: dict(counts) for cause, counts in
                              sorted(by_cause.items(), key=lambda kv: -sum(kv[1].values()))},
        },
        "runs": reports,
    }
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    output = resolve(config["output_dir"]) / f"{stamp}_{uuid4().hex[:8]}"
    output.mkdir(parents=True, exist_ok=False)
    (output / "metrics.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output / "report.md").write_text(render_report(payload), encoding="utf-8")
    for report in reports:
        o = report["overall"]
        print(f"{report['label']}: correct {o['n_correct']}/{o['n_questions']}, "
              f"all-gold-passages {o['all_gold_passages']:.2f}, categories {report['categories']}")
    print("Results:", output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
