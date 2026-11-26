# RAG on corpus v1.1 vs v1 (local experiment)

**Status: reviewed.** All answer labels, both the new v1.1 labels in `benchmark/annotations/v1_1_answer_labels.json`
and the reused Weeks 6–7 labels, were drafted by Claude and reviewed by Member B on 2026-11-17, with no label
changed.

Only the corpus differs between the two sides. Everything else is the same:

- benchmarks (V1: 30 questions, V2: 20 questions);
- hybrid retriever (RRF);
- deepseek-v4-flash at temperature 0.0;
- prompt `rag-v1-001`;
- pipelines.

Each configuration was run 3 times, and values are mean (min–max). Retrieval is scored against the same fact-level
gold resolved for each corpus (`benchmark/annotations/gold_evidence/`, `benchmark/resolved/<corpus>/`).

Commands:

- `python -m scripts.evaluate_v2 --config configs/eval_corpus_v1_1.yaml --repeats` (benchmark V2)
- `python -m scripts.evaluate_v2 --config configs/eval_corpus_v1_1_v1bench.yaml --repeats` (benchmark V1)

Full tables are in `benchmark_v2/repeats.md` and `benchmark_v1/repeats.md`.

## Benchmark V1 (single-fact questions, RAG V1, k = 5)

| | v1 | v1.1 |
|---|---:|---:|
| Correct (of 30) | 23.0 (23–23) | **28.0 (28–28)** |
| Abstained | 6.0 | **1.0** |
| Incorrect or partial | 1.0 | 1.0 |
| Evidence has the needed fact (Recall@5) | 0.77 | **0.93** |

- **Gained (correct in 3/3 runs on v1.1, 0/3 on v1):**
  - final scores 1970 and 1998, from the final's match line;
  - Golden Boot 1970, Golden Glove 2010 and Golden Ball 2022, from labelled award lines;
  - the only undefeated team in 2010.
- **Lost:** v1_020 (result of the 2022 final). The retriever returns the third-place match chunk instead of the
  final's.
- **Unchanged failure:** v1_011 (1930 final venue) remains partial. The answer gives the city but not the stadium.

## Benchmark V2 (compositional questions)

| | V1 k5 @v1 | V1 k5 @v1.1 | V1 k10 @v1 | V1 k10 @v1.1 | V2 @v1 | V2 @v1.1 |
|---|---:|---:|---:|---:|---:|---:|
| Correct (of 20) | 9.7 | 10.0 | 11.3 | **14.0** | 11.3 | **14.7** |
| Abstained | 9.7 | 9.0 | 7.7 | 5.3 | 8.0 | 5.0 |
| Needed facts in evidence | 0.61 | 0.68 | 0.72 | 0.78 | 0.70 | **0.86** |
| Questions with all facts in evidence | 0.40 | 0.45 | 0.60 | 0.60 | 0.52 | **0.68** |

Correct answers by type (mean of 3 runs):

| Type (5 each) | V1 k5 @v1 | V1 k5 @v1.1 | V1 k10 @v1 | V1 k10 @v1.1 | V2 @v1 | V2 @v1.1 |
|---|---:|---:|---:|---:|---:|---:|
| multi_document | 3.7 | 5.0 | 4.3 | 5.0 | 4.0 | 5.0 |
| comparison | 1.0 | 1.0 | 1.0 | 2.0 | 1.0 | **3.0** |
| multi_hop | 5.0 | 4.0 | 5.0 | 5.0 | 5.0 | 5.0 |
| aggregation | 0.0 | 0.0 | 1.0 | 2.0 | 1.3 | 1.7 |

## Findings

1. **The corpus change helps more than the pipeline change.**
   - V2 gains +3.4 correct answers on v1.1, and V1 k10 gains +2.7. Week 7 found no difference between V2 and V1 k10
     on corpus v1.
   - On v1.1, V2 (14.7) is slightly ahead of V1 k10 (14.0). It is ahead on comparison questions (3.0 vs 2.0) because
     each sub-question retrieves the final's match line for its year.
   - The difference between V2 and V1 k10 is still under one question on 20 questions.
2. **Five passages are not enough on v1.1 for compositional questions.** V1 k5 does not improve (9.7 → 10.0). The
   chunks are denser, so 5 of them cover fewer tournaments.
3. **Gains come from the structured lines.**
   - Score questions use the final's match line, which has a winner clause.
   - Award questions use labelled award tables.
   - Question v2_005 (Golden Ball 2018/2022) is now right in every configuration.
   - v2_007 and v2_009 (final margins and goal totals) are now right with V2.
4. **New errors appear.**
   - **Ranking within the right article** (`R-SAME-DOC`):
     - v1_020 retrieves the third-place match instead of the final.
     - v2_016 retrieves "Host selection" (bidding) chunks for "Who hosted …?". It drops from 3/3 to 0/3 with V2.
       The section header adds weight to words like "Host".
     - v2_012 with V1 k5 loses the sentence stating Brazil won.
   - **Ambiguous question v2_018.** "Goals scored in the … World Cup finals" can mean the final tournaments. Two
     answers on v1.1 added the tournaments' goal totals (95 + 171 + 145 = 411), because v1.1 makes the infobox line
     "Goals scored: N" easy to retrieve. The question should be reworded ("final matches") in the next benchmark
     revision.
5. **Comparison and aggregation remain the weakest types.** v2_006, v2_010, v2_017 and v2_018 fail everywhere.
   - In v2_006 and v2_018 the final's match line ranks just below the cutoff.
   - v2_010 needs the 1982 infobox line.
   - v2_017 asks about penalty shoot-outs across five finals.
6. **Run-to-run variation is small.** Retrieval is deterministic, and at most one question per configuration flips
   between runs.

## Caveats

- **Labels:** of 330 labels, 73 are abstentions, 23 reuse earlier labels for identical answer text, and 234 were
  judged new. All were reviewed with no change.
- **Citation quality on v1.1 is not measured.** Only answer correctness is labelled, not claim-level citations.
- **Provenance.** The v1.1 runs were made from commit `8761750` with the uncommitted corpus code. The RAG pipeline
  code is unchanged since that commit; the corpus is identified by `corpus_sha256` in each manifest.
- **Small samples.** n = 30 and n = 20. The direction is consistent across runs and configurations, but effect sizes
  are approximate.
