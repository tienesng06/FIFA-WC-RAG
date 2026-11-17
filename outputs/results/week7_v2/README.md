# Week 7: V2 evaluation (V1 vs V2 on benchmark V2)

**Status: reviewed.** All answer, citation and root-cause labels were drafted by Claude and reviewed by Member B
(2026-11-17), with no changes. Metrics: `20261117T011931501224Z_c21ea47a/`. To regenerate, run
`python -m scripts.evaluate_v2` (config: `configs/eval_v2.yaml`).
For the run-to-run variation over three repeats per configuration, run
`python -m scripts.evaluate_v2 --repeats` (output: `repeats/`).
Metric version: `week7-v2-001`.

## Frozen inputs

| Label | Run | Pipeline | Evidence passed to the generator |
|---|---|---|---|
| v1_k5 | `20261115-115313_v1-on-v2_hybrid_k5` | V1 | top-5 |
| v1_k10 | `20261115-115417_v1-on-v2_hybrid_k10` | V1 | top-10 (passage-budget control) |
| v2 | `20261117-075731_v2-on-v2_hybrid_k5` | V2 | top-5 per query (original + sub-questions), merged and deduplicated, no cap (6–15 passages, mean 9.8) |

All three runs use benchmark V2 (20 questions, 5 per type), corpus v1, the hybrid retriever (RRF, rrf_k=60,
candidate_k=50), deepseek-v4-flash at temperature 0.0, and prompt `rag-v1-001`.

- The scorer refuses to run if any of these settings differ. Only `pipeline` and `top_k` may vary.
- The V1 runs were made at `5a50bba` and the V2 run at `89a092e`. The code difference between them is the
  decomposer prompt fix, which V1 never calls.

## Main comparison

V1-on-V1 is the reviewed Hybrid run on benchmark V1 (30 questions).

| Pipeline | Benchmark | Evidence | Recall@5 (any) | All-support passages | All-support docs | Correct | Abstained | EM | Token F1 | Cit-P | Cit-R |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| V1 (k=5) | V1 | 5 | 0.77 | 0.50 @5 | 0.90 @5 | 23/30 | 6 | 0.00 | 0.22 | 1.00 | 1.00 |
| V1 (k=5) | V2 | 5 | — | 0.25 | 0.55 | 10/20 | 10 | 0.00 | 0.27 | 0.91 | 0.90 |
| V1 (k=10) | V2 | 10 | — | 0.35 | 0.65 | 12/20 | 7 | 0.00 | 0.30 | 0.91 | 0.97 |
| V2 | V2 | 9.8 | — | 0.30 | 0.70 | 11/20 | 8 | 0.00 | 0.26 | 0.93 | 0.93 |

How to read the columns:

- **All-support:** every gold passage (or document) of the question is in the evidence.
- **Correct:** manual answer label, from the claim-level annotation.
- **Cit-P / Cit-R:** strict citation precision and recall (label 2). Lenient values are 0.94–1.00 for every V2-benchmark run.
- **EM:** exact match is 0 everywhere because answers are full sentences. Use the manual label instead.

Mean share of gold passages found: v1_k5 0.43, v1_k10 0.50, v2 0.52.

## By question type (correct answers · all-support passages)

| Type | n | v1_k5 | v1_k10 | v2 |
|---|---:|---|---|---|
| multi_document | 5 | 4 · 0.40 | 5 · 0.60 | 4 · 0.40 |
| comparison | 5 | 1 · 0.20 | 1 · 0.20 | 1 · 0.20 |
| multi_hop | 5 | 5 · 0.40 | 5 · 0.60 | 5 · 0.60 |
| aggregation | 5 | 0 · 0.00 | 1 · 0.00 | 1 · 0.00 |

**Hop count.** In benchmark V2, every 2-hop question is multi_hop and every 1-hop question has another type. The hop
table in `report.md` therefore repeats the type table: 2-hop answers are correct 5/5 in all runs, and 1-hop answers
5, 7 and 6 out of 15.

## Repeated runs (3 per configuration)

Each configuration was rerun twice more with identical settings. Only answer correctness is labelled for the
repeats; claim-level citations are labelled only for the frozen runs above. Values are mean (min–max).

| Metric | V1 k=5 | V1 k=10 | V2 |
|---|---|---|---|
| Correct (of 20) | 9.7 (9–10) | 11.3 (11–12) | 11.3 (11–12) |
| Abstained | 9.7 (9–10) | 7.7 (7–8) | 8.0 (7–9) |
| Mean share of gold passages found | 0.43 | 0.50 | 0.54 (0.52–0.56) |
| All gold passages in evidence | 0.25 | 0.35 | 0.32 (0.30–0.35) |
| Mean share of gold documents found | 0.68 | 0.83 | 0.84 (0.82–0.86) |
| Evidence passages | 5 | 10 | 10.2 (9.8–10.5) |

- V1 retrieval is deterministic. Only the generator varies: one question per V1 configuration flips between
  correct and not.
