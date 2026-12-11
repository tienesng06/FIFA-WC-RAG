"""Print the result tables of NUMBERS.md from the frozen result files (run from the repo root).

    .venv/bin/python report/final/make_numbers.py > /tmp/tables.md

Every number in the report should come from these tables or from a file named in NUMBERS.md.
Functions that read outputs/predictions/<run_id>/predictions.jsonl (hop_facts, configuration, v2_evidence,
v2_same_budget, hw_answer_citation, article_share) need the 36 run folders from the archive attached to the GitHub
release report-v1 (extract it at the repo root); v2_same_budget and dense_truncation also need the built corpus.
"""
import json
from collections import defaultdict
from pathlib import Path

R = Path("outputs/results")
load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))
f2 = lambda x: f"{x:.2f}"


def fmt_p(p):
    return "—" if p is None else (f"{p:.2g}" if p < 0.001 else f"{p:.3f}")


def handwritten():
    print("## HW1 / HW2 (corpus_v1_1/rag/*/repeats.json; mean of 3 runs, manual labels, fact-level gold)\n")
    print("| Set | Config | correct (min–max) | abstained | needed facts in evidence | all facts in evidence |")
    print("|---|---|---|---:|---:|---:|")
    for name, path in (("HW1 (30)", "benchmark_v1"), ("HW2 (20)", "benchmark_v2")):
        for cfg, c in load(R / f"corpus_v1_1/rag/{path}/repeats.json")["configs"].items():
            k = c["correct"]
            print(f"| {name} | {cfg} | {k['mean']:.1f} ({k['min']}–{k['max']}) | {c['abstained']['mean']:.1f} | "
                  f"{f2(c['gold_passage_coverage']['mean'])} | {f2(c['all_gold_passages']['mean'])} |")
    print()


def citation():
    print("## Citation quality, HW1 on corpus v1 only (v1_hybrid_ablation/citation_metrics.json; 1 run each, reviewed)\n")
    print("| Retriever | correct / partial / abstained | claims | precision (strict) | recall (strict) |")
    print("|---|---|---:|---:|---:|")
    for x in load(R / "v1_hybrid_ablation/citation_metrics.json"):
        a = x["answer_labels"]
        print(f"| {x['retriever']} | {a.get('correct', 0)} / {a.get('partial', 0)} / {a.get('abstained', 0)} | "
              f"{x['n_claims']} | {f2(x['precision_strict'])} | {f2(x['recall_strict'])} |")
    print()


def retrieval():
    print("## Retrieval only, no LLM (retrieval/metrics.json; cell `all` for HW, `<composition>/both` for synthetic)\n")
    print("| Set | Corpus | Retriever | cell | n | R@5 | AS@5 | AS@10 | AS@20 | MRR |")
    print("|---|---|---|---|---:|---:|---:|---:|---:|---:|")
    for s in load(R / "retrieval/metrics.json")["summary"]:
        if s["cell"] == "all" if s["benchmark"] in ("v1", "v2") else s["cell"].endswith("/both"):
            print(f"| {s['benchmark']} | {s['corpus']} | {s['retriever']} | {s['cell']} | {s['n']} | " + " | ".join(
                f2(s[k]) for k in ("recall@5", "all_support@5", "all_support@10", "all_support@20", "mrr")) + " |")
    print()


