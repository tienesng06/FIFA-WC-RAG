# Synthetic benchmark: corpus, pipeline, k and retriever (steps 3–4)

**Status:** all 30 pre-registered runs are complete and scored automatically.

- **Grader audit:** Claude drafted the labels and Member B reviewed them (no label changed); 65/65 agree with the grader.
- **Design:** frozen in `benchmark/synthetic/PREREGISTRATION.md` (commit `704614f`, before any run). One deviation
  (a second rerun for three configurations) is recorded there.
- **Reporting:** this benchmark is reported separately from the 50 hand-written questions.

To regenerate: `python -m scripts.evaluate_synthetic --config configs/eval_synthetic.yaml`. This writes
`report.md` (every table), `metrics.json` and `per_question.jsonl` (one graded answer per run and question).

## Setup

- **Questions:** 188 template questions, generated from 149 reviewed reference facts. The 2014 Golden Ball is
  stated in neither corpus and is excluded. Each question is either:
  - **single** (one fact): 148 questions, of which 135 are stated in both corpora and 13 only in v1.1; or
  - **composite** (two facts, correct only if both are answered): 40 questions, of which 36 are `both` and 4
    `v1.1-only`.
- **Grading:** automatic, by alias matching (`auto-grade-1`).
- **Generation:** deepseek-v4-flash, temperature 0, prompt `rag-v1-001`.
- **Runs:** 3 per configuration, 10 configurations, 30 runs in total.
- **How to read the numbers:**
  - *Accuracy* is the **majority** accuracy: a question counts as correct if it is correct in at least 2 of the
    3 runs (the pre-registered unit). The Wilson 95% interval is computed on these labels. Mean-over-runs accuracy
    is in `report.md`. Runs of one configuration differ by at most 6 points per cell (2 of the 36 composite
    questions) and at most 3 points on single facts, because retrieval is deterministic.
  - Rates that are not accuracies (evidence coverage, abstention) are means over the 3 runs.
  - Comparisons use the exact McNemar test on the majority labels, with Holm adjustment inside each family.
- **Scope:** Exp 1 (number of passages) and Exp 2 (retriever) use RAG V1 on corpus v1.1. They reuse the
  hybrid k = 5 and k = 10 configurations from step 3.

## Main results (stratum `both`: the fact is stated in both corpora)

| Configuration | Single (n = 135) | 95% CI | Composite (n = 36) | 95% CI | Single: all facts in evidence |
|---|---:|---|---:|---|---:|
| V1 k5 @v1 | 0.67 | 0.58–0.74 | 0.53 | 0.37–0.68 | 0.57 |
| V1 k5 @v1.1 | **0.89** | 0.82–0.93 | 0.56 | 0.40–0.70 | 0.84 |
| V1 k10 @v1 | 0.76 | 0.68–0.82 | 0.67 | 0.50–0.80 | 0.66 |
| V1 k10 @v1.1 | **0.97** | 0.93–0.99 | 0.75 | 0.59–0.86 | 0.96 |
| V2 @v1 | 0.72 | 0.64–0.79 | 0.64 | 0.48–0.78 | 0.62 |
| V2 @v1.1 | **0.90** | 0.84–0.94 | **0.92** | 0.78–0.97 | 0.85 |

### Pre-registered tests

**Primary (H1).** For RAG V1 k5 on single facts, v1.1 is correct and v1 wrong on 34 questions, and the reverse
holds for 4 (0.67 → 0.89). Exact McNemar p = 6.0 × 10⁻⁷, so **H1 is supported**.

**Corpus family** (v1 vs v1.1, Holm-adjusted):

| Pipeline | Single facts | Composites |
|---|---|---|
| V1 k10 | +31/−2, p = 6.5 × 10⁻⁷ | +8/−5, p = 1.0 (n.s.) |
| V2 | +29/−4, p = 4.4 × 10⁻⁵ | +10/−0, p = 0.006 |
| V1 k5 | (primary test above) | +5/−4, p = 1.0 (n.s.) |

**Pipeline family** (V2 against V1 k10, which has about the same passage budget):

| Corpus | Single facts | Composites |
|---|---|---|
| v1.1 | V1 k10 better: 0.97 vs 0.90, +0/−9 for V2, Holm p = 0.016 | V2 better: 0.92 vs 0.75, +8/−2, Holm p = 0.33 (n.s.) |
| v1 | no difference (p ≥ 0.45) | no difference (p ≥ 0.45) |

