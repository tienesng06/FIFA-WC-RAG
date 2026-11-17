"""Compare corpus releases by retrieval of the needed evidence (no LLM calls).

Gold passages are chunk IDs of one corpus. ``scripts/resolve_gold.py --evidence``
resolves fact-level gold evidence (``benchmark/annotations/gold_evidence/``) to
each corpus as ``gold_passage_groups``: one group of satisfying chunks per needed
fact. This script retrieves every question on every corpus and reports:

* fact coverage = mean share of needed facts (groups) with a chunk in the top-k;
* all facts     = share of questions with every fact covered (all-support).

For benchmark V1 (one fact per question) fact coverage equals Recall@k.
With ``--decomposition``, the saved retrieval queries of V2 runs (original
question plus sub-questions; no LLM call) are retrieved at top-k each and merged,
as RAG V2 does. ``--proxy-facts`` adds the earlier regex proxy for comparison.

Example:
    python -m scripts.compare_corpus_coverage --corpora v1 v1.1 --decomposition outputs/predictions/<v2 run>
"""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
import sys

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.run_rag import load_retriever
from src.utils.io_utils import corpus_paths, load_json, load_jsonl


def covered(fact, chunks):
    """Regex proxy: (year, pattern) matched by a chunk of that year's article or one naming the year."""
    year, pattern = fact
    regex = re.compile(pattern)
    return any((chunk.get("year") == year or str(year) in chunk["text"]) and regex.search(chunk["text"])
               for chunk in chunks)


def question_scores(facts, chunks):
    hits = [covered(fact, chunks) for fact in facts]
    return sum(hits) / len(hits), float(all(hits))


def group_scores(groups, chunk_ids):
    """Share of fact groups hit by ``chunk_ids`` and whether all are hit."""
    chunk_ids = set(chunk_ids)
    hits = [bool(chunk_ids & set(group)) for group in groups]
    return sum(hits) / len(hits), float(all(hits))


