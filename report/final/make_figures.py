"""Write the CSV files (pgfplots) and LaTeX tables of the Results section (run from the repo root).

    .venv/bin/python report/final/make_figures.py

Reads the same frozen result files as make_numbers.py and formats values with the same 2-decimal rule, so every
table and figure agrees with NUMBERS.md. Outputs: report/final/figures/*.csv, report/final/tables/*.tex.
"""
import json
from pathlib import Path

R = Path("outputs/results")
OUT = Path("report/final")
FIG, TAB = OUT / "figures", OUT / "tables"


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def f2(x):
    return f"{x:.2f}"


def name(cfg):
    """'V1 BM25 k5 @v1.1' -> 'RAG-V1, BM25, $k=5$' (hybrid unless named)."""
    parts = cfg.split(" @")[0].split()
    out = ["RAG-V2" if parts[0] == "V2" else "RAG-V1"]
    out += [p for p in parts[1:] if p in ("BM25", "Dense")]
    out += [f"$k={p[1:]}$" for p in parts[1:] if p.startswith("k")]
    return ", ".join(out)


def acc_ci(cell, bold=False):
    lo, hi = cell["wilson95"]
    return f"{bf(f2(cell['majority_accuracy']), bold)} [{f2(lo)}, {f2(hi)}]"


def leaders(xs):
    """True for each value equal to the maximum; xs are the displayed (rounded) values, so ties match the table."""
    m = max(xs)
    return [x == m for x in xs]


def bf(s, on):
    return f"\\textbf{{{s}}}" if on else s


def write(path, text):
    path.write_text(text, encoding="utf-8")
    print(f"wrote {path}")


# ---------------------------------------------------------------- tables

def table_handwritten():
    rows = []
    for set_name, folder in (("HW1", "benchmark_v1"), ("HW2", "benchmark_v2")):
        items = list(load(R / f"corpus_v1_1/rag/{folder}/repeats.json")["configs"].items())
        lead = leaders([round(c["correct"]["mean"], 1) for _, c in items])
        for i, (cfg, c) in enumerate(items):
            k = c["correct"]
            n = 30 if set_name == "HW1" else 20
            rows.append(f"{set_name + f' ({n})' if i == 0 else ''} & {name(cfg)} & {cfg.split('@')[1]} & "
                        f"{bf(format(k['mean'], '.1f'), lead[i])} ({k['min']}--{k['max']}) & {c['abstained']['mean']:.1f} & "
                        f"{f2(c['gold_passage_coverage']['mean'])} & {f2(c['all_gold_passages']['mean'])} \\\\")
        rows.append("\\midrule")
    body = "\n".join(rows[:-1])
    write(TAB / "handwritten.tex", "\\begin{tabular}{llcrrrr}\n\\toprule\n"
          "Set & Configuration & Corpus & Correct & Abst. & Facts & All facts \\\\\n"
          f"\\midrule\n{body}\n\\bottomrule\n\\end{{tabular}}\n")


def table_retrieval():
    summary = {(s["benchmark"], s["corpus"], s["retriever"], s["cell"]): s for s in load(R / "retrieval/metrics.json")["summary"]}
    groups = [("v1", [("HW1", "v1", "all"), ("HW2", "v2", "all"), ("Syn1 single", "synthetic", "single/both"),
                      ("Syn1 multi-fact", "synthetic", "multi_fact/both"),
                      ("Syn1 multi-document", "synthetic", "multi_document/both")]),
              ("v1.1", [("HW1", "v1", "all"), ("HW2", "v2", "all"), ("Syn2 single", "synthetic_v2", "single/both"),
                        ("Syn2 multi-fact", "synthetic_v2", "multi_fact/both"),
                        ("Syn2 multi-document", "synthetic_v2", "multi_document/both"),
                        ("Syn2 multi-hop", "synthetic_v2", "multi_hop/both")])]
    rows = []
    for corpus, items in groups:
        for j, (label, bench, cell) in enumerate(items):
            s = {r: summary[(bench, corpus, r, cell)] for r in ("bm25", "dense", "hybrid")}
            vals = []
            for m in ("all_support@5", "all_support@20"):
                xs = [round(s[r][m], 2) for r in ("bm25", "dense", "hybrid")]
                vals += [bf(f2(x), b) for x, b in zip(xs, leaders(xs))]
            vals += [f2(s["hybrid"]["mrr"])]
            rows.append(f"{corpus if j == 0 else ''} & {label} & {s['hybrid']['n']} & " + " & ".join(vals) + " \\\\")
        rows.append("\\midrule")
    body = "\n".join(rows[:-1])
    write(TAB / "retrieval.tex", "\\begin{tabular}{llrrrrrrrr}\n\\toprule\n"
          " & & & \\multicolumn{3}{c}{All-support@5} & \\multicolumn{3}{c}{All-support@20} & MRR@20 \\\\\n"
          "\\cmidrule(lr){4-6}\\cmidrule(lr){7-9}\\cmidrule(lr){10-10}\n"
          "Corpus & Question set & $n$ & BM25 & Dense & Hybrid & BM25 & Dense & Hybrid & Hybrid \\\\\n"
          f"\\midrule\n{body}\n\\bottomrule\n\\end{{tabular}}\n")


