import json
from collections import Counter
from pathlib import Path
from statistics import mean


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "outputs/results/week7_v2/repeats/repeats.json"
OUTPUT = ROOT / "outputs/results/week8_k_ablation"


def summarize(config):
    runs = config["runs"]
    coverage = config["all_gold_passages"]["values"]
    answers = {
        question_id: row["answer_labels"]
        for question_id, row in config["per_question"].items()
    }

    if not runs or not answers or len(coverage) != len(runs):
        raise ValueError("Missing runs, question labels, or evidence coverage values.")
    if any(len(labels) != len(runs) for labels in answers.values()):
        raise ValueError("Each question must have one answer label per run.")

    counts = Counter(label for labels in answers.values() for label in labels)
    for label in ("correct", "abstained"):
        if counts[label] != sum(config[label]["values"]):
            raise ValueError(f"The {label} count differs from the Week 7 summary.")

    total = len(answers) * len(runs)
    summary = {
        "run_ids": runs,
        "questions": len(answers),
        "predictions": total,
        "correct": counts["correct"],
        "mean_correct_per_run": counts["correct"] / len(runs),
        "correct_rate": counts["correct"] / total,
        "abstained": counts["abstained"],
        "other": total - counts["correct"] - counts["abstained"],
        "all_support_rate": mean(coverage),
    }
    per_question = {qid: labels.count("correct") for qid, labels in answers.items()}
    return summary, per_question


def make_report(k5, k10, changes, answer_delta, support_delta):
    lines = [
        "# Week 8 — Top-k Ablation",
        "",
        "The script recomputes metrics from six saved Week 7 runs with "
        "reviewed answer labels. Each setting ran three times on the same "
        "20 Benchmark V2 questions.",
        "",
        "Both settings used RAG V1, corpus v1, Hybrid RRF (rrf_k=60, "
        "candidate_k=50), DeepSeek V4 Flash at temperature 0.0, and the "
        "rag-v1-001 prompt. The experiment varied top_k, the number of "
        "passages supplied to the model.",
        "",
        "## Results",
        "",
        "| Metric | k=5 | k=10 |",
        "|---|---:|---:|",
        f"| Correct answers | {k5['correct']}/{k5['predictions']} "
        f"| {k10['correct']}/{k10['predictions']} |",
        f"| Answer accuracy | {k5['correct_rate']:.1%} "
        f"| {k10['correct_rate']:.1%} |",
        f"| Mean correct answers per run | {k5['mean_correct_per_run']:.2f} "
        f"| {k10['mean_correct_per_run']:.2f} |",
        f"| Abstentions | {k5['abstained']} | {k10['abstained']} |",
        f"| Other answer labels | {k5['other']} | {k10['other']} |",
        f"| Questions with all required evidence | {k5['all_support_rate']:.0%} "
        f"| {k10['all_support_rate']:.0%} |",
        "",
        f"From k=5 to k=10, answer accuracy changed by {answer_delta:+.2f} "
        f"percentage points and full evidence coverage by {support_delta:+.2f} "
        "percentage points.",
        "",
        "## Questions with a different number of correct runs",
        "",
        "| Question | Correct runs at k=5 | Correct runs at k=10 |",
        "|---|---:|---:|",
    ]
    lines.extend(f"| {qid} | {before} | {after} |" for qid, before, after in changes)
    lines.extend([
        "",
        "For v2_005, the required 2022 World Cup passage ranked sixth or "
        "seventh, so it was included at k=10. The cause of the decline "
        "on v2_002 remains unverified. [Week 7 analysis](../week7_v2/README.md)",
        "",
        "The findings apply to these 20 questions and the two settings tested. "
        "The run IDs and benchmark hash are recorded in metrics.json.",
        "",
        "[Week 7 run data](../week7_v2/repeats/repeats.json) · "
        "[Evaluation configuration](../../../configs/eval_v2.yaml)",
        "",
    ])
    return "\n".join(lines)


def main():
    if not SOURCE.is_file():
        raise SystemExit(f"Missing Week 7 results at {SOURCE}")

    archive = json.loads(SOURCE.read_text(encoding="utf-8"))
    k5, questions5 = summarize(archive["configs"]["v1_k5"])
    k10, questions10 = summarize(archive["configs"]["v1_k10"])
    if questions5.keys() != questions10.keys():
        raise ValueError("Both top_k settings must use the same questions.")
    if len(k5["run_ids"]) != len(k10["run_ids"]):
        raise ValueError("Both top_k settings must have the same number of runs.")

    changes = [
        (qid, questions5[qid], questions10[qid])
        for qid in sorted(questions5)
        if questions5[qid] != questions10[qid]
    ]
    answer_delta = (k10["correct_rate"] - k5["correct_rate"]) * 100
    support_delta = (k10["all_support_rate"] - k5["all_support_rate"]) * 100

    metrics = {
        "source": SOURCE.relative_to(ROOT).as_posix(),
        "metric_version": archive["metric_version"],
        "benchmark_sha256": archive["benchmark_sha256"],
        "answer_label_review_status": archive["answer_label_review_status"],
        "k5": k5,
        "k10": k10,
        "delta_correct_pp": round(answer_delta, 2),
        "delta_all_support_pp": round(support_delta, 2),
        "changed_questions": [
            {"id": qid, "correct_k5": before, "correct_k10": after}
            for qid, before, after in changes
        ],
    }

    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / "metrics.json").write_text(
        json.dumps(metrics, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (OUTPUT / "report.md").write_text(
        make_report(k5, k10, changes, answer_delta, support_delta), encoding="utf-8"
    )
    print(f"k=5: {k5['correct']}/{k5['predictions']} correct")
    print(f"k=10: {k10['correct']}/{k10['predictions']} correct")
    print(f"Results written to {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()