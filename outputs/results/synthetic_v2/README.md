# Synthetic benchmark v2: single vs multi-document vs multi-hop

**Status:** all 15 pre-registered runs are complete and scored automatically.

- **Design:** frozen in `benchmark/synthetic_v2/PREREGISTRATION.md` (commit `dcf76e7`, before any run). No deviation.
- **Grader audit:** 60 multi_hop answers; Claude drafted the labels and Member B reviewed them (no label changed);
  60/60 agree with the grader.
- **Failed runs:** 6 runs stopped on API errors (402, insufficient balance). Each was rerun once, as §5 allows; the
  failed runs are listed in `report.md` and kept in `outputs/predictions/_failed_synthetic/`.
- **Reporting:** separate from set 1 (`outputs/results/synthetic/`) and from the 50 hand-written questions.

To regenerate: `python -m scripts.evaluate_synthetic --config configs/eval_synthetic_v2.yaml` (writes `report.md`,
`metrics.json`, `per_question.jsonl`), and `python -m scripts.evaluate_retrieval` for the retrieval-only table.

## Setup

- **Questions:** 448 template questions from the same 149 reviewed facts as set 1, built by
  `python -m scripts.build_synthetic_questions --design 2` (no LLM).

  | Composition | What it asks | `both` | `v1.1-only` |
  |---|---|---:|---:|
  | single | one fact (the 148 questions of set 1) | 135 | 13 |
  | multi_document | the same fact type for two tournaments | 84 | 16 |
  | multi_fact | two fact types of one tournament | 92 | 8 |
  | multi_hop | a fact of a tournament identified through a bridge team | 86 | 14 |

  Multi-hop example: "Which player scored the most goals at the FIFA World Cup of the 1950s at which the country
  that hosted the 2014 edition finished second?" (Brazil → 1950 → Ademir). The tournament year is not in the
  question; it is graded on the asked fact only.
- **Corpus:** v1.1 only. **Generation:** deepseek-v4-flash, temperature 0, prompt `rag-v1-001`.
- **Grading:** automatic (`auto-grade-1`, unchanged). A composite answer is correct only if every part is.
- **Runs:** 5 configurations × 3 runs. *Accuracy* below is the per-question **majority** label (correct in at
  least 2 of 3 runs); runs of one configuration differ by at most 7 points per cell. Paired tests are exact McNemar, the gradient is Fisher
  exact; Holm adjustment within each family.

## Main results (stratum `both`, majority, Wilson 95% CI)

| Configuration | single (135) | multi_fact (92) | multi_document (84) | multi_hop (86) |
|---|---|---|---|---|
| V1 hybrid k5 | 0.89 (0.82–0.93) | 0.86 (0.77–0.92) | 0.37 (0.27–0.48) | 0.13 (0.07–0.21) |
| V1 hybrid k10 | **0.97** (0.93–0.99) | 0.96 (0.89–0.98) | 0.69 (0.59–0.78) | 0.33 (0.24–0.43) |
| V2 (hybrid, top-5 per sub-query) | 0.93 (0.87–0.96) | **1.00** (0.96–1.00) | **0.87** (0.78–0.93) | **0.38** (0.29–0.49) |
| V1 BM25 k5 | 0.45 (0.37–0.54) | 0.32 (0.23–0.42) | 0.20 (0.13–0.30) | 0.01 (0.00–0.06) |
| V1 Dense k5 | 0.90 (0.83–0.94) | 0.91 (0.84–0.96) | 0.42 (0.32–0.52) | 0.10 (0.06–0.19) |

Almost every error is an abstention: of 6,720 graded answers (15 runs × 448), 37 are wrong or partial (23 of
them partial multi_fact answers) and 1 is an API error; the rest are correct or abstained (see `report.md` for
abstention and partial rates per cell).

## Pre-registered tests

**Primary (H-V2): not supported.** On multi_hop/both, V2 is correct and V1 k10 wrong on 11 questions, the reverse
on 6 (0.33 → 0.38). Exact McNemar p = 0.33. The direction favours V2, but the difference is not significant.