def table_syn1():
    confs = load(R / "synthetic/metrics.json")["configurations"]
    blocks = [["V1 k5 @v1", "V1 k5 @v1.1", "V1 k10 @v1", "V1 k10 @v1.1", "V2 @v1", "V2 @v1.1"],
              ["V1 k3 @v1.1", "V1 k15 @v1.1"], ["V1 BM25 k5 @v1.1", "V1 Dense k5 @v1.1"]]
    rows = []
    for block in blocks:
        lead = {x: leaders([round(confs[cfg]["cells"][x]["majority_accuracy"], 2) for cfg in block])
                for x in ("single/both", "composite/both")}
        for i, cfg in enumerate(block):
            c = confs[cfg]["cells"]
            rows.append(f"{name(cfg)} & {cfg.split('@')[1]} & {acc_ci(c['single/both'], lead['single/both'][i])} & "
                        f"{acc_ci(c['composite/both'], lead['composite/both'][i])} \\\\")
        rows.append("\\midrule")
    n = confs["V1 k5 @v1"]["cells"]
    body = "\n".join(rows[:-1])
    write(TAB / "syn1.tex", "\\begin{tabular}{llcc}\n\\toprule\n"
          f"Configuration & Corpus & Single ($n={n['single/both']['n']}$) & Composite ($n={n['composite/both']['n']}$) \\\\\n"
          f"\\midrule\n{body}\n\\bottomrule\n\\end{{tabular}}\n")


SYN2_CELLS = ("single", "multi_fact", "multi_document", "multi_hop")