## Exp 1: number of passages (RAG V1, hybrid, v1.1)

| k | 3 | 5 | 10 | 15 |
|---|---:|---:|---:|---:|
| Single, `both` (135) | 0.78 | 0.89 | 0.97 | **0.99** |
| Composite, `both` (36) | 0.36 | 0.56 | 0.75 | **0.89** |
| All needed facts in evidence (single) | 0.70 | 0.84 | 0.96 | 0.98 |
| Abstained (single) | 0.22 | 0.11 | 0.03 | 0.01 |

All three k contrasts against k = 5 are significant after Holm adjustment:

| Contrast vs k = 5 | Single facts | Composites |
|---|---|---|
| k = 3 | −15/+0, p = 4 × 10⁻⁴ | −7/+0, p = 0.031 |
| k = 10 | +11/−0, p = 0.003 | +8/−1, p = 0.039 |
| k = 15 | +13/−0, p = 0.001 | +12/−0, p = 0.002 |

**No point where more context hurts within k ≤ 15 (the Week 8 question).** Accuracy rises and abstention falls
monotonically.

- From k = 5 to k = 15, no question went from correct to wrong.
- From k = 5 to k = 10, one composite question did.
- The cost is prompt length, which grows from about 1,300 tokens at k = 5 to about 3,000 at k = 15.

## Exp 2: retriever (RAG V1, k = 5, v1.1)

| | BM25 | Dense | Hybrid |
|---|---:|---:|---:|
| Single, `both` (135) | 0.44 | 0.90 | 0.89 |
| Composite, `both` (36) | 0.19 | 0.56 | 0.56 |
| All needed facts in evidence (single) | 0.40 | 0.87 | 0.84 |
| Abstained (single) | 0.54 | 0.10 | 0.11 |

- **BM25 is far behind both other retrievers.** Against Hybrid it loses 60 single-fact questions and gains none
  (Holm p ≈ 10⁻¹⁷); against Dense it loses 66 and gains 5.
- **Dense and Hybrid are tied:** +13/−12 on single facts and +8/−8 on composites, p = 1.0.
- **BM25 fails by year drift.** On the single facts it misses (81 of 135 in one run), only 20% of the
  passages it retrieves come from the asked tournament's article. The rest are other tournaments' Introduction,
  Awards or Broadcasting sections, which share every query word except the year.
- **Dense misses for a different reason.** It misses 17 questions, and 93% of its passages on those come from the
  right article: it finds the tournament but not the passage that states the fact.
- **Hybrid sits in between:** it misses 21 questions, with 52% of passages from the right article.
- **This confirms the retrieval-only corpus study:** BM25 0.67 vs Hybrid 0.93 at k = 5 on benchmark V1.

## By question type (single facts in `both`, majority accuracy)

| Type (n) | V1 k5 @v1 | V1 k5 @v1.1 | V1 k10 @v1.1 | V2 @v1.1 | BM25 k5 @v1.1 | Dense k5 @v1.1 |
|---|---:|---:|---:|---:|---:|---:|
| champion (22) | 0.86 | 0.95 | 0.95 | 0.95 | 0.77 | 0.77 |
| host (22) | 1.00 | 1.00 | 1.00 | 1.00 | 0.64 | 0.86 |
| runner-up (20) | 0.90 | 0.95 | 0.95 | 0.95 | 0.35 | 0.80 |
| final score (21) | 0.71 | 0.90 | 1.00 | 0.95 | 0.48 | 0.90 |
| total goals (22) | **0.18** | 0.73 | 0.95 | 0.77 | **0.00** | 1.00 |
| Golden Boot 1982+ (11) | 0.36 | 0.91 | 1.00 | 0.91 | 0.45 | 1.00 |
| top scorer pre-1982 (10) | 0.50 | 0.70 | 1.00 | 0.70 | 0.30 | 1.00 |
| Golden Ball (4) | 0.25 | 1.00 | 1.00 | 1.00 | 0.50 | 1.00 |
| Golden Glove (3) | 0.67 | 0.67 | 0.67 | 0.67 | 0.67 | 1.00 |

- **The corpus gain is concentrated in statistics and awards.** Total goals rise from 0.18 to 0.73, and Golden
  Boot from 0.36 to 0.91.
