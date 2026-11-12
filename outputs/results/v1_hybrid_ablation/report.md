# V1 citation metrics and error analysis

Benchmark: `benchmark/v1/questions.json` (v1-r2), relevance = `acceptable_passages`.
Citation annotation review status: bm25 = `reviewed`, dense = `reviewed`, hybrid = `reviewed`.

## Citation quality

Strict counts a (claim, citation) pair only when labelled 2 (fully supports); lenient also counts 1. Abstentions have no claims and are excluded.

| retriever | run_id | n_items_with_claims | n_claims | n_pairs | uncited_claims | precision_strict | recall_strict | precision_lenient | recall_lenient |
|---|---|---|---|---|---|---|---|---|---|
| bm25 | 20261030-194900_v1_bm25_k5 | 22 | 32 | 32 | 1 | 1.00 | 0.97 | 1.00 | 0.97 |
| dense | 20261030-194956_v1_dense_k5 | 24 | 34 | 36 | 0 | 0.97 | 1.00 | 1.00 | 1.00 |
| hybrid | 20261107-155839_v1_hybrid_k5 | 24 | 38 | 40 | 0 | 1.00 | 1.00 | 1.00 | 1.00 |

## Retrieval × answer × citation

| retrieval | answer | citation | bm25 | dense | hybrid | total | interpretation |
|---|---|---|---|---|---|---|---|
| hit | correct | fully_supported | 20 | 22 | 23 | 65 | Grounded success |
| miss | abstained | no_claims | 8 | 6 | 6 | 20 | Retrieval miss handled safely |
| miss | partial | fully_supported | 1 | 1 | 1 | 3 | Retrieval miss; faithful but incomplete answer |
| hit | correct | partially_supported | 0 | 1 | 0 | 1 | Correct; citation weaker than claim |
| hit | correct | uncited | 1 | 0 | 0 | 1 | Correct; citation missing |

## Outcome categories

| category | bm25 | dense | hybrid | description |
|---|---|---|---|---|
| success | 20 | 22 | 23 | Evidence retrieved, answer correct, every claim fully cited. |
| citation_error | 1 | 1 | 0 | Answer correct but a claim is uncited or only partly supported. |
| retrieval_failure_abstained | 8 | 6 | 6 | No acceptable passage retrieved; model correctly abstained. |
| retrieval_failure_partial_answer | 1 | 1 | 1 | No acceptable passage retrieved; model answered only part of the question. |

## Per question type

| question_type | retriever | n | retrieval_hit | correct | abstained | fully_cited | success |
|---|---|---|---|---|---|---|---|
| award | bm25 | 5 | 0.20 | 0.20 | 0.80 | 0.20 | 0.20 |
| award | dense | 5 | 1.00 | 1.00 | 0.00 | 1.00 | 1.00 |
| award | hybrid | 5 | 0.40 | 0.40 | 0.60 | 0.40 | 0.40 |
| champion | bm25 | 5 | 1.00 | 1.00 | 0.00 | 1.00 | 1.00 |
| champion | dense | 5 | 0.80 | 0.80 | 0.20 | 0.80 | 0.80 |
| champion | hybrid | 5 | 1.00 | 1.00 | 0.00 | 1.00 | 1.00 |
| host | bm25 | 5 | 1.00 | 1.00 | 0.00 | 1.00 | 1.00 |
| host | dense | 5 | 1.00 | 1.00 | 0.00 | 1.00 | 1.00 |
| host | hybrid | 5 | 1.00 | 1.00 | 0.00 | 1.00 | 1.00 |
| score | bm25 | 5 | 0.40 | 0.40 | 0.60 | 0.40 | 0.40 |
| score | dense | 5 | 0.40 | 0.40 | 0.60 | 0.40 | 0.40 |
| score | hybrid | 5 | 0.60 | 0.60 | 0.40 | 0.60 | 0.60 |
| statistic | bm25 | 5 | 0.80 | 0.80 | 0.20 | 0.60 | 0.60 |
| statistic | dense | 5 | 0.60 | 0.60 | 0.40 | 0.60 | 0.60 |
| statistic | hybrid | 5 | 0.80 | 0.80 | 0.20 | 0.80 | 0.80 |
| venue | bm25 | 5 | 0.80 | 0.80 | 0.00 | 1.00 | 0.80 |
| venue | dense | 5 | 0.80 | 0.80 | 0.00 | 0.80 | 0.60 |
| venue | hybrid | 5 | 0.80 | 0.80 | 0.00 | 1.00 | 0.80 |