def synthetic(folder, title):
    m = load(R / folder / "metrics.json")
    cells = [c for c in ("single", "composite", "multi_document", "multi_fact", "multi_hop")
             if f"{c}/both" in next(iter(m["configurations"].values()))["cells"]]
    print(f"## {title} ({folder}/metrics.json; stratum both; MAJORITY accuracy [Wilson 95% CI], mean of runs in parentheses)\n")
    print("| Config | " + " | ".join(f"{c} (n={next(iter(m['configurations'].values()))['cells'][c + '/both']['n']})"
                                    for c in cells) + " |")
    print("|---|" + "---|" * len(cells))
    for name, cfg in m["configurations"].items():
        row = []
        for c in cells:
            v = cfg["cells"][f"{c}/both"]
            lo, hi = v["wilson95"]
            row.append(f"{f2(v['majority_accuracy'])} [{f2(lo)}–{f2(hi)}] ({f2(v['accuracy_mean'])})")
        print(f"| {name} | " + " | ".join(row) + " |")
    print(f"\n### Tests ({folder}; McNemar on majority labels unless 'Fisher'; Holm within family)\n")
    print("| family | comparison | config / cell | n | acc A | acc B | B only | A only | p | p Holm |")
    print("|---|---|---|---:|---:|---:|---:|---:|---:|---:|")
    for c in m["comparisons"]:
        fisher = c.get("test") == "fisher"
        where = f"{c.get('config', '')} {c['cell']}".strip() if not fisher else f"{c['config']}: {c['cells'][0]} vs {c['cells'][1]}" if "cells" in c else c["cell"]
        print(f"| {c['family']} | {c['name']}{' (Fisher)' if fisher else ''} | {where} | {c['n']} | {f2(c['accuracy_a'])} | "
              f"{f2(c['accuracy_b'])} | {c.get('b_correct_a_not') if c.get('b_correct_a_not') is not None else '—'} | "
              f"{c.get('a_correct_b_not') if c.get('a_correct_b_not') is not None else '—'} | {fmt_p(c['p_exact_mcnemar'])} | {fmt_p(c.get('p_holm'))} |")
    print()