**Gradient (Fisher exact, Holm within 12 contrasts).** Accuracy falls from single to multi-document to multi-hop
for every system; multi_fact (two facts of one tournament) is as easy as single.

| System | single vs multi_document | single vs multi_hop | multi_document vs multi_hop | single vs multi_fact |
|---|---|---|---|---|
| V1 k5 | 0.89 → 0.37, p = 6 × 10⁻¹⁵ | 0.89 → 0.13, p = 2 × 10⁻³⁰ | 0.37 → 0.13, p = 0.002 | 0.89 vs 0.86, n.s. |
| V1 k10 | 0.97 → 0.69, p = 4 × 10⁻⁸ | 0.97 → 0.33, p = 9 × 10⁻²⁶ | 0.69 → 0.33, p = 1 × 10⁻⁵ | 0.97 vs 0.96, n.s. |
| V2 | 0.93 → 0.87, n.s. (p = 0.71) | 0.93 → 0.38, p = 2 × 10⁻¹⁷ | 0.87 → 0.38, p = 2.5 × 10⁻¹⁰ | 0.93 → 1.00, p = 0.025 |

**Pipeline (V2 vs V1 k10, passage-budget control, Holm; see Caveats on the budget).** V2 is better on multi_document (0.69 → 0.87, +22/−7,
p = 0.024). No significant difference on single (0.97 vs 0.93, +2/−8, p = 0.22) or multi_fact (+4/−0, p = 0.22).

**Number of passages (k = 10 vs k = 5, Holm).** k = 10 is better on every composition, and no question goes from
correct to wrong: single +11/−0 (p = 0.002), multi_document +27/−0 (p = 6 × 10⁻⁸), multi_fact +9/−0
(p = 0.004), multi_hop +17/−0 (p = 5 × 10⁻⁵).

**Retriever (against Hybrid at k = 5, Holm).**
- **BM25 is worse on every composition:** single −59/+0 (p = 3 × 10⁻¹⁷), multi_document −19/+5 (p = 0.03),
  multi_fact −50/+0 (p = 1 × 10⁻¹⁴), multi_hop −10/+0 (p = 0.01).
- **Dense is tied with Hybrid on every composition** (p ≥ 0.33 unadjusted).

## Where multi-hop fails: retrieval, not generation (descriptive)

Pooled over runs, stratum `both`, from `per_question.jsonl`:

| Configuration | multi_document: correct when all facts in evidence | … when a fact is missing | multi_hop: correct when all facts in evidence | … when a fact is missing | multi_hop: all facts in evidence |
|---|---:|---:|---:|---:|---:|
| V1 k5 | 0.99 (78) | 0.09 (174) | 0.96 (27) | 0.03 (231) | 0.10 |
| V1 k10 | 1.00 (141) | 0.30 (111) | 1.00 (63) | 0.11 (195) | 0.24 |
| V2 | 1.00 (197) | 0.38 (55) | 1.00 (84) | 0.13 (174) | 0.33 |
| V1 BM25 k5 | 0.98 (45) | 0.03 (207) | — (0) | 0.01 (258) | 0.00 |
| V1 Dense k5 | 1.00 (90) | 0.09 (162) | 1.00 (15) | 0.05 (243) | 0.06 |

- **When the evidence holds every needed fact, the answer is right in 96–100% of cases** for every configuration
  and composition (single and multi_fact behave the same). When a fact is missing, the generator mostly abstains.
- **The multi-hop bottleneck is the second hop.** Share of answers whose evidence holds each fact (bridge fact /
  role fact that fixes the tournament / asked fact): V1 k10 0.77 / 0.37 / 0.45; V2 0.95 / 0.54 / 0.41.
  V2's sub-questions find the bridge fact almost always, but they are written before the bridge team is known,
  so they cannot ask for the second-hop facts directly.
- **More passages do not close the gap.** In the retrieval-only metrics (`outputs/results/retrieval/report.md`,
  hybrid, multi_hop/both) all three facts are in the top 5 / 10 / 20 for 0.10 / 0.24 / 0.33 of the questions;
  for multi_document the same figures are 0.31 / 0.56 / 0.73.
