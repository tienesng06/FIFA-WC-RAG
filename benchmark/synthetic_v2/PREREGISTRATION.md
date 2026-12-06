# Synthetic benchmark v2: pre-registration

Written 2026-12-06, **before any run on this benchmark**. Anything changed after the first run is listed
under "Deviations" at the end, with the reason and date. It extends the first synthetic benchmark
(`benchmark/synthetic/PREREGISTRATION.md`); that set, its runs and its results stay frozen and are not
re-analysed here.

## 1. Purpose

In the first synthetic set each composite type has only 18 questions in stratum `both`, and there is no
multi-hop type. Neither is enough to test how the system changes from single-fact to multi-document
to multi-hop questions, which is the main research result the project asks for (`project_0.md` §5).
This set has about 100 questions per composite type and adds a **multi-hop (bridge)** type.

## 2. Frozen inputs

| Input | Value |
|---|---|
| Facts (reviewed by B, 2026-11-20; same file as set 1) | `benchmark/synthetic/facts.json`, sha256 `4f3cf0cb115a…` |
| Questions | `benchmark/synthetic_v2/questions.json`, sha256 `4fe5c27a8b38…` (`design_version: synthetic-questions-2`) |
| Gold evidence per question | `benchmark/synthetic_v2/gold_evidence.json`, sha256 `08e0a2dfaae8…`; resolved to `benchmark/resolved/v1.1/synthetic_v2/` |
| Corpus | v1.1 only, chunks sha256 `8dc776a4587b…` |
| Generator, decomposer, retrievers | as in set 1 (`dsv4flash`, temperature 0, prompt `rag-v1-001`; `query-decomposition-v2-002`; BM25, Dense, Hybrid RRF) |
| Grader | `src/evaluation/auto_grader.py`, `auto-grade-1`, sha256 `5e05263e1a52…` (unchanged) |
| Scorer and comparisons | `scripts/evaluate_synthetic.py`, `configs/eval_synthetic_v2.yaml` |

## 3. Questions

Built by `python -m scripts.build_synthetic_questions --design 2` (seed 2026, no LLM). 448 questions:

| | both | v1.1-only |
|---|---:|---:|
| single (the 148 questions of set 1, unchanged) | 135 | 13 |
| multi_document (same fact type, two tournaments) | 84 | 16 |
| multi_fact (two fact types, one tournament) | 92 | 8 |
| multi_hop (bridge, see below) | 86 | 14 |

- **multi_document:** set 1's per-type quota × 5 (100), same templates.
- **multi_fact:** 100 drawn from every (year, pair type), the six set 1 pair types plus host + runner-up and
  host + total goals. Set 1 drew only one pair per year, which caps the type at about 22.
- **multi_hop (bridge):** a country fact of tournament y1 names a team (the bridge). The question asks for
  a fact of **the only tournament of a given decade at which that team was champion, runner-up or host**.
  Example: "Which player scored the most goals at the FIFA World Cup of the 1950s at which the country that
  hosted the 2014 edition finished second?" (Brazil → 1950 → Ademir). The tournament year is not in the question.
  - One question per bridge. 100 of the 193 usable bridges are drawn at random, covering 19 target tournaments.
  - Germany and West Germany are never the bridge, because FIFA counts their records together.
  - The asked fact never shares an answer string with the bridge facts, so naming the bridge team is not an answer.
  - Gold evidence = the three facts (bridge fact at y1, role fact at y2, asked fact at y2); the question is
    **graded on the asked fact only**.
- Strata as in set 1: a question is `both` only if every fact it uses is stated in both corpora.

## 4. Grading

`auto-grade-1`, unchanged (set 1 §4). Composite questions are correct only if every part is matched;
multi_hop questions have the parts of the asked fact only.

**Grader audit (new types).** One random sample of 60 graded multi_hop answers (`random.Random(2026)`, drawn
uniformly from all runs) is labelled by hand: Claude drafts, Member B reviews. Agreement with the grader is
reported. multi_document and multi_fact use the same grading rules as set 1, which were audited (60/60).
The grader is not changed after the runs unless the audit finds a bug (recorded as a deviation, results
reported with both versions).

## 5. Runs

Corpus v1.1 only, 3 runs per configuration, every run on the full question file.

| Configuration | Purpose |
|---|---|
| RAG V1, hybrid, k = 5 | baseline; k and retriever reference |
| RAG V1, hybrid, k = 10 | equal passage budget for RAG V2 |
| RAG V2, hybrid, top-5 per query | the V2 multi-hop improvement |
| RAG V1, BM25, k = 5 | sparse baseline |
| RAG V1, Dense, k = 5 | dense baseline |

Rules (lessons from set 1): at most 4 processes; runs of one configuration one after another; the laptop
stays awake with its lid open. A run that stops early or has errors on more than 5% of questions is rerun
once; the failed run is kept and listed.

## 6. Hypotheses and analysis

Unit = question; per-configuration **majority label** (correct in more than half of the runs).

- **Primary (H-V2).** On multi_hop/both (n = 86), RAG V2 is correct more often than RAG V1 k = 10 (equal
  passage budget). Exact two-sided McNemar, α = 0.05, no adjustment.
- **Secondary** (unadjusted p and Holm within each family, `configs/eval_synthetic_v2.yaml`):
  - **gradient** (unpaired, Fisher exact): for V1 k5, V1 k10 and V2, single/both vs each of multi_document,
    multi_fact and multi_hop (both), and multi_document vs multi_hop;
  - **pipeline:** V2 vs V1 k10 on single, multi_document and multi_fact (both);
  - **k:** k = 10 vs k = 5 on each composition (both);
  - **retriever:** BM25 vs Hybrid and Dense vs Hybrid at k = 5 on each composition (both).
- **Descriptive (bottlenecks):** evidence coverage per composition (share of needed facts in the evidence,
  share of questions with all of them); accuracy conditional on all facts being in the evidence vs not;
  abstention and partial rates; stratum `v1.1-only`; retrieval-only Recall@k / All-support@k / MRR
  (`scripts/evaluate_retrieval.py`).
- **Power.** About 84–135 paired questions per cell: a difference of about 15 points is detectable
  (set 1 §6). Smaller differences may not be significant and are reported as such.

## 7. Limitations known in advance

- All of set 1 §7 (templates, one reference table, one generator, no chunking ablation).
- Bridge questions reuse a few teams (Brazil, Italy, Argentina, France, …), so multi_hop questions are not
  fully independent; McNemar treats them as independent. 100 different bridges limit this.
- The decade presupposes a unique tournament; the three facts are enough to answer, but checking that the
  team had that role only once in the decade needs the other tournaments of the decade (not in gold evidence).
- **Design note (before any run).** A first version asked for the "next / previous tournament at which the
  team …". A 6-question smoke test (V1 k10 and V2, outputs not kept as runs) abstained on every question:
  "next" needs every tournament in between, which three facts cannot show. It was replaced by the decade
  wording; a second smoke test on 10 questions answered 5 (V1 k10) and 7 (V2). Smoke-test questions are
  part of this set; their smoke outputs are not used in any analysis.
- multi_document and multi_fact are conjunctions (two answers), not comparisons or aggregations.
- The 148 single questions repeat set 1; their results here are a replication, not new questions.

## Deviations

None yet.
