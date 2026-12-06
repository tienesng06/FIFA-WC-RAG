"""Sample graded answers of the synthetic benchmark for a manual audit of the automatic grader.

Pre-registered sample (PREREGISTRATION.md §4): 60 answers drawn uniformly at random
(``random.Random(2026)``) from all step 3 runs. A supplementary sample (exploratory, not
pre-registered) adds 20 answers the grader did *not* mark correct and that are not abstentions,
to look for false negatives.

``--set synthetic_v2`` (synthetic_v2/PREREGISTRATION.md §4): 60 multi_hop answers drawn the same way
from every run of every configuration, no supplementary sample.

``sample`` writes ``benchmark/annotations/synthetic_grader_audit.json`` with the grader label
and an empty ``manual_label`` per item (to be filled, then reviewed). ``agreement`` compares the
two once every item has a manual label.

Example:
    python -m scripts.audit_synthetic_grader sample
    python -m scripts.audit_synthetic_grader agreement
    python -m scripts.audit_synthetic_grader sample --set synthetic_v2
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import random
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.evaluation.auto_grader import VERSION, grade

STEP3 = ("V1 k5 @v1", "V1 k5 @v1.1", "V1 k10 @v1", "V1 k10 @v1.1", "V2 @v1", "V2 @v1.1")
SETS = {"synthetic": {"metrics": "outputs/results/synthetic/metrics.json", "out": "benchmark/annotations/synthetic_grader_audit.json",
                       "configs": STEP3, "composition": None, "n_extra": 20},
        "synthetic_v2": {"metrics": "outputs/results/synthetic_v2/metrics.json", "out": "benchmark/annotations/synthetic_v2_grader_audit.json",
                          "configs": None, "composition": "multi_hop", "n_extra": 0}}  # configs None = every configuration


def sample(metrics_path: str, seed: int = 2026, n_main: int = 60, n_extra: int = 20,
           configs=STEP3, composition: str | None = None) -> dict:
    metrics = json.loads((PROJECT_ROOT / metrics_path).read_text(encoding="utf-8"))
    questions = {q["id"]: q for q in json.loads((PROJECT_ROOT / metrics["benchmark"]).read_text(encoding="utf-8"))}
    pool = []
    for name in configs or metrics["configurations"]:
        for run_id in metrics["configurations"][name]["run_ids"]:
            path = PROJECT_ROOT / "outputs/predictions" / run_id / "predictions.jsonl"
            for line in path.read_text(encoding="utf-8").splitlines():
                r = json.loads(line)
                q = questions[r["question_id"]]
                if composition and q["composition"] != composition:
                    continue
                g = grade(r.get("answer") or "", q["answer_parts"], q.get("exclude"), r.get("status", "success"))
                pool.append({"configuration": name, "run_id": run_id, "question_id": q["id"], "question": q["question"],
                             "gold_answer": q["gold_answer"], "answer": r.get("answer") or "", "grader_label": g["label"]})
    rng = random.Random(seed)
    main = rng.sample(pool, n_main)
    chosen = {(x["run_id"], x["question_id"]) for x in main}
    rest = [x for x in pool if x["grader_label"] in ("incorrect", "partial") and (x["run_id"], x["question_id"]) not in chosen]
    extra = rng.sample(rest, min(n_extra, len(rest)))
    items = ([{**x, "sample": "preregistered", "manual_label": None, "notes": ""} for x in main]
             + [{**x, "sample": "supplementary", "manual_label": None, "notes": ""} for x in extra])
    return {"schema_version": "grader-audit-1", "grader_version": VERSION, "seed": seed,
            "label_rule": "correct = every required part stated and nothing contradicting it; partial = some parts; "
                          "incorrect = commits to a wrong answer or none of the parts; abstained = abstention string.",
            "annotator": "claude-draft", "review_status": "draft: pending human review by Member B",
            "pool_size": len(pool), "items": items}


def agreement(audit: dict) -> dict:
    out = {}
    for which in ("preregistered", "supplementary"):
        items = [x for x in audit["items"] if x["sample"] == which]
        if not items:
            continue
        if any(x["manual_label"] is None for x in items):
            raise SystemExit(f"{which}: some items have no manual label")
        binary = Counter((x["grader_label"] == "correct", x["manual_label"] == "correct") for x in items)
        out[which] = {"n": len(items), "exact_label_agreement": sum(x["grader_label"] == x["manual_label"] for x in items) / len(items),
                      "correct_vs_not_agreement": (binary[(True, True)] + binary[(False, False)]) / len(items),
                      "grader_correct_manual_not": binary[(True, False)], "grader_not_manual_correct": binary[(False, True)]}
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["sample", "agreement"])
    parser.add_argument("--set", choices=sorted(SETS), default="synthetic")
    args = parser.parse_args(argv)
    spec = SETS[args.set]
    path = PROJECT_ROOT / spec["out"]
    if args.command == "sample":
        if path.exists():
            raise SystemExit(f"{spec['out']} exists; delete it to resample")
        audit = sample(spec["metrics"], n_extra=spec["n_extra"], configs=spec["configs"], composition=spec["composition"])
        path.write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(path)
        return 0
    print(json.dumps(agreement(json.loads(path.read_text(encoding="utf-8"))), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