- **Implication:** an iterative pipeline (retrieve, read the bridge entity, retrieve again) targets the measured
  bottleneck; a better generator or larger k alone does not.

## Stratum `v1.1-only` (descriptive; n = 8–16 per cell)

These facts are stated only in v1.1, often only in a table or infobox. Accuracy is lower than in `both` for every
composite type (e.g. multi_hop 0.07 for every hybrid configuration). The cells are too small for tests.

## Grader audit (pre-registered sample)

- **Sample:** 60 answers drawn uniformly (seed 2026) from all 1,500 multi_hop answers of the 15 runs: 10 correct,
  50 abstained.
- **Agreement:** manual label = grader label in **60/60** cases (Wilson 95% CI 0.94–1.00). Claude drafted, Member B
  reviewed all 60 on 2026-12-06 and changed none (`benchmark/annotations/synthetic_v2_grader_audit.json`). One
  accepted answer cites an unrelated chunk for the bridge fact; citations are not graded.
- **Full scan (exploratory):** over all 1,500 multi_hop answers: 267 correct, 1,232 abstained, 1 incorrect, 0
  partial. The incorrect one picks the wrong tournament (answers Brazil instead of Sweden) and is a true error.
- **Limitation:** with 50 of 60 abstentions, the sample mostly tests the correct/abstained boundary; only the 10
  correct answers check for false positives.

## Caveats

- **All of set 1's caveats apply** (template questions, one reference table, one generator and prompt, no
  chunking ablation, corpus v1.1 only).
- **Multi-hop questions are not fully independent:** bridges reuse a few teams (Brazil, Italy, Argentina, France),
  and McNemar treats questions as independent.
- **The decade wording presupposes a unique tournament.** The three gold facts are enough to answer, but checking
  uniqueness needs the other tournaments of the decade.
- **multi_document and multi_fact are conjunctions** (two answers), not comparisons or aggregations.
- **The 148 single questions repeat set 1**; their results here replicate set 1 (V1 k5 0.89, V1 k10 0.97, BM25
  0.45 vs 0.44, Dense 0.90 vs 0.90) rather than add new questions.
- **Power:** a difference of about 15 points is detectable per cell. The primary test's observed 5-point
  difference is below that.
- **The passage budget of V2 is only approximately equal to k = 10.** k = 10 was fixed before this set because
  V2 averaged 10.2 merged passages (9.8–10.5 over 3 runs, corpus v1) on the hand-written compositional questions
  (`outputs/results/week7_v2/repeats/repeats.md`). Here V2's merged evidence (no cap)
  averages 6.0 passages on single, 9.8 on multi_fact, 11.3 on multi_document and 12.9 on multi_hop questions
  (range 8–20), because a sub-question identical to the question is dropped and multi-hop questions get more
  sub-questions. So on single facts V2 sees fewer passages than V1 k10, and on multi-hop more.
  A post-hoc, retrieval-only check (not pre-registered, computed for the final report) compares,
  per question, V2's merged evidence with hybrid top-n for the original question, n = V2's own passage count.
  Share of questions with every needed fact in the evidence (V2 majority over runs vs top-n; exact McNemar,
  unadjusted):

  | composition (both) | passages | V2 | top-n | V2 only / top-n only | p |
  |---|---:|---:|---:|---|---:|
  | single | 6.0 | 0.87 | 0.88 | 2 / 3 | 1.0 |
  | multi_fact | 9.8 | 0.97 | 0.95 | 5 / 3 | 0.73 |
  | multi_document | 11.3 | 0.79 | 0.58 | 23 / 6 | 0.002 |
  | multi_hop | 13.0 | 0.29 | 0.28 | 5 / 4 | 1.0 |

  At equal size, decomposition gathers better evidence for multi-document questions, so V2's gain there is not
  only a budget effect. For multi-hop questions it gathers no better evidence than plain top-n, which fits the
  one-shot limit (sub-questions are written before the bridge entity is known); the small, non-significant
  answer-level difference on multi_hop (0.33 → 0.38) should not be read as an evidence advantage of V2.