def summarise(scores):
    return (sum(c for c, _ in scores.values()) / len(scores), sum(a for _, a in scores.values()) / len(scores))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpora", nargs="+", default=["v1", "v1.1"])
    parser.add_argument("--benchmarks", nargs="+", default=["v1", "v2"])
    parser.add_argument("--retrievers", nargs="+", default=["bm25", "dense", "hybrid"])
    parser.add_argument("--k", nargs="+", type=int, default=[5, 10])
    parser.add_argument("--gold-dir", default="benchmark/resolved",
                        help="<gold-dir>/<corpus>/<benchmark>/questions.json from resolve_gold.py --evidence")
    parser.add_argument("--decomposition", nargs="*", default=[],
                        help="V2 prediction run dirs whose saved retrieval_queries are reused (benchmark v2).")
    parser.add_argument("--proxy-facts", default=None,
                        help="Optional regex fact file (benchmark/annotations/v2_answer_facts.json) for benchmark v2.")
    parser.add_argument("--out", default="outputs/results/corpus_v1_1/coverage")
    args = parser.parse_args(argv)
    retrieval_config = yaml.safe_load((PROJECT_ROOT / "configs/retrieval.yaml").read_text(encoding="utf-8"))
    proxy = load_json(str(PROJECT_ROOT / args.proxy_facts))["facts"] if args.proxy_facts else None
    depth = max(args.k)
    rows, per_question = [], defaultdict(dict)

    def add(corpus, benchmark, retrieval, k, scores, metric="gold"):
        coverage, complete = summarise(scores)
        rows.append({"corpus": corpus, "benchmark": benchmark, "retrieval": retrieval, "k": k,
                     "metric": metric, "fact_coverage": coverage, "all_facts": complete})

    for corpus in args.corpora:
        chunks = load_jsonl(str(corpus_paths(corpus)["chunks"]))
        by_id = {chunk["chunk_id"]: chunk for chunk in chunks}
        gold = {}
        for benchmark in args.benchmarks:
            path = PROJECT_ROOT / args.gold_dir / corpus / benchmark / "questions.json"
            questions = load_json(str(path))
            missing = [q["id"] for q in questions if not q.get("gold_passage_groups")]
            if missing:
                raise ValueError(f"{path}: no gold_passage_groups for {missing[:3]}; run resolve_gold.py --evidence")
            gold[benchmark] = questions
        for method in args.retrievers:
            retriever = load_retriever(method, retrieval_config, corpus)
            for benchmark, questions in gold.items():
                ranked = {q["id"]: [p["chunk_id"] for p in retriever.retrieve(q["question"], top_k=depth)]
                          for q in questions}
                for k in args.k:
                    scores = {q["id"]: group_scores(q["gold_passage_groups"], ranked[q["id"]][:k]) for q in questions}
                    add(corpus, benchmark, method, k, scores)
                    if method == "hybrid":
                        for q in questions:
                            per_question[q["id"]][f"{corpus}/hybrid@{k}"] = scores[q["id"]][0]
                    if proxy and benchmark == "v2":
                        add(corpus, benchmark, method, k, {q["id"]: question_scores(
                            proxy[q["id"]], [by_id[c] for c in ranked[q["id"]][:k]]) for q in questions}, "proxy")
                if method != "hybrid" or benchmark != "v2":
                    continue
                k = min(args.k)
                for run_dir in args.decomposition:
                    records = {r["question_id"]: r for r in load_jsonl(str(PROJECT_ROOT / run_dir / "predictions.jsonl"))}
                    merged, sizes = {}, []
                    for q in questions:
                        ids = []
                        for query in records[q["id"]]["retrieval_queries"]:
                            ids += [p["chunk_id"] for p in retriever.retrieve(query["query"], top_k=k)]
                        merged[q["id"]] = list(dict.fromkeys(ids))
                        sizes.append(len(merged[q["id"]]))
                    label = f"hybrid + decomposition ({Path(run_dir).name[:15]}, ~{sum(sizes) / len(sizes):.1f} passages)"
                    scores = {q["id"]: group_scores(q["gold_passage_groups"], merged[q["id"]]) for q in questions}
                    add(corpus, benchmark, label, f"{k}/query", scores)
                    if run_dir == args.decomposition[0]:
                        for q in questions:
                            per_question[q["id"]][f"{corpus}/decomp@{k}"] = scores[q["id"]][0]
                    if proxy:
                        add(corpus, benchmark, label, f"{k}/query", {q["id"]: question_scores(
                            proxy[q["id"]], [by_id[c] for c in merged[q["id"]]]) for q in questions}, "proxy")

    out = PROJECT_ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    (out / "coverage.json").write_text(json.dumps({"rows": rows, "per_question": per_question},
                                                  ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = ["# Retrieval of needed evidence: corpus comparison", "",
             "Gold = fact groups resolved per corpus (`scripts/resolve_gold.py --evidence`). Fact coverage = mean share",
             "of needed facts with a satisfying chunk retrieved (V1 benchmark: Recall@k); all facts = share of questions",
             "with every fact retrieved. Original question unless the row says decomposition.", ""]
    for benchmark in args.benchmarks:
        for metric in ("gold", "proxy"):
            selected = [r for r in rows if r["benchmark"] == benchmark and r["metric"] == metric]
            if not selected:
                continue
            lines += [f"## Benchmark {benchmark} ({metric})", "", "| Retrieval | k | " + " | ".join(
                f"{c}: coverage | {c}: all facts" for c in args.corpora) + " |",
                "|---|---:|" + "---:|---:|" * len(args.corpora)]
            keys = list(dict.fromkeys((re.sub(r"\(.*", "", r["retrieval"]).strip(), str(r["k"])) for r in selected))
            for name, k in keys:
                cells = []
                for corpus in args.corpora:
                    match = [r for r in selected if r["corpus"] == corpus and str(r["k"]) == k
                             and re.sub(r"\(.*", "", r["retrieval"]).strip() == name]
                    mean = lambda key: sum(r[key] for r in match) / len(match) if match else None
                    cells += [f"{mean('fact_coverage'):.2f}", f"{mean('all_facts'):.2f}"] if match else ["—", "—"]
                runs = len([r for r in selected if r["corpus"] == args.corpora[0] and str(r["k"]) == k
                            and re.sub(r"\(.*", "", r["retrieval"]).strip() == name])
                label = name + (f" (mean of {runs} runs' queries)" if runs > 1 else "")
                lines.append(f"| {label} | {k} | " + " | ".join(cells) + " |")
            lines.append("")
    keys = [f"{c}/hybrid@{k}" for k in args.k for c in args.corpora] + \
           ([f"{c}/decomp@{min(args.k)}" for c in args.corpora] if args.decomposition else [])
    lines += ["## Per question (hybrid, share of needed facts retrieved; decomp = first --decomposition run)", "",
              "| Question | " + " | ".join(keys) + " |", "|---|" + "---:|" * len(keys)]
    lines += [f"| {qid} | " + " | ".join(f"{values[key]:.2f}" if key in values else "—" for key in keys) + " |"
              for qid, values in per_question.items()]
    (out / "coverage.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(line for line in lines if not line.startswith("| v")))
    print("Results:", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
