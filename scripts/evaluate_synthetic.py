"""Score RAG runs on the synthetic benchmark (no LLM calls, no manual labels).

Runs are discovered under ``outputs/predictions``: every run whose ``run_metadata``
names ``benchmark/synthetic/questions.json`` with the current file hash. Runs are grouped
into configurations by (pipeline, retriever, top_k, corpus_version); the model,
temperature and prompt version must be identical in every run, or scoring stops.

Per run: answers are graded by ``src.evaluation.auto_grader`` against ``answer_parts``;
evidence coverage uses the fact groups resolved for the run's corpus
(``benchmark/resolved/<corpus>/synthetic/questions.json``).

Per configuration (mean over repeats, and per-question majority = correct in more than
half of the runs): accuracy by composition (single / composite) and stratum, with a Wilson
95% interval on the majority labels. Pre-registered comparisons (``configs/eval_synthetic.yaml``)
use an exact two-sided McNemar test on the per-question majority labels.

Example:
    python -m scripts.evaluate_synthetic --config configs/eval_synthetic.yaml
"""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import sys

import yaml
from scipy.stats import fisher_exact

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.evaluation.auto_grader import VERSION as GRADER_VERSION, grade

FIXED_KEYS = ("model_name", "temperature", "prompt_version")


def wilson(successes: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if n == 0:
        return (math.nan, math.nan)
    p = successes / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (max(0.0, centre - half), min(1.0, centre + half))


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact McNemar p-value (binomial test on the discordant pairs)."""
    n = b + c
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, i) for i in range(0, min(b, c) + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def config_key(meta: dict) -> str:
    return f"{meta['pipeline']}|{meta['retriever']}|k{meta['top_k']}|{meta['corpus_version']}"


def discover_runs(root: Path, benchmark: str, benchmark_sha: str) -> dict[str, list[Path]]:
    groups: dict[str, list[Path]] = defaultdict(list)
    for run_dir in sorted(root.iterdir()):
        path = run_dir / "predictions.jsonl"
        if not path.is_file():
            continue
        with path.open(encoding="utf-8") as file:
            first = file.readline()
        if not first.strip():
            continue
        meta = json.loads(first).get("run_metadata") or {}
        if meta.get("benchmark_path") != benchmark:
            continue
        if meta.get("benchmark_sha256") != benchmark_sha:
            raise SystemExit(f"{run_dir.name}: benchmark file changed since the run")
        groups[config_key(meta)].append(run_dir)
    return dict(groups)


def load_run(run_dir: Path, questions: list[dict]) -> tuple[dict, dict]:
    records = [json.loads(line) for line in (run_dir / "predictions.jsonl").read_text(encoding="utf-8").splitlines()
               if line.strip()]
    by_id = {r["question_id"]: r for r in records}
    missing = [q["id"] for q in questions if q["id"] not in by_id]
    if missing:
        raise SystemExit(f"{run_dir.name}: incomplete run, {len(missing)} questions missing (e.g. {missing[:3]})")
    return by_id, records[0]["run_metadata"]


def in_cell(question: dict, composition: str) -> bool:
    """A cell is a composition (single, multi_document, ...) or "composite" = every non-single question."""
    return question["composition"] == composition or (composition == "composite" and question["composition"] != "single")


def evidence(record: dict, groups: list[list[str]]) -> dict:
    ids = {p["chunk_id"] for p in record.get("retrieved_passages") or []}
    hits = [bool(ids & set(group)) for group in groups]
    return {"n_evidence": len(record.get("retrieved_passages") or []),
            "fact_coverage": sum(hits) / len(hits) if hits else math.nan,
            "all_facts": float(all(hits)) if hits else math.nan}


def score(config: dict) -> dict:
    benchmark = config["benchmark"]
    bench_path = PROJECT_ROOT / benchmark
    bench_sha = hashlib.sha256(bench_path.read_bytes()).hexdigest()
    if config.get("benchmark_file_sha256") and config["benchmark_file_sha256"] != bench_sha:
        raise SystemExit("benchmark file differs from the pre-registered hash")
    questions = json.loads(bench_path.read_text(encoding="utf-8"))
    qmap = {q["id"]: q for q in questions}
    gold = {}
    for corpus in ("v1", "v1.1"):
        path = PROJECT_ROOT / config["resolved_gold"].format(corpus=corpus)
        if path.is_file():
            gold[corpus] = {q["id"]: q["gold_passage_groups"] for q in json.loads(path.read_text(encoding="utf-8"))}
    runs = discover_runs(PROJECT_ROOT / config.get("predictions_root", "outputs/predictions"), benchmark, bench_sha)
    labels = {key: cfg["key"] for key, cfg in config["configurations"].items()}
    unknown = sorted(set(runs) - set(labels.values()))
    fixed_seen: dict[str, set] = defaultdict(set)
    results, per_question = {}, []
    for name, key in labels.items():
        run_dirs = runs.get(key, [])
        if not run_dirs:
            continue
        run_labels, run_rows = [], []
        for run_dir in run_dirs:
            by_id, meta = load_run(run_dir, questions)
            for k in FIXED_KEYS:
                fixed_seen[k].add(json.dumps(meta.get(k)))
            corpus = meta["corpus_version"]
            graded = {}
            for q in questions:
                record = by_id[q["id"]]
                g = grade(record.get("answer") or "", q["answer_parts"], q.get("exclude"), record.get("status", "success"))
                ev = evidence(record, gold[corpus][q["id"]]) if corpus in gold else {}
                graded[q["id"]] = g["label"]
                per_question.append({"configuration": name, "run_id": run_dir.name, "question_id": q["id"],
                                     "label": g["label"], "parts": g["parts"], **ev})
                run_rows.append({"qid": q["id"], "label": g["label"], **ev})
            run_labels.append(graded)
        n_runs = len(run_labels)
        majority = {qid: sum(r[qid] == "correct" for r in run_labels) * 2 > n_runs for qid in qmap}
        cells = {}
        compositions = ["single", "composite"] + sorted({q["composition"] for q in questions} - {"single"})
        for composition in compositions:
            for stratum in ("both", "v1.1-only"):
                ids = [qid for qid, q in qmap.items() if in_cell(q, composition) and q["stratum"] == stratum]
                if not ids:
                    continue
                per_run = [sum(r[qid] == "correct" for qid in ids) / len(ids) for r in run_labels]
                maj = sum(majority[qid] for qid in ids)
                rows = [row for row in run_rows if row["qid"] in ids]
                cell = {"n": len(ids), "runs": n_runs,
                        "accuracy_mean": sum(per_run) / n_runs, "accuracy_min": min(per_run),
                        "accuracy_max": max(per_run),
                        "abstained_mean": sum(r[qid] == "abstained" for r in run_labels for qid in ids) / (n_runs * len(ids)),
                        "partial_mean": sum(r[qid] == "partial" for r in run_labels for qid in ids) / (n_runs * len(ids)),
                        "majority_correct": maj, "majority_accuracy": maj / len(ids),
                        "wilson95": wilson(maj, len(ids))}
                if rows and "fact_coverage" in rows[0]:
                    cell["fact_coverage"] = sum(r["fact_coverage"] for r in rows) / len(rows)
                    cell["all_facts"] = sum(r["all_facts"] for r in rows) / len(rows)
                    cell["n_evidence"] = sum(r["n_evidence"] for r in rows) / len(rows)
                cells[f"{composition}/{stratum}"] = cell
        by_type = {}
        for qtype in sorted({q["question_type"] for q in questions}):
            ids = [qid for qid, q in qmap.items() if q["question_type"] == qtype and q["stratum"] == "both"]
            by_type[qtype] = {"n": len(ids), "accuracy_mean": sum(r[qid] == "correct" for r in run_labels for qid in ids)
                              / (n_runs * len(ids)) if ids else math.nan}
        results[name] = {"key": key, "run_ids": [d.name for d in run_dirs], "cells": cells, "by_type_both": by_type,
                         "majority": majority}
    for k, values in fixed_seen.items():
        if len(values) > 1:
            raise SystemExit(f"runs differ in {k}: {sorted(values)}")
    comparisons = []
    for comp in config.get("comparisons", []):
        if comp.get("test") == "fisher":  # unpaired: two cells (different questions) of one configuration
            res = results.get(comp["config"])
            if not res:
                comparisons.append({**comp, "status": "missing runs"})
                continue
            counts = []
            for cell in comp["cells"]:
                composition, stratum = cell.split("/")
                ids = [qid for qid, q in qmap.items() if in_cell(q, composition) and q["stratum"] == stratum]
                hits = sum(res["majority"][q] for q in ids)
                counts.append((hits, len(ids) - hits))
            (ha, ma_), (hb, mb_) = counts
            comparisons.append({"name": comp["name"], "role": comp.get("role", "secondary"),
                                "family": comp.get("family", "secondary"), "a": comp["cells"][0], "b": comp["cells"][1],
                                "cell": comp["config"], "n": ha + ma_ + hb + mb_, "test": "fisher",
                                "b_correct_a_not": None, "a_correct_b_not": None,
                                "accuracy_a": ha / (ha + ma_), "accuracy_b": hb / (hb + mb_),
                                "p_exact_mcnemar": float(fisher_exact([[ha, ma_], [hb, mb_]])[1])})
            continue
        a, b = comp["a"], comp["b"]
        if a not in results or b not in results:
            comparisons.append({**comp, "status": "missing runs"})
            continue
        for cell in comp.get("cells", ["single/both"]):
            composition, stratum = cell.split("/")
            ids = [qid for qid, q in qmap.items() if in_cell(q, composition) and q["stratum"] == stratum]
            ma, mb = results[a]["majority"], results[b]["majority"]
            only_b = sum(mb[q] and not ma[q] for q in ids)
            only_a = sum(ma[q] and not mb[q] for q in ids)
            comparisons.append({"name": comp["name"], "role": comp.get("role", "secondary"),
                                "family": comp.get("family", "secondary"), "a": a, "b": b,
                                "cell": cell, "n": len(ids), "b_correct_a_not": only_b, "a_correct_b_not": only_a,
                                "accuracy_a": sum(ma[q] for q in ids) / len(ids),
                                "accuracy_b": sum(mb[q] for q in ids) / len(ids),
                                "p_exact_mcnemar": mcnemar_exact(only_b, only_a)})
    families: dict[str, list[dict]] = defaultdict(list)
    for c in comparisons:
        if "p_exact_mcnemar" in c and c["role"] != "primary":
            families[c.get("family", "secondary")].append(c)
    for members in families.values():  # Holm step-down adjustment within each family
        ordered = sorted(members, key=lambda c: c["p_exact_mcnemar"])
        running = 0.0
        for rank, c in enumerate(ordered):
            running = max(running, min(1.0, (len(ordered) - rank) * c["p_exact_mcnemar"]))
            c["p_holm"] = running
    for result in results.values():
        result["majority"] = {q: bool(v) for q, v in result["majority"].items()}
    return {"grader_version": GRADER_VERSION, "benchmark": benchmark, "benchmark_sha256": bench_sha,
            "scored_at": datetime.now(timezone.utc).isoformat(), "unregistered_run_groups": unknown,
            "failed_runs": config.get("failed_runs", []),
            "fixed_settings": {k: sorted(v) for k, v in fixed_seen.items()},
            "configurations": results, "comparisons": comparisons}, per_question


def fmt(x: float) -> str:
    return "—" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.2f}"


def report(metrics: dict) -> str:
    lines = [f"# Synthetic benchmark results", "",
             f"Grader `{metrics['grader_version']}`; benchmark sha256 `{metrics['benchmark_sha256'][:12]}…`; "
             f"scored {metrics['scored_at'][:19]}Z. Accuracy = mean over runs (min–max); majority = correct in more "
             f"than half of the runs, with a Wilson 95% interval.", ""]
    cells = list(dict.fromkeys(c for r in metrics["configurations"].values() for c in r["cells"]))
    for cell in cells:
        lines += [f"## {cell}", "", "| Configuration | runs | n | accuracy | majority (95% CI) | abstained | partial | facts in evidence | all facts | passages |",
                  "|---|---:|---:|---|---|---:|---:|---:|---:|---:|"]
        for name, res in metrics["configurations"].items():
            c = res["cells"].get(cell)
            if not c:
                continue
            lo, hi = c["wilson95"]
            lines.append(f"| {name} | {c['runs']} | {c['n']} | {fmt(c['accuracy_mean'])} ({fmt(c['accuracy_min'])}–{fmt(c['accuracy_max'])}) | "
                         f"{fmt(c['majority_accuracy'])} ({fmt(lo)}–{fmt(hi)}) | {fmt(c['abstained_mean'])} | {fmt(c['partial_mean'])} | "
                         f"{fmt(c.get('fact_coverage'))} | {fmt(c.get('all_facts'))} | {fmt(c.get('n_evidence'))} |")
        lines.append("")
    lines += ["## Comparisons (exact McNemar on per-question majority labels; Fisher exact for unpaired cell contrasts)", "",
              "| Role | Family | Comparison | cell | n | acc A | acc B | B only | A only | p | p (Holm) |", "|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for c in metrics["comparisons"]:
        if c.get("status"):
            lines.append(f"| {c.get('role', '')} | {c.get('family', '')} | {c['name']} | — | — | — | — | — | — | {c['status']} | — |")
            continue
        holm = f"{c['p_holm']:.3g}" if "p_holm" in c else "—"
        lines.append(f"| {c['role']} | {c['family']} | {c['name']} | {c['cell']} | {c['n']} | {fmt(c['accuracy_a'])} | "
                     f"{fmt(c['accuracy_b'])} | {c['b_correct_a_not'] if c['b_correct_a_not'] is not None else 'Fisher'} | "
                     f"{c['a_correct_b_not'] if c['a_correct_b_not'] is not None else '—'} | {c['p_exact_mcnemar']:.3g} | {holm} |")
    lines += ["", "## Accuracy by question type (stratum both, mean over runs)", ""]
    names = list(metrics["configurations"])
    lines += ["| Type | " + " | ".join(names) + " |", "|---|" + "---:|" * len(names)]
    types = sorted({t for r in metrics["configurations"].values() for t in r["by_type_both"]})
    for t in types:
        row = [metrics["configurations"][n]["by_type_both"].get(t, {}) for n in names]
        lines.append(f"| {t} (n={row[0].get('n', '')}) | " + " | ".join(fmt(r.get("accuracy_mean")) for r in row) + " |")
    if metrics.get("failed_runs"):
        lines += ["", "## Failed runs (excluded, kept under outputs/predictions/_failed_synthetic/)", "",
                  "| Run | Configuration | Errors | Reason |", "|---|---|---:|---|"]
        lines += [f"| {f['run']} | {f['config']} | {f['errors']} | {f['reason']} |" for f in metrics["failed_runs"]]
    if metrics["unregistered_run_groups"]:
        lines += ["", f"Runs not in the configuration list (ignored): {metrics['unregistered_run_groups']}"]
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--config", default="configs/eval_synthetic.yaml")
    args = parser.parse_args(argv)
    config = yaml.safe_load((PROJECT_ROOT / args.config).read_text(encoding="utf-8"))
    metrics, per_question = score(config)
    out = PROJECT_ROOT / config["output_dir"]
    out.mkdir(parents=True, exist_ok=True)
    (out / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "per_question.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in per_question),
                                            encoding="utf-8")
    (out / "report.md").write_text(report(metrics), encoding="utf-8")
    print(f"Configurations scored: {list(metrics['configurations'])}")
    print(f"Wrote {out / 'report.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