def bottleneck(folder, bench):
    """Accuracy conditional on all needed facts being in the evidence, pooled over runs (stratum both)."""
    qs = {q["id"]: q for q in load(bench)}
    d = defaultdict(lambda: [0, 0, 0, 0, 0])
    for line in (R / folder / "per_question.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        q = qs[r["question_id"]]
        if q["stratum"] != "both":
            continue
        comp = "single" if q["composition"] == "single" else ("composite" if folder == "synthetic" else q["composition"])
        t = d[(r["configuration"], comp)]
        if r["all_facts"] == 1.0:
            t[0] += 1; t[1] += r["label"] == "correct"
        else:
            t[2] += 1; t[3] += r["label"] == "abstained"; t[4] += r["label"] == "correct"
    print(f"## Bottleneck, {folder} (per_question.jsonl; pooled run × question, stratum both)\n")
    print("| Config | composition | correct when all facts in evidence (n) | when a fact is missing: abstained / correct (n) |")
    print("|---|---|---|---|")
    for (cfg, comp), (n, c, mn, ab, mc) in d.items():
        print(f"| {cfg} | {comp} | {f2(c / n) if n else '—'} ({n}) | {f2(ab / mn) if mn else '—'} / {f2(mc / mn) if mn else '—'} ({mn}) |")
    print()


def by_type(folder, bench):
    """Majority accuracy per fact type, single questions in stratum both."""
    qs = {q["id"]: q for q in load(bench)}
    runs = defaultdict(list)
    for line in (R / folder / "per_question.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        runs[(r["configuration"], r["question_id"])].append(r["label"] == "correct")
    cfgs = list(load(R / folder / "metrics.json")["configurations"])
    types = sorted({q["question_type"] for q in qs.values() if q["composition"] == "single"})
    print(f"## {folder}: majority accuracy by fact type (single questions, stratum both)\n")
    print("| Type (n) | " + " | ".join(cfgs) + " |")
    print("|---|" + "---:|" * len(cfgs))
    for t in types:
        ids = [i for i, q in qs.items() if q["composition"] == "single" and q["stratum"] == "both" and q["question_type"] == t]
        if ids:
            print(f"| {t} ({len(ids)}) | " + " | ".join(
                f2(sum(sum(runs[(c, i)]) > len(runs[(c, i)]) / 2 for i in ids) / len(ids)) for c in cfgs) + " |")
    print()


def hop_facts():
    """Share of multi_hop answers (stratum both) whose evidence holds each of the three facts."""
    m = load(R / "synthetic_v2/metrics.json")
    qs = {q["id"]: q for q in load("benchmark/synthetic_v2/questions.json")}
    gold = {q["id"]: q["gold_passage_groups"] for q in load("benchmark/resolved/v1.1/synthetic_v2/questions.json")}
    print("## Syn2 multi_hop/both: evidence holds bridge fact / role fact / asked fact (outputs/predictions run files)\n")
    print("| Config | bridge | role | asked | n |")
    print("|---|---:|---:|---:|---:|")
    for name, cfg in m["configurations"].items():
        hits, n = [0, 0, 0], 0
        for rid in cfg["run_ids"]:
            for line in (Path("outputs/predictions") / rid / "predictions.jsonl").read_text(encoding="utf-8").splitlines():
                r = json.loads(line)
                q = qs[r["question_id"]]
                if q["composition"] != "multi_hop" or q["stratum"] != "both":
                    continue
                ids = {p["chunk_id"] for p in r.get("retrieved_passages") or []}
                for i, group in enumerate(gold[q["id"]]):
                    hits[i] += bool(ids & set(group))
                n += 1
        print(f"| {name} | " + " | ".join(f2(h / n) for h in hits) + f" | {n} |")
    print()


def configuration():
    """System settings: configs/*.yaml, and the run_metadata actually recorded by a Syn2 V2 run."""
    import yaml
    ret = yaml.safe_load(Path("configs/retrieval.yaml").read_text(encoding="utf-8"))
    c1 = yaml.safe_load(Path("configs/corpus.yaml").read_text(encoding="utf-8"))["chunking"]
    c11 = yaml.safe_load(Path("configs/corpus_v1_1.yaml").read_text(encoding="utf-8"))["chunking"]
    rid = load(R / "synthetic_v2/metrics.json")["configurations"]["V2"]["run_ids"][0]
    first = (Path("outputs/predictions") / rid / "predictions.jsonl").read_text(encoding="utf-8").splitlines()[0]
    md = json.loads(first)["run_metadata"]
    g, p = md["generator_settings"], md["pipeline_settings"]
    rows = [
        ("Chunking v1", f"{c1['max_tokens']}-token windows, overlap {c1['overlap']}, tokenizer {c1['tokenizer']}", "configs/corpus.yaml"),
        ("Chunking v1.1", f"strategy {c11['strategy']}, max {c11['max_tokens']} tokens, overlap {c11['overlap']}, "
                          f"context header {c11['context_header']}", "configs/corpus_v1_1.yaml"),
        ("BM25", f"k1 {ret['bm25']['params']['k1']}, b {ret['bm25']['params']['b']}", "configs/retrieval.yaml"),
        ("Dense", f"{ret['dense']['params']['model_name']}, normalised embeddings "
                  f"{ret['dense']['params']['normalize_embeddings']}", "configs/retrieval.yaml"),
        ("Hybrid", f"RRF, rrf_k {md['retriever_params']['rrf_k']}, candidate_k {md['retriever_params']['candidate_k']}", "run_metadata"),
        ("Generator", f"{g['model']}, temperature {g['temperature']}, output {g['output_mode']}, "
                      f"max_retries {g['max_retries']}, timeout {g['timeout_s']} s, prompt {md['prompt_version']}", "run_metadata"),
        ("Decomposer", f"{md['decomposer']['version']}, same model and temperature, "
                       f"max_sub_questions {p['max_sub_questions']}", "run_metadata"),
        ("RAG V2", f"top-{md['top_k']} per query, original question included {p['include_original_question']}, "
                   f"max_evidence {p['max_evidence']}, on decomposition failure: {p['on_decomposition_failure']}", "run_metadata"),
    ]
    print(f"## System configuration (configs/*.yaml; run_metadata of Syn2 run {rid})\n")
    print("| Component | Setting | Source |")
    print("|---|---|---|")
    for r in rows:
        print("| " + " | ".join(r) + " |")
    print()


def v2_evidence():
    """RAG V2 traces (stratum both, pooled run x question): queries, merged passages, decomposition status."""
    print("## RAG V2 evidence size and decomposition (outputs/predictions run files; pooled run × question, stratum both)\n")
    print("| Set | Config | composition | n | queries per question, mean | passages to generator, mean (min–max) | decomposition fallback |")
    print("|---|---|---|---:|---:|---|---:|")
    for folder, bench, set_name in (("synthetic", "benchmark/synthetic/questions.json", "Syn1"),
                                    ("synthetic_v2", "benchmark/synthetic_v2/questions.json", "Syn2")):
        qs = {q["id"]: q for q in load(bench)}
        for name, cfg in load(R / folder / "metrics.json")["configurations"].items():
            if not name.startswith("V2"):
                continue
            acc = defaultdict(lambda: [0, 0, [], 0])  # n, queries, passage counts, fallbacks
            for rid in cfg["run_ids"]:
                for line in (Path("outputs/predictions") / rid / "predictions.jsonl").read_text(encoding="utf-8").splitlines():
                    r = json.loads(line)
                    q = qs[r["question_id"]]
                    if q["stratum"] != "both":
                        continue
                    comp = q["composition"] if q["composition"] == "single" or folder == "synthetic_v2" else "composite"
                    a = acc[comp]
                    a[0] += 1
                    a[1] += len(r.get("retrieval_queries") or [])
                    a[2].append(len(r.get("retrieved_passages") or []))
                    a[3] += (r.get("decomposition") or {}).get("status") not in (None, "success")
            for comp, (n, nq, sizes, fb) in acc.items():
                print(f"| {set_name} | {name} | {comp} | {n} | {nq / n:.2f} | {sum(sizes) / n:.1f} ({min(sizes)}–{max(sizes)}) | {fb} |")
    print()


def v2_same_budget():
    """Exploratory (not pre-registered): does decomposition gather better evidence than plain top-n at the same size?

    Per question (stratum both): n = median, over the 3 runs, of the number of passages RAG-V2 gave the generator.
    V2 side: all needed facts in its merged evidence in >= 2 of 3 runs. Control: hybrid top-n for the original
    question (retrieval only, deterministic), same corpus. Exact McNemar on the two binary outcomes, unadjusted.
    """
    import statistics
    import sys
    import yaml
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # repo root, for scripts.* and src.*
    from scripts.evaluate_synthetic import mcnemar_exact
    from scripts.run_rag import load_retriever
    cfg = yaml.safe_load(Path("configs/retrieval.yaml").read_text(encoding="utf-8"))
    print("## RAG-V2 vs hybrid top-n at the same passage budget (exploratory; all needed facts in evidence, stratum both)\n")
    print("| Set | Config | composition | n | passages (mean of per-question median) | V2 all facts | hybrid top-n all facts "
          "| V2 only | top-n only | p (McNemar, unadjusted) |")
    print("|---|---|---|---:|---:|---:|---:|---:|---:|---:|")
    retrievers = {}
    for folder, bench, set_name in (("synthetic", "synthetic", "Syn1"), ("synthetic_v2", "synthetic_v2", "Syn2")):
        qs = {q["id"]: q for q in load(f"benchmark/{bench}/questions.json")}
        for name, c in load(R / folder / "metrics.json")["configurations"].items():
            if not name.startswith("V2"):
                continue
            corpus = "v1" if name.endswith("@v1") else "v1.1"
            gold = {q["id"]: q["gold_passage_groups"] for q in load(f"benchmark/resolved/{corpus}/{bench}/questions.json")}
            if corpus not in retrievers:
                retrievers[corpus] = load_retriever("hybrid", cfg, corpus)
            sizes, covered = defaultdict(list), defaultdict(list)
            for rid in c["run_ids"]:
                for line in (Path("outputs/predictions") / rid / "predictions.jsonl").read_text(encoding="utf-8").splitlines():
                    r = json.loads(line)
                    ids = {p["chunk_id"] for p in r.get("retrieved_passages") or []}
                    sizes[r["question_id"]].append(len(ids))
                    covered[r["question_id"]].append(all(ids & set(g) for g in gold[r["question_id"]]))
            cells = defaultdict(list)
            for qid, q in qs.items():
                if q["stratum"] != "both":
                    continue
                n = int(statistics.median(sizes[qid]))
                top = {p["chunk_id"] for p in retrievers[corpus].retrieve(q["question"], top_k=n)}
                comp = q["composition"] if q["composition"] == "single" or folder == "synthetic_v2" else "composite"
                cells[comp].append((n, sum(covered[qid]) * 2 > len(covered[qid]), all(top & set(g) for g in gold[qid])))
            for comp, rows in cells.items():
                v2_only = sum(a and not b for _, a, b in rows)
                top_only = sum(b and not a for _, a, b in rows)
                print(f"| {set_name} | {name} | {comp} | {len(rows)} | {sum(n for n, _, _ in rows) / len(rows):.1f} | "
                      f"{f2(sum(a for _, a, _ in rows) / len(rows))} | {f2(sum(b for _, _, b in rows) / len(rows))} | "
                      f"{v2_only} | {top_only} | {fmt_p(mcnemar_exact(v2_only, top_only))} |")
    print()


def dense_truncation():
    """Chunks longer than the dense model's input limit (embedded from their beginning only)."""
    from sentence_transformers import SentenceTransformer  # needs the cached model (HF_HUB_OFFLINE=1 works)
    model = SentenceTransformer("all-MiniLM-L6-v2", device="cpu")
    print(f"## Dense input limit (all-MiniLM-L6-v2 max_seq_length = {model.max_seq_length} word pieces incl. special tokens)\n")
    print("| Corpus | chunks | longer than the limit | share |")
    print("|---|---:|---:|---:|")
    for corpus in ("v1", "v1.1"):
        lines = Path(f"data/processed/{corpus}/chunks.jsonl").read_text(encoding="utf-8").splitlines()
        n = sum(len(model.tokenizer(json.loads(x)["text"])["input_ids"]) > model.max_seq_length for x in lines)
        print(f"| {corpus} | {len(lines)} | {n} | {f2(n / len(lines))} |")
    print()


HW_LABELLED = (  # (set, config, run, file with the run's citation metrics)
    ("HW1", "V1 BM25 k5", "20261030-194900_v1_bm25_k5", "v1_hybrid_ablation/citation_metrics.json"),
    ("HW1", "V1 Dense k5", "20261030-194956_v1_dense_k5", "v1_hybrid_ablation/citation_metrics.json"),
    ("HW1", "V1 k5", "20261107-155839_v1_hybrid_k5", "v1_hybrid_ablation/citation_metrics.json"),
    ("HW2", "V1 k5", "20261115-115313_v1-on-v2_hybrid_k5", "week7_v2/20261117T011931501224Z_c21ea47a/metrics.json"),
    ("HW2", "V1 k10", "20261115-115417_v1-on-v2_hybrid_k10", "week7_v2/20261117T011931501224Z_c21ea47a/metrics.json"),
    ("HW2", "V2", "20261117-075731_v2-on-v2_hybrid_k5", "week7_v2/20261117T011931501224Z_c21ea47a/metrics.json"),
)


def hw_answer_citation():
    """Citation-labelled runs (1 per configuration, corpus v1, reviewed): answer x citation x fact-level evidence.

    Item citation: full = every claim has a citation labelled 2; partial = some claim lacks one but has a citation;
    uncited = some claim has no inline citation. Evidence = all needed facts (fact-level gold groups) in the passages.
    """
    print("## Citation-labelled runs, HW1 and HW2 on corpus v1 (benchmark/annotations/citations; 1 labelled run per "
          "configuration, reviewed; fact-level gold)\n")
    print("| Set | Config | correct / partial / incorrect / abstained | claims | precision (strict) | recall (strict) "
          "| correct, all claims fully supported | correct, a claim weakly supported or uncited | not correct with all facts in evidence | all facts in evidence, correct |")
    print("|---|---|---|---:|---:|---:|---:|---:|---:|---|")
    for set_name, cfg, rid, metrics_file in HW_LABELLED:
        bench = "v1" if set_name == "HW1" else "v2"
        items = load(f"benchmark/annotations/citations/{bench}/{rid}.json")["items"]
        assert load(f"benchmark/annotations/citations/{bench}/{rid}.json")["review_status"] == "reviewed"
        gold = {q["id"]: q["gold_passage_groups"] for q in load(f"benchmark/resolved/v1/{bench}/questions.json")}
        ev = {}
        for line in (Path("outputs/predictions") / rid / "predictions.jsonl").read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            ids = {p["chunk_id"] for p in r.get("retrieved_passages") or []}
            ev[r["question_id"]] = all(ids & set(g) for g in gold[r["question_id"]])
        labels = defaultdict(int)
        pairs = good_pairs = claims = good_claims = 0
        full = weak = bad_with_ev = ev_n = ev_correct = 0
        for it in items:
            lab = it["answer_label"]
            labels[lab] += 1
            cl = it.get("claims") or []
            claims += len(cl)
            pairs += sum(len(c["citations"]) for c in cl)
            good_pairs += sum(v == 2 for c in cl for v in c["support"].values())
            ok = [any(v == 2 for v in c["support"].values()) for c in cl]
            good_claims += sum(ok)
            if lab == "correct":
                full += all(ok)
                weak += not all(ok)
            ev_n += ev[it["question_id"]]
            ev_correct += ev[it["question_id"]] and lab == "correct"
            bad_with_ev += ev[it["question_id"]] and lab != "correct"
        ref = load(R / metrics_file)
        ref = next(x for x in ref if x["run_id"] == rid) if isinstance(ref, list) else \
            next(x["citations"] for x in ref["runs"] if x["manifest"]["run_id"] == rid)
        assert (claims, round(good_pairs / pairs, 6), round(good_claims / claims, 6)) == \
            (ref["n_claims"], round(ref["precision_strict"], 6), round(ref["recall_strict"], 6)), rid
        print(f"| {set_name} | {cfg} @v1 | {labels['correct']} / {labels['partial']} / {labels['incorrect']} / "
              f"{labels['abstained']} | {claims} | {f2(good_pairs / pairs)} | {f2(good_claims / claims)} | {full} | {weak} | "
              f"{bad_with_ev} | {ev_correct} of {ev_n} |")
    print()


def root_causes():
    """Manual root-cause labels of non-success answers (frozen runs on corpus v1); review status as recorded."""
    print("## Root causes of non-success answers, hand-written sets on corpus v1 (benchmark/annotations/*_error_analysis*.json)\n")
    print("| Set | Run (config) | review status | non-success | root cause counts |")
    print("|---|---|---|---:|---|")
    for set_name, f in (("HW1", "v1_error_analysis.json"), ("HW1", "v1_error_analysis_hybrid.json"),
                        ("HW2", "v2_error_analysis.json")):
        d = load(f"benchmark/annotations/{f}")
        by_run = defaultdict(lambda: defaultdict(int))
        for it in d["items"]:
            if it["kind"] == "failure":
                by_run[it["run_id"].split("_", 1)[1]][it["root_cause"]] += 1
        for run, counts in by_run.items():
            print(f"| {set_name} | {run} | {d['review_status']} | {sum(counts.values())} | "
                  + ", ".join(f"{k} {v}" for k, v in sorted(counts.items(), key=lambda x: -x[1])) + " |")
    print()


def article_share():
    """Syn1 @v1.1, RAG-V1 k5, single/both: on questions whose fact is NOT in the evidence, the share of retrieved
    passages that come from the asked tournament's own article (year of the fact). Retrieval is deterministic, so
    the three runs give identical evidence; values are pooled over runs."""
    m = load(R / "synthetic/metrics.json")["configurations"]
    qs = {q["id"]: q for q in load("benchmark/synthetic/questions.json")}
    gold = {q["id"]: q["gold_passage_groups"] for q in load("benchmark/resolved/v1.1/synthetic/questions.json")}
    print("## Syn1 @v1.1 single/both, k = 5: where the retriever looks when it misses (outputs/predictions run files)\n")
    print("| Retriever | questions missed (of 135) | passages from the asked article on missed questions |")
    print("|---|---:|---:|")
    for name, cfg in (("BM25", "V1 BM25 k5 @v1.1"), ("Dense", "V1 Dense k5 @v1.1"), ("Hybrid", "V1 k5 @v1.1")):
        missed, same, total = set(), 0, 0
        for rid in m[cfg]["run_ids"]:
            for line in (Path("outputs/predictions") / rid / "predictions.jsonl").read_text(encoding="utf-8").splitlines():
                r = json.loads(line)
                q = qs[r["question_id"]]
                if q["composition"] != "single" or q["stratum"] != "both":
                    continue
                ps = r.get("retrieved_passages") or []
                g = set(gold[q["id"]][0])
                if {p["chunk_id"] for p in ps} & g:
                    continue
                missed.add(q["id"])
                doc = f"{q['facts'][0].rsplit('_', 1)[1]}_FIFA_World_Cup"
                assert any(c.startswith(doc + "_chunk_") for c in g), q["id"]
                same += sum(p["doc_id"] == doc for p in ps)
                total += len(ps)
        print(f"| {name} | {len(missed)} | {f2(same / total)} |")
    print()


def label_counts():
    """Every graded answer of every run (all strata, all compositions): label counts, pooled over runs."""
    print("## Answer labels over all runs of the template sets (per_question.jsonl; all strata, pooled run × question)\n")
    print("| Set | composition | answers | correct | abstained | partial | incorrect | error |")
    print("|---|---|---:|---:|---:|---:|---:|---:|")
    for folder, bench, set_name in (("synthetic", "benchmark/synthetic/questions.json", "Syn1"),
                                    ("synthetic_v2", "benchmark/synthetic_v2/questions.json", "Syn2")):
        qs = {q["id"]: q for q in load(bench)}
        d = defaultdict(lambda: defaultdict(int))
        for line in (R / folder / "per_question.jsonl").read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            for comp in (qs[r["question_id"]]["composition"], "all"):
                d[comp][r["label"]] += 1
        for comp, c in d.items():
            print(f"| {set_name} | {comp} | {sum(c.values())} | " + " | ".join(
                str(c[k]) for k in ("correct", "abstained", "partial", "incorrect", "error")) + " |")
    print()


def v11_only():
    """Stratum v1.1-only (facts stated only in corpus v1.1): majority accuracy with Wilson CI, per cell."""
    for folder, set_name in (("synthetic", "Syn1"), ("synthetic_v2", "Syn2")):
        confs = load(R / folder / "metrics.json")["configurations"]
        cells = [c for c in next(iter(confs.values()))["cells"] if c.endswith("/v1.1-only") and
                 (folder == "synthetic" or not c.startswith("composite"))]
        print(f"## {set_name} stratum v1.1-only ({folder}/metrics.json; MAJORITY accuracy [Wilson 95% CI])\n")
        print("| Config | " + " | ".join(f"{c.split('/')[0]} (n={next(iter(confs.values()))['cells'][c]['n']})" for c in cells) + " |")
        print("|---|" + "---|" * len(cells))
        for name, cfg in confs.items():
            print(f"| {name} | " + " | ".join(
                f"{f2(cfg['cells'][c]['majority_accuracy'])} [{f2(cfg['cells'][c]['wilson95'][0])}–{f2(cfg['cells'][c]['wilson95'][1])}]"
                for c in cells) + " |")
        print()


def outcomes():
    """Mean over runs of the share of answers that are correct / abstained / partial / other (incorrect or error),
    stratum both (metrics.json cells)."""
    print("## Answer outcomes per cell, stratum both (metrics.json; mean of runs)\n")
    print("| Set | Config | composition | correct | abstained | partial | incorrect or error |")
    print("|---|---|---|---:|---:|---:|---:|")
    for folder, set_name in (("synthetic", "Syn1"), ("synthetic_v2", "Syn2")):
        for name, cfg in load(R / folder / "metrics.json")["configurations"].items():
            for cell, v in cfg["cells"].items():
                if not cell.endswith("/both") or (folder == "synthetic_v2" and cell.startswith("composite")):
                    continue
                rest = 1 - v["accuracy_mean"] - v["abstained_mean"] - v["partial_mean"]
                assert rest > -1e-9, (name, cell)
                print(f"| {set_name} | {name} | {cell.split('/')[0]} | {f2(v['accuracy_mean'])} | "
                      f"{f2(v['abstained_mean'])} | {f2(v['partial_mean'])} | {f2(max(rest, 0.0))} |")
    print()


def failed_runs():
    """Failed runs kept under failed_runs in configs/eval_synthetic*.yaml (each was rerun under the registered rule)."""
    import yaml
    print("## Failed runs (configs/eval_synthetic*.yaml → failed_runs; questions with an error in the failed run)\n")
    print("| Set | Config | failed runs | questions with an error (per failed run) | recorded reason |")
    print("|---|---|---:|---|---|")
    for f, set_name in (("configs/eval_synthetic.yaml", "Syn1"), ("configs/eval_synthetic_v2.yaml", "Syn2")):
        by = defaultdict(list)
        for x in yaml.safe_load(Path(f).read_text(encoding="utf-8"))["failed_runs"]:
            by[x["config"]].append(x)
        for cfg, xs in by.items():
            print(f"| {set_name} | {cfg} | {len(xs)} | {', '.join(str(x['errors']) for x in xs)} | "
                  + "; ".join(dict.fromkeys(x["reason"] for x in xs)) + " |")
    print()


if __name__ == "__main__":
    handwritten()
    citation()
    retrieval()
    synthetic("synthetic", "Syn1")
    bottleneck("synthetic", "benchmark/synthetic/questions.json")
    by_type("synthetic", "benchmark/synthetic/questions.json")
    synthetic("synthetic_v2", "Syn2")
    bottleneck("synthetic_v2", "benchmark/synthetic_v2/questions.json")
    hop_facts()
    configuration()
    v2_evidence()
    v2_same_budget()
    dense_truncation()
    hw_answer_citation()
    root_causes()
    article_share()
    label_counts()
    v11_only()
    outcomes()
    failed_runs()