- V2 also varies in decomposition. The number of sub-questions changed across runs for v2_006, v2_014, v2_017 and
  v2_020; v2_020 got 1, 2 and 4 sub-questions and was answered only in the 4-sub-question run.
- Questions that differ in a stable way: V2 alone answers v2_016 (3/3) and v2_002 (3/3; V1 1–2/3). V1 k=10 alone
  answers v2_005 (3/3, the needed 2022 passage ranks 6–7) and v2_020 (3/3; V2 1/3).

## Findings

1. **Equal passage budget, no answer gain.** Over three runs, V2 and V1 with an equal passage budget (k=10) both
   average 11.3/20 correct, against 9.7 for V1 k=5. V2's gain over V1 k=5 comes from giving the generator more
   passages, not from decomposition itself. The two configurations win on different questions (see the
   repeated-runs section above).
2. **V2 has the best evidence coverage.** It found the highest mean share of gold passages (0.52 in the frozen run,
   0.54 over three runs).
   - Decomposition works where a question lists several tournaments. The V1 runs failed 3 times from
     `R-ENTITY-COVERAGE`; V2 failed 0 times from it.
   - Example: question v2_016 (four winners vs hosts) is answered only by V2.
3. **The main bottleneck is retrieval of final-match and statistics facts, not decomposition.**
   - Comparison and aggregation questions fail in every configuration. Even a dedicated sub-question such as
     "goals in the 1970 final" ranks other tournaments' final chunks first (`R-YEAR-DRIFT`: 12 of 32 failures).
   - The needed fact is sometimes in a chunk that never names its year: award lists, goal-scorer lists and match
     reports (`R-CONTEXTLESS-CHUNK`, 4 failures). For example, the 2010 Golden Glove list ranks 24th even for its
     own sub-question.
4. **The generator is safe.**
   - No over-abstention: every abstention lacked at least one needed fact.
   - There is one closed-world error, repeated in two runs: with the 2010 evidence missing, the model counted
     "two" Golden Glove winners instead of abstaining.
   - All five citation errors are partial support:
     - three, one per run, come from the same chunk boundary (2022 chunk_002 starts mid-sentence);
     - one cites a score to a passage that only implies it;
     - one cites a title to a chunk that does not state its year.
5. **Gold passages in benchmark V2 are too narrow.** Five correct, fully cited answers per run lack the "all gold"
   evidence.
   - The reason is that a tournament's overview chunk (chunk_001) states the same winner, host, venue or score as
     the listed final-match chunk.
   - V2 has no `acceptable_passages`, so all-support recall understates retrieval. A benchmark revision should
     add the alternatives.
6. **Results vary between runs even at temperature 0.**
   - Total correct varies by up to one question per configuration (repeated-runs section).
   - Decomposition is the least stable step: the same question can get 1, 2 or 4 sub-questions
     (`D-UNDER-DECOMPOSED` when it gets 1). A stricter decomposition prompt, or a check that each listed
     tournament has its own sub-question, would make V2 more reliable.
   - Differences of one question between configurations are not meaningful on 20 questions; report means over
     repeats.

## Root causes (32 non-success examples)

| Root cause | v1_k5 | v1_k10 | v2 |
|---|---:|---:|---:|
| R-YEAR-DRIFT | 5 | 5 | 2 |
| C-PARTIAL-SUPPORT | 2 | 1 | 2 |
| R-SAME-DOC | 1 | 1 | 2 |
| R-CONTEXTLESS-CHUNK | 1 | 1 | 2 |
| R-ENTITY-COVERAGE | 2 | 1 | 0 |
| R-CUTOFF | 1 | 0 | 1 |
| D-UNDER-DECOMPOSED | 0 | 0 | 2 |

Definitions are in `benchmark/annotations/v2_error_analysis.json` (`taxonomy`). Per-question ranks and notes are in its `items`.

## Implications for the remaining work

- **Corpus.** Add the tournament name and year to every chunk, and keep award and statistics tables. This
  targets `R-CONTEXTLESS-CHUNK`, `R-YEAR-DRIFT` and the chunk-boundary citation errors.
- **Benchmark.** Add `acceptable_passages` to V2 and add comparison and aggregation questions. With five questions
  per type, one question changes a type's score by 20 points.
- **Experiments.** Keep three runs per configuration and report means. The k ablation (Week 8) can reuse
  `configs/eval_v2.yaml` and `--repeats`.

## Files

- `scripts/evaluate_v2.py`, `configs/eval_v2.yaml`: the scorer and its frozen inputs.
- `benchmark/annotations/citations/v2/*.json`: claim-level answer and citation labels (reviewed).
- `benchmark/annotations/v2_error_analysis.json`: root-cause labels for every non-success example (reviewed).
- `benchmark/annotations/v2_repeat_answer_labels.json`: answer labels for the six repeat runs (reviewed).
- `repeats/repeats.json`, `repeats/repeats.md`: the run-to-run variation summary.
- `<timestamp>/metrics.json`, `<timestamp>/report.md`: generated results.