def table_syn2():
    confs = load(R / "synthetic_v2/metrics.json")["configurations"]
    first = next(iter(confs.values()))["cells"]
    head = " & ".join(f"\\begin{{tabular}}{{@{{}}c@{{}}}}{c.replace('_', '-')}\\\\($n={first[c + '/both']['n']}$)\\end{{tabular}}"
                      for c in SYN2_CELLS)
    lead = {x: leaders([round(c["cells"][x + "/both"]["majority_accuracy"], 2) for c in confs.values()])
            for x in SYN2_CELLS}
    rows = [f"{name(cfg)} & " + " & ".join(acc_ci(c["cells"][x + "/both"], lead[x][i]) for x in SYN2_CELLS) + " \\\\"
            for i, (cfg, c) in enumerate(confs.items())]
    write(TAB / "syn2.tex", "\\begin{tabular}{lcccc}\n\\toprule\n"
          f"Configuration & {head} \\\\\n\\midrule\n" + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")


def numbers_table(heading):
    """Rows (lists of cell strings) of the NUMBERS.md table whose '## ' heading starts with `heading`."""
    lines = (OUT / "NUMBERS.md").read_text(encoding="utf-8").splitlines()
    start = next(i for i, x in enumerate(lines) if x.startswith("## " + heading))
    rows = []
    for x in lines[start + 1:]:
        if x.startswith("## "):
            break
        if x.startswith("|"):
            rows.append([c.strip() for c in x.strip("|").split("|")])
    return rows[2:]  # drop header and separator


def table_bottleneck(path, configs):
    """Syn2: accuracy with all needed facts in the evidence vs with one missing (NUMBERS §3 bottleneck table)."""
    rows, last = [], None
    for cfg, comp, ok, miss in numbers_table("Bottleneck, synthetic_v2"):
        if cfg not in configs:
            continue
        n_ok = ok.split("(")[1].rstrip(")")
        acc = ok.split()[0]
        ab, _, co, n_miss = miss.replace("(", "").replace(")", "").split()
        if last is not None and cfg != last:
            rows.append("\\midrule")
        rows.append(f"{name(cfg) if cfg != last else ''} & {comp.replace('_', '-')} & {n_ok} & {acc} & "
                    f"{n_miss} & {ab} & {co} \\\\")
        last = cfg
    write(TAB / path, "\\begin{tabular}{llrrrrr}\n\\toprule\n"
          " & & \\multicolumn{2}{c}{All facts in evidence} & \\multicolumn{3}{c}{A fact missing} \\\\\n"
          "\\cmidrule(lr){3-4}\\cmidrule(lr){5-7}\n"
          "Configuration & Type & $n$ & Correct & $n$ & Abstained & Correct \\\\\n"
          "\\midrule\n" + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")


def table_hop():
    """Syn2 multi-hop: per-fact evidence hits, passages and accuracy (NUMBERS §3)."""
    hits = {r[0]: r[1:4] for r in numbers_table("Syn2 multi_hop/both: evidence holds")}
    acc = {r[0]: r[5].split()[0] for r in numbers_table("Syn2 (synthetic_v2")}
    v2_size = next(r[5].split()[0] for r in numbers_table("RAG V2 evidence size")
                   if r[0] == "Syn2" and r[2] == "multi_hop")
    rows = []
    for cfg in ("V1 BM25 k5", "V1 Dense k5", "V1 k5", "V1 k10", "V2"):
        size = v2_size if cfg == "V2" else cfg.split("k")[-1]
        rows.append(f"{name(cfg)} & {size} & " + " & ".join(hits[cfg]) + f" & {acc[cfg]} \\\\")
    write(TAB / "hop.tex", "\\begin{tabular}{lrcccc}\n\\toprule\n"
          " & & \\multicolumn{3}{c}{Fact in evidence} & \\\\\n\\cmidrule(lr){3-5}\n"
          "Configuration & Passages & Bridge & Role & Asked & Accuracy \\\\\n\\midrule\n" + "\n".join(rows) +
          "\n\\bottomrule\n\\end{tabular}\n")


# ---------------------------------------------------------------- appendix tables (all read from NUMBERS.md §3)

def cfg_cell(cfg):
    """'V1 k5 @v1.1' -> 'RAG-V1, $k=5$ & v1.1'; Syn2 configs have no corpus suffix (v1.1)."""
    return f"{name(cfg)} & {cfg.split('@')[1] if '@' in cfg else 'v1.1'}"


def tex(s):
    return s.replace("–", "--").replace("_", "-").replace("[", "{[}").replace("]", "{]}")


def simple_table(path, spec, header, rows):
    write(TAB / path, f"\\begin{{tabular}}{{{spec}}}\n\\toprule\n{header} \\\\\n\\midrule\n"
          + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")


def table_app_type():
    rows = numbers_table("synthetic: majority accuracy by fact type")
    head = (OUT / "NUMBERS.md").read_text(encoding="utf-8").split("## synthetic: majority accuracy by fact type")[1]
    cfgs = [c.strip() for c in head.splitlines()[2].strip("|").split("|")[1:]]
    types = [r[0] for r in rows]
    short = {"champion": "Champ.", "final_score": "Final sc.", "golden_ball": "G.\\ Ball", "golden_boot": "G.\\ Boot",
             "golden_glove": "G.\\ Glove", "host": "Host", "runner_up": "Runner-up", "top_scorer": "Top sc.",
             "total_goals": "Goals"}
    header = "Configuration & Corpus & " + " & ".join(
        f"\\begin{{tabular}}{{@{{}}c@{{}}}}{short[t.split()[0]]}\\\\{t.split()[1]}\\end{{tabular}}" for t in types)
    body = [f"{cfg_cell(c)} & " + " & ".join(r[j + 1] for r in rows) + " \\\\" for j, c in enumerate(cfgs)]
    simple_table("app_type.tex", "ll" + "r" * len(types), header.replace("(", "($n=").replace(")", "$)"), body)


def table_app_v11():
    s1 = numbers_table("Syn1 stratum v1.1-only")
    s2 = numbers_table("Syn2 stratum v1.1-only")
    body = [f"{cfg_cell(r[0])} & {tex(r[1])} & {tex(r[2])} & & & \\\\" for r in s1]
    body += ["\\midrule"] + [f"{cfg_cell(r[0])} & {tex(r[1])} & & {tex(r[2])} & {tex(r[3])} & {tex(r[4])} \\\\" for r in s2]
    simple_table("app_v11.tex", "llccccc",
                 "Configuration & Corpus & Single & Composite & Multi-document & Multi-fact & Multi-hop", body)


def table_app_outcomes():
    body, last = [], None
    for set_name, cfg, comp, c, a, p, o in numbers_table("Answer outcomes per cell"):
        if last and set_name != last:
            body.append("\\midrule")
        body.append(f"{set_name} & {cfg_cell(cfg)} & {comp.replace('_', '-')} & {c} & {a} & {p} & {o} \\\\")
        last = set_name
    simple_table("app_outcomes.tex", "lllrrrrr",
                 "Set & Configuration & Corpus & Type & Correct & Abstained & Partial & Incorrect or error", body)


def table_app_failed():
    body = [f"{s} & {cfg_cell(c)} & {n} & {e} & {tex(reason)} \\\\" for s, c, n, e, reason in numbers_table("Failed runs")]
    simple_table("app_failed.tex", "lllrrp{0.27\\linewidth}",
                 "Set & Configuration & Corpus & Failed runs & Errors per run & Recorded cause", body)


def table_app_retrieval():
    label = {"v1": "HW1", "v2": "HW2", "synthetic": "Syn1", "synthetic_v2": "Syn2"}
    body = [f"{label[s]} & {corpus} & {r.replace('bm25', 'BM25').replace('dense', 'Dense').replace('hybrid', 'Hybrid')} & "
            f"{cell.split('/')[0].replace('_', '-')} & " + " & ".join(v) + " \\\\"
            for s, corpus, r, cell, *v in numbers_table("Retrieval only, no LLM")]
    simple_table("app_retrieval.tex", "llllrrrrrr",
                 "Set & Corpus & Retriever & Questions & $n$ & R@5 & AS@5 & AS@10 & AS@20 & MRR", body)


# ---------------------------------------------------------------- figures (CSV, ';'-separated)

def fig_gradient():
    """Syn2 majority accuracy with Wilson interval as error distances, one row per composition."""
    confs = load(R / "synthetic_v2/metrics.json")["configurations"]
    keys = {"V1 k5": "vfive", "V1 k10": "vten", "V2": "vtwo"}
    lines = ["idx;comp;" + ";".join(f"{k};{k}_minus;{k}_plus" for k in keys.values())]
    for i, cell in enumerate(SYN2_CELLS):
        vals = []
        for cfg in keys:
            c = confs[cfg]["cells"][cell + "/both"]
            a, (lo, hi) = c["majority_accuracy"], c["wilson95"]
            vals += [f"{a:.4f}", f"{a - lo:.4f}", f"{hi - a:.4f}"]
        lines.append(f"{i};{cell};" + ";".join(vals))
    write(FIG / "syn2_gradient.csv", "\n".join(lines) + "\n")


def fig_k():
    """Syn1, RAG-V1 hybrid on v1.1, k = 3/5/10/15: majority accuracy with Wilson interval."""
    confs = load(R / "synthetic/metrics.json")["configurations"]
    lines = ["k;single;single_minus;single_plus;composite;composite_minus;composite_plus"]
    for k in (3, 5, 10, 15):
        vals = []
        for cell in ("single", "composite"):
            c = confs[f"V1 k{k} @v1.1"]["cells"][cell + "/both"]
            a, (lo, hi) = c["majority_accuracy"], c["wilson95"]
            vals += [f"{a:.4f}", f"{a - lo:.4f}", f"{hi - a:.4f}"]
        lines.append(f"{k};" + ";".join(vals))
    write(FIG / "syn1_k.csv", "\n".join(lines) + "\n")


def fig_allsupport():
    """Retrieval only, hybrid, corpus v1.1, Syn2: All-support@k for every cutoff, one column per composition."""
    m = load(R / "retrieval/metrics.json")
    rows = {s["cell"]: s for s in m["summary"]
            if s["benchmark"] == "synthetic_v2" and s["corpus"] == "v1.1" and s["retriever"] == "hybrid"}
    lines = ["k;" + ";".join(c.replace("_", "") for c in SYN2_CELLS)]
    for k in m["cutoffs"]:
        lines.append(f"{k};" + ";".join(f"{rows[c + '/both'][f'all_support@{k}']:.4f}" for c in SYN2_CELLS))
    write(FIG / "syn2_allsupport.csv", "\n".join(lines) + "\n")


if __name__ == "__main__":
    FIG.mkdir(exist_ok=True)
    TAB.mkdir(exist_ok=True)
    table_handwritten()
    table_retrieval()
    table_syn1()
    table_syn2()
    table_bottleneck("bottleneck.tex", ("V1 k10", "V2"))
    table_bottleneck("app_bottleneck.tex", ("V1 k5", "V1 BM25 k5", "V1 Dense k5"))
    table_hop()
    table_app_type()
    table_app_v11()
    table_app_outcomes()
    table_app_failed()
    table_app_retrieval()
    fig_gradient()
    fig_k()
    fig_allsupport()