- **This happens even though both corpora state these facts.**
  - v1 states a tournament's goal total mostly in one sentence of its goal-scorer section ("In total, 89 goals
    were scored by 54 players …"; 19 of 22 tournaments). That sentence sits in a long list of scorer names.
  - v1.1 adds the infobox line "Goals scored: N" and a `<title> — <section>` header on every chunk.
- **Champion and host questions are near the ceiling everywhere.**

## Stratum `v1.1-only` (13 single facts, descriptive)

Only v1.1 states these facts.

- **On v1:** every configuration answers 3 of the 13 (0.23); none of them has a supporting chunk in its evidence.
- **On v1.1:** accuracy is 0.85 (V1 k5), 1.00 (V1 k10) and 0.92 (V2).

This is the corpus's coverage gain, separate from the paired comparison above.

## Evidence and answers (RQ4)

The table below is pooled over runs and covers stratum `both`. It shows what the generator does depending on
whether the evidence contains every needed fact.

| Configuration | Correct, all facts in evidence | Answers when a fact is missing: abstained | … correct anyway |
|---|---:|---:|---:|
| V1 k5 @v1 | 1.00 | 0.79 | 0.21 |
| V1 k5 @v1.1 | 1.00 | 0.77 | 0.22 |
| V2 @v1.1 | 1.00 | 0.59 | 0.41 |
| BM25 k5 @v1.1 | 0.98 | 0.90 | 0.09 |

- **When the evidence has every needed fact, the answer is right in 98–100% of cases.** Errors are almost entirely
  retrieval misses, and the generator then mostly abstains.
- **Over all 30 runs, only 11 answers are wrong or partial; everything else is correct or abstained.**
- **Some answers are correct without gold evidence (9–41%).** Two explanations are likely:
  - another retrieved chunk states the fact without meeting the strict quote rule;
  - the model knows the fact.
  The share is highest for V2 on composites, where one sub-question can retrieve a fact that the gold groups do
  not credit.

## Grader audit (pre-registered sample)

- **Pre-registered sample:** 60 graded answers from the step 3 runs (seed 2026). The manual label equals the
  grader label in **60/60** cases (Wilson 95% CI 0.94–1.00). The sample contains 49 correct and 11 abstained
  answers.
- **Supplementary sample (exploratory):** 5 non-abstained answers that were not graded correct. These are all
  the partial answers the step 3 runs produced. All 5 agree with the grader.
- **Labelling:** Claude drafted the labels; Member B reviewed all 65 on 2026-11-26 and changed none
  (`benchmark/annotations/synthetic_grader_audit.json`, `review_status: reviewed`). Boundary cases B accepted as
  correct: the 1998 goalkeeping award named by its old title ("Yashin Award"); Brazil "beaten in the deciding
  match" of the 1950 final-round group; a correct 1930 top-scorer answer with one loosely cited extra sentence; a
  correct 1962 final score given without a citation (the grader scores the answer only, not citations).
- **Full scan of non-correct answers (exploratory):** over all 30 runs there are 11 answers that are neither
  correct nor abstained. Two of them (BM25, 1994 final) say the final was "goalless" without writing 0–0, and are
  **false negatives** of the grader. Three answer "Germany" for the 1974 host; they are graded incorrect by the
  pre-registered `exclude` rule, which requires "West Germany".
- **Grader version:** unchanged, as pre-registered.
- **Remaining limitation:** a hedged answer that also names a wrong entity would still be graded correct. No such
  case appeared in the audit, but the audit cannot rule it out.

## Caveats

- **Template questions are uniform and easy to parse.** Accuracy here is higher than on the hand-written V2
  questions. Compare effects, not levels.
- **Composites are only conjunctions of two facts.** There are no comparison or aggregation questions, so the
  composite results do not show reasoning over evidence.
- **Content and chunking change together** between v1 and v1.1; there is no chunking-only ablation.
- **One model and one prompt** were used for every run.
- **Exp 1 and Exp 2 ran on corpus v1.1 only.**
- **Cost tracking:** for 2026-11-25, the DeepSeek dashboard billed about 17% more than our logs compute from
  the prices in `configs/rag_v1.yaml`. Those prices may be out of date.
- **Failed runs** (API balance, concurrency limit, laptop sleep) are listed in `report.md` and kept in
  `outputs/predictions/_failed_synthetic/`.
