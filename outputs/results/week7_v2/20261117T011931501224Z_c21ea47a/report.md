# V2 evaluation (week7-v2-001)

Benchmark `benchmark/v2/questions.json` (20 questions); shared settings: retriever=hybrid, model_name=deepseek-v4-flash, temperature=0.0, prompt_version=rag-v1-001.
Retrieval columns score the evidence passed to the generator; @k columns read the same ranking (V2: merged order). Answer labels come from the claim-level citation annotations.

## Overall

| Run | Pipeline | k | Evidence | Gold passage cov. | All gold passages | All gold docs | All gold passages@5 | Correct | Partial | Incorrect | Abstained | EM | Token F1 | Cit-P | Cit-R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| v1_k5 | v1 | 5 | 5.0 | 0.43 | 0.25 | 0.55 | 0.25 | 10/20 | 0 | 0 | 10 | 0.00 | 0.27 | 0.91 | 0.90 |
| v1_k10 | v1 | 10 | 10.0 | 0.50 | 0.35 | 0.65 | 0.25 | 12/20 | 0 | 1 | 7 | 0.00 | 0.30 | 0.91 | 0.97 |
| v2 | v2 | 5 | 9.8 | 0.52 | 0.30 | 0.70 | 0.30 | 11/20 | 0 | 1 | 8 | 0.00 | 0.26 | 0.93 | 0.93 |

## By question type

Correct answers / all-gold-passage evidence rate.

| Group | n | v1_k5 | v1_k10 | v2 |
|---|---:|---|---|---|
| aggregation | 5 | 0/5 · 0.00 | 1/5 · 0.00 | 1/5 · 0.00 |
| comparison | 5 | 1/5 · 0.20 | 1/5 · 0.20 | 1/5 · 0.20 |
| multi_document | 5 | 4/5 · 0.40 | 5/5 · 0.60 | 4/5 · 0.40 |
| multi_hop | 5 | 5/5 · 0.40 | 5/5 · 0.60 | 5/5 · 0.60 |

## By hop count

Correct answers / all-gold-passage evidence rate.

| Group | n | v1_k5 | v1_k10 | v2 |
|---|---:|---|---|---|
| 1 | 15 | 5/15 · 0.20 | 7/15 · 0.27 | 6/15 · 0.20 |
| 2 | 5 | 5/5 · 0.40 | 5/5 · 0.60 | 5/5 · 0.60 |

## Outcome categories

| Category | v1_k5 | v1_k10 | v2 | Meaning |
|---|---:|---:|---:|---|
| success | 8 | 11 | 9 | Answer correct and every claim fully supported by its citations. |
| citation_error | 2 | 1 | 2 | Answer correct, but a claim is uncited or only partly supported. |
| retrieval_miss_abstained | 10 | 7 | 8 | Some gold passage missing from the evidence; the model abstained. |
| retrieval_miss_incorrect | 0 | 1 | 1 | Some gold passage missing; the answer is wrong. |

## Root causes of non-success examples

Labels: `benchmark/annotations/v2_error_analysis.json` (reviewed); 32 labelled, 0 unlabelled.

| Root cause | v1_k5 | v1_k10 | v2 | Total |
|---|---:|---:|---:|---:|
| R-YEAR-DRIFT | 5 | 5 | 2 | 12 |
| C-PARTIAL-SUPPORT | 2 | 1 | 2 | 5 |
| R-SAME-DOC | 1 | 1 | 2 | 4 |
| R-CONTEXTLESS-CHUNK | 1 | 1 | 2 | 4 |
| R-ENTITY-COVERAGE | 2 | 1 | 0 | 3 |
| R-CUTOFF | 1 | 0 | 1 | 2 |
| D-UNDER-DECOMPOSED | 0 | 0 | 2 | 2 |

## Decomposition (v2)

Status {'success': 20}; sub-questions per question {1: 3, 2: 14, 3: 2, 4: 1}; duplicates removed per question 5.5; evidence size min 6, max 15.