## Root causes of failures

| root_cause | bm25 | dense | hybrid | definition |
|---|---|---|---|---|
| R-YEAR-DRIFT | 7 | 4 | 5 | Retrieval: passages about other tournaments outrank the asked tournament; the year constraint is under-weighted (generic terms such as 'final', 'score', 'Golden Boot' dominate). |
| R-SAME-DOC | 1 | 0 | 0 | Retrieval: the asked tournament's document is retrieved, but not the chunk that states the answer. |
| R-CUTOFF | 0 | 2 | 1 | Retrieval: an acceptable passage is ranked just below the cutoff (rank 6-10 at k=5); a larger k would recover it. |
| R-INSUFFICIENT-EVIDENCE | 1 | 1 | 1 | Retrieval: the closest retrieved chunk only implies part of the answer; no acceptable passage is near the top. |
| C-MISSING-INLINE | 1 | 0 | 0 | Citation: a claim has no inline [chunk_id] marker (the JSON citations field alone does not count). |
| C-PARTIAL-SUPPORT | 0 | 1 | 0 | Citation: a cited passage supports only part of the claim it is attached to. |

## Failure records

| retriever | question_id | type | category | root_cause | rank@k | rank@100 | notes |
|---|---|---|---|---|---|---|---|
| bm25 | v1_011 | venue | retrieval_failure_partial_answer | R-INSUFFICIENT-EVIDENCE | — | — | 1930 chunk_001 (rank 5) says all matches were in Montevideo, most at Estadio Centenario, but not where the final was; no acceptable passage in BM25 top-100. Model answered the city only (partial, faithfully cited). |
| bm25 | v1_016 | score | retrieval_failure_abstained | R-YEAR-DRIFT | — | 8 | Top-5 are 2022/1950/1994 final chunks; 1966 chunk_001 at rank 8. Model abstained. |
| bm25 | v1_017 | score | retrieval_failure_abstained | R-YEAR-DRIFT | — | 13 | Top-5 are 1958/1950/1994 chunks. Model abstained. |
| bm25 | v1_019 | score | retrieval_failure_abstained | R-YEAR-DRIFT | — | 10 | Top-5 are 1994/2022/1950/1974/1966 final chunks. Model abstained. |
| bm25 | v1_021 | award | retrieval_failure_abstained | R-YEAR-DRIFT | — | 7 | 'Golden Boot' matches 2018/2022/2010 award chunks first. Model abstained. |
| bm25 | v1_022 | award | retrieval_failure_abstained | R-YEAR-DRIFT | — | 31 | Award-term dominance: 2018/2022 award chunks lead; the 1970 award list is a short chunk with no year token. Model abstained. |
| bm25 | v1_023 | award | retrieval_failure_abstained | R-YEAR-DRIFT | — | 63 | Same award-term dominance; 2010 award list chunk ranked 63. Model abstained. |
| bm25 | v1_025 | award | retrieval_failure_abstained | R-YEAR-DRIFT | — | 19 | 2018 Golden Ball chunk ranked first for a 2022 question. Model abstained. |
| bm25 | v1_028 | statistic | retrieval_failure_abstained | R-SAME-DOC | — | 9 | Top-3 are 2022 chunks without the goal total; 2022 chunk_038/002 below k. Model abstained. |
| bm25 | v1_030 | statistic | citation_error | C-MISSING-INLINE | 1 | 1 | Retrieval and answer correct; answer text has no inline marker, only the JSON citations field. RAGPipelineV1 accepts this, so it is a pipeline-validation gap too. |
| dense | v1_003 | champion | retrieval_failure_abstained | R-CUTOFF | — | 6 | Top-1 is a 1974 chunk; 1998 chunk_001 at rank 6. Model abstained. |
| dense | v1_011 | venue | retrieval_failure_partial_answer | R-INSUFFICIENT-EVIDENCE | — | 46 | Retrieves 1930 chunks 001/002/009 but not one naming the final's venue. Model hedged: mentions Estadio Centenario but declines to name the final's venue. |
| dense | v1_014 | venue | citation_error | C-PARTIAL-SUPPORT | 1 | 1 | Claim names International Stadium in Yokohama; second citation (2002 chunk_015) only says Yokohama hosted the final. First citation fully supports, so recall is unaffected. |
| dense | v1_017 | score | retrieval_failure_abstained | R-YEAR-DRIFT | — | 34 | 'Score in the final' embeds close to other finals (1986, 1974, 1978, 1990, 2022). Model abstained. |
| dense | v1_018 | score | retrieval_failure_abstained | R-YEAR-DRIFT | — | 34 | Top-5 are 2022/2006/2002/1986 final chunks. Model abstained. |
| dense | v1_020 | score | retrieval_failure_abstained | R-YEAR-DRIFT | — | 13 | Top-5 are 2006/2026/2022(chunk_035)/1938/1986; 2022 chunk_035 does not state the result. Model abstained. |
| dense | v1_027 | statistic | retrieval_failure_abstained | R-YEAR-DRIFT | — | 53 | Top-1 is a 2014 chunk; 2010 chunk_005 (rank 2) lacks the fact. Model abstained. |
| dense | v1_030 | statistic | retrieval_failure_abstained | R-CUTOFF | — | 10 | Statistic phrased differently from the passage ('smallest crowd'); acceptable chunk at rank 10. Model abstained. |
| hybrid | v1_011 | venue | retrieval_failure_partial_answer | R-INSUFFICIENT-EVIDENCE | — | 81 | Top-5 has 1930 chunks 001/002/009 but none states the final's venue; acceptable chunk_017 at fused rank 81. Same answer text as BM25 (city only, partial, faithfully cited). |
| hybrid | v1_017 | score | retrieval_failure_abstained | R-YEAR-DRIFT | — | 12 | Neither retriever has an acceptable passage in its top-5; fused top-5 is 1986/1974/1970 chunk_002/1974/1966 final chunks. Model abstained. |
| hybrid | v1_018 | score | retrieval_failure_abstained | R-YEAR-DRIFT | — | 20 | Fusion loss: BM25 alone had 1998 chunk_001 at rank 5 (BM25 run correct), Dense lacks it in top-50; final chunks of 1974/1986/1966/1958/2010 appear in both lists and outrank it. Model abstained. |
| hybrid | v1_022 | award | retrieval_failure_abstained | R-YEAR-DRIFT | — | 25 | Fusion loss: Dense alone had the 1970 award chunk at rank 5 (Dense run correct); 2018/2022/2006/1994/2002 award chunks appear in both lists. Model abstained. |
| hybrid | v1_023 | award | retrieval_failure_abstained | R-YEAR-DRIFT | — | 18 | Fusion loss: Dense alone had 2010 chunk_028 at rank 2 (Dense run correct); BM25 lacks it in top-50, while 2018/2022/2002 award chunks score in both lists. Model abstained. |
| hybrid | v1_025 | award | retrieval_failure_abstained | R-CUTOFF | — | 6 | Acceptable 2022 chunk_002 at fused rank 6 (Dense rank 4); 2022 chunk_040 at rank 2 only lists award names. Model abstained. |
| hybrid | v1_027 | statistic | retrieval_failure_abstained | R-YEAR-DRIFT | — | 14 | Fusion loss: BM25 alone had 2010 chunk_002 at rank 1 (BM25 run correct), Dense lacks it in top-50; 2014/1954/1998 chunks appear in both lists. 2010 chunk_005 (rank 4) lacks the fact. Model abstained. |

## At-risk successes

| run_id | question_id | root_cause | notes |
|---|---|---|---|
| 20261030-194900_v1_bm25_k5 | v1_005 | X-CROSS-DOC | Correct, cited to 2026 chunk_001 ('having won its third World Cup in 2022'), not the 2022 article. |
| 20261030-194900_v1_bm25_k5 | v1_010 | X-CROSS-DOC | Correct, cited to the 2002 article's hosting section, which mentions Qatar 2022 in passing. |
| 20261030-194956_v1_dense_k5 | v1_004 | X-CROSS-DOC | Correct, cited to the 2014 article ('Spain in 2010'). |
| 20261030-194900_v1_bm25_k5 | v1_018 | X-LOW-RANK | Only acceptable passage at rank 5; same question fails for Dense (rank 34). |
| 20261030-194956_v1_dense_k5 | v1_022 | X-LOW-RANK | Award list chunk at rank 5; same question fails for BM25 (rank 31). |
