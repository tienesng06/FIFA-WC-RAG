"""Retrieval-only metrics (no LLM): Recall@k, all-support@k and MRR for every benchmark x corpus x retriever.

Relevance is the fact-level gold resolved per corpus (benchmark/resolved/<corpus>/<benchmark>/questions.json):
each question has ``gold_passage_groups``, one group of satisfying chunks per needed fact.

- Recall@k: some needed fact has a satisfying chunk in the top k (project definition, any hit).
- All-support@k: every needed fact has a satisfying chunk in the top k (= Recall@k for single-fact questions).
- MRR: reciprocal rank of the first satisfying chunk of any needed fact.

Retrieval is deterministic, so one pass per configuration is exact. Paired retriever comparisons use the exact
McNemar test on All-support@5 per question.

    python -m scripts.evaluate_retrieval
"""
import argparse
import itertools
from pathlib import Path

import yaml

from scripts.evaluate_synthetic import mcnemar_exact, wilson
from scripts.run_rag import load_retriever
from src.utils.io_utils import load_json, save_json

BENCHMARKS = ("v1", "v2", "synthetic", "synthetic_v2")  # synthetic_v2 is resolved for v1.1 only
CORPORA = ("v1", "v1.1")
RETRIEVERS = ("bm25", "dense", "hybrid")
CUTOFFS = (1, 3, 5, 10, 20)
DEPTH = max(CUTOFFS)


def cell_of(benchmark: str, question: dict) -> str:
    """Synthetic: composition within stratum `both` (comparable across corpora); others: question type."""
    if benchmark.startswith("synthetic"):
        return f"{question['composition']}/{question['stratum']}"
    return question["question_type"]


def score_question(ranked: list[str], groups: list[list[str]]) -> dict:
    first = [next((rank for rank, cid in enumerate(ranked, 1) if cid in set(group)), None) for group in groups]
    row = {}
    for k in CUTOFFS:
        hits = [rank is not None and rank <= k for rank in first]
        row[f"recall@{k}"] = float(any(hits))
        row[f"all_support@{k}"] = float(all(hits))
    found = [rank for rank in first if rank is not None]
    row["mrr"] = 1.0 / min(found) if found else 0.0
    return row


def mean(rows: list[dict], key: str) -> float:
    return sum(r[key] for r in rows) / len(rows)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output-dir", default="outputs/results/retrieval")
    args = parser.parse_args(argv)
    retrieval_config = yaml.safe_load(Path("configs/retrieval.yaml").read_text(encoding="utf-8"))

    per_question = {}  # (benchmark, corpus, retriever) -> {qid: row}
    for corpus in CORPORA:
        for retriever_name in RETRIEVERS:
            retriever = load_retriever(retriever_name, retrieval_config, corpus)
            for benchmark in BENCHMARKS:
                path = Path(f"benchmark/resolved/{corpus}/{benchmark}/questions.json")
                if not path.is_file():
                    continue
                rows = {}
                for q in load_json(path):
                    groups = q.get("gold_passage_groups") or []
                    if not groups or any(not g for g in groups):
                        continue  # fact not stated in this corpus (synthetic v1.1-only on v1)
                    ranked = [p["chunk_id"] for p in retriever.retrieve(q["question"], top_k=DEPTH)]
                    rows[q["id"]] = {"cell": cell_of(benchmark, q), **score_question(ranked, groups)}
                per_question[(benchmark, corpus, retriever_name)] = rows
                print(f"{benchmark:9} {corpus:4} {retriever_name:6} n={len(rows)}")

    keys = [f"recall@{k}" for k in CUTOFFS] + [f"all_support@{k}" for k in CUTOFFS] + ["mrr"]
    summary, comparisons = [], []
    for (benchmark, corpus, retriever_name), rows in per_question.items():
        cells = sorted({r["cell"] for r in rows.values()})
        for cell in ["all", *cells]:
            sel = [r for r in rows.values() if cell == "all" or r["cell"] == cell]
            hits = int(sum(r["all_support@5"] for r in sel))
            summary.append({"benchmark": benchmark, "corpus": corpus, "retriever": retriever_name, "cell": cell,
                            "n": len(sel), **{k: mean(sel, k) for k in keys},
                            "all_support@5_wilson": wilson(hits, len(sel))})
    for benchmark, corpus in itertools.product(BENCHMARKS, CORPORA):
        if (benchmark, corpus, RETRIEVERS[0]) not in per_question:
            continue
        for a, b in itertools.combinations(RETRIEVERS, 2):
            ra, rb = per_question[(benchmark, corpus, a)], per_question[(benchmark, corpus, b)]
            cells = sorted({r["cell"] for r in ra.values()})
            for cell in ["all", *cells]:
                ids = [q for q in ra if q in rb and (cell == "all" or ra[q]["cell"] == cell)]
                b_only = sum(rb[q]["all_support@5"] > ra[q]["all_support@5"] for q in ids)
                a_only = sum(ra[q]["all_support@5"] > rb[q]["all_support@5"] for q in ids)
                comparisons.append({"benchmark": benchmark, "corpus": corpus, "a": a, "b": b, "cell": cell,
                                    "n": len(ids), "a_only": a_only, "b_only": b_only,
                                    "p_exact_mcnemar": mcnemar_exact(a_only, b_only)})

    out = Path(args.output_dir)
    save_json({"cutoffs": list(CUTOFFS), "summary": summary, "comparisons": comparisons,
               "per_question": {"|".join(k): v for k, v in per_question.items()}}, out / "metrics.json")
    lines = ["# Retrieval-only metrics (no LLM)", "",
             "Generated by `python -m scripts.evaluate_retrieval`. Gold = fact-level groups resolved per corpus.",
             "Recall@k = any needed fact in top k; AS@k = all needed facts in top k; MRR over any needed fact.", "",
             "| benchmark | corpus | retriever | cell | n | R@1 | R@3 | R@5 | R@10 | R@20 | AS@5 | AS@10 | AS@20 | MRR |",
             "|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for s in summary:
        lines.append(f"| {s['benchmark']} | {s['corpus']} | {s['retriever']} | {s['cell']} | {s['n']} | "
                     + " | ".join(f"{s[k]:.2f}" for k in ("recall@1", "recall@3", "recall@5", "recall@10",
                                                           "recall@20", "all_support@5", "all_support@10",
                                                           "all_support@20", "mrr")) + " |")
    lines += ["", "## Paired retriever comparisons (All-support@5, exact McNemar, unadjusted)", "",
              "| benchmark | corpus | a vs b | cell | n | a only | b only | p |", "|---|---|---|---|---:|---:|---:|---:|"]
    for c in comparisons:
        lines.append(f"| {c['benchmark']} | {c['corpus']} | {c['a']} vs {c['b']} | {c['cell']} | {c['n']} | "
                     f"{c['a_only']} | {c['b_only']} | {c['p_exact_mcnemar']:.3g} |")
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {out}/metrics.json and report.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
