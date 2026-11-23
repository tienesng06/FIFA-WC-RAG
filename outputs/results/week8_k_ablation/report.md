# Week 8 — Top-k Ablation

The script recomputes metrics from six saved Week 7 runs with reviewed answer labels. Each setting ran three times on the same 20 Benchmark V2 questions.

Both settings used RAG V1, corpus v1, Hybrid RRF (rrf_k=60, candidate_k=50), DeepSeek V4 Flash at temperature 0.0, and the rag-v1-001 prompt. The experiment varied top_k, the number of passages supplied to the model.

## Results

| Metric | k=5 | k=10 |
|---|---:|---:|
| Correct answers | 29/60 | 34/60 |
| Answer accuracy | 48.3% | 56.7% |
| Mean correct answers per run | 9.67 | 11.33 |
| Abstentions | 29 | 23 |
| Other answer labels | 2 | 3 |
| Questions with all required evidence | 25% | 35% |

From k=5 to k=10, answer accuracy changed by +8.33 percentage points and full evidence coverage by +10.00 percentage points.

## Questions with a different number of correct runs

| Question | Correct runs at k=5 | Correct runs at k=10 |
|---|---:|---:|
| v2_002 | 2 | 1 |
| v2_005 | 0 | 3 |
| v2_020 | 0 | 3 |

For v2_005, the required 2022 World Cup passage ranked sixth or seventh, so it was included at k=10. The cause of the decline on v2_002 remains unverified. [Week 7 analysis](../week7_v2/README.md)

The findings apply to these 20 questions and the two settings tested. The run IDs and benchmark hash are recorded in metrics.json.

[Week 7 run data](../week7_v2/repeats/repeats.json) · [Evaluation configuration](../../../configs/eval_v2.yaml)
