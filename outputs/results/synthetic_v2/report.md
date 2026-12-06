# Synthetic benchmark results

Grader `auto-grade-1`; benchmark sha256 `4fe5c27a8b38…`; scored 2026-12-06T13:24:19Z. Accuracy = mean over runs (min–max); majority = correct in more than half of the runs, with a Wilson 95% interval.

## single/both

| Configuration | runs | n | accuracy | majority (95% CI) | abstained | partial | facts in evidence | all facts | passages |
|---|---:|---:|---|---|---:|---:|---:|---:|---:|
| V1 k5 | 3 | 135 | 0.89 (0.89–0.89) | 0.89 (0.82–0.93) | 0.11 | 0.00 | 0.84 | 0.84 | 5.00 |
| V1 k10 | 3 | 135 | 0.97 (0.97–0.97) | 0.97 (0.93–0.99) | 0.03 | 0.00 | 0.96 | 0.96 | 10.00 |
| V2 | 3 | 135 | 0.92 (0.92–0.93) | 0.93 (0.87–0.96) | 0.08 | 0.00 | 0.87 | 0.87 | 6.01 |
| V1 BM25 k5 | 3 | 135 | 0.45 (0.45–0.45) | 0.45 (0.37–0.54) | 0.54 | 0.00 | 0.40 | 0.40 | 5.00 |
| V1 Dense k5 | 3 | 135 | 0.89 (0.89–0.90) | 0.90 (0.83–0.94) | 0.11 | 0.00 | 0.87 | 0.87 | 5.00 |

## single/v1.1-only

| Configuration | runs | n | accuracy | majority (95% CI) | abstained | partial | facts in evidence | all facts | passages |
|---|---:|---:|---|---|---:|---:|---:|---:|---:|
| V1 k5 | 3 | 13 | 0.85 (0.85–0.85) | 0.85 (0.58–0.96) | 0.15 | 0.00 | 0.77 | 0.77 | 5.00 |
| V1 k10 | 3 | 13 | 1.00 (1.00–1.00) | 1.00 (0.77–1.00) | 0.00 | 0.00 | 0.92 | 0.92 | 10.00 |
| V2 | 3 | 13 | 0.90 (0.85–0.92) | 0.92 (0.67–0.99) | 0.10 | 0.00 | 0.87 | 0.87 | 5.77 |
| V1 BM25 k5 | 3 | 13 | 0.54 (0.54–0.54) | 0.54 (0.29–0.77) | 0.46 | 0.00 | 0.38 | 0.38 | 5.00 |
| V1 Dense k5 | 3 | 13 | 0.77 (0.77–0.77) | 0.77 (0.50–0.92) | 0.23 | 0.00 | 0.69 | 0.69 | 5.00 |

## composite/both

| Configuration | runs | n | accuracy | majority (95% CI) | abstained | partial | facts in evidence | all facts | passages |
|---|---:|---:|---|---|---:|---:|---:|---:|---:|
| V1 k5 | 3 | 262 | 0.46 (0.46–0.46) | 0.46 (0.40–0.52) | 0.53 | 0.01 | 0.63 | 0.42 | 5.00 |
| V1 k10 | 3 | 262 | 0.66 (0.66–0.67) | 0.66 (0.60–0.72) | 0.33 | 0.00 | 0.75 | 0.59 | 10.00 |
| V2 | 3 | 262 | 0.76 (0.76–0.77) | 0.76 (0.70–0.80) | 0.24 | 0.00 | 0.83 | 0.70 | 11.31 |
| V1 BM25 k5 | 3 | 262 | 0.18 (0.17–0.18) | 0.18 (0.14–0.23) | 0.81 | 0.02 | 0.32 | 0.13 | 5.00 |
| V1 Dense k5 | 3 | 262 | 0.49 (0.48–0.50) | 0.49 (0.43–0.55) | 0.50 | 0.01 | 0.63 | 0.45 | 5.00 |

## composite/v1.1-only

| Configuration | runs | n | accuracy | majority (95% CI) | abstained | partial | facts in evidence | all facts | passages |
|---|---:|---:|---|---|---:|---:|---:|---:|---:|
| V1 k5 | 3 | 38 | 0.18 (0.18–0.18) | 0.18 (0.09–0.33) | 0.80 | 0.02 | 0.40 | 0.11 | 5.00 |
| V1 k10 | 3 | 38 | 0.43 (0.42–0.45) | 0.42 (0.28–0.58) | 0.57 | 0.00 | 0.55 | 0.29 | 10.00 |
| V2 | 3 | 38 | 0.60 (0.58–0.61) | 0.61 (0.45–0.74) | 0.40 | 0.00 | 0.76 | 0.56 | 10.51 |
| V1 BM25 k5 | 3 | 38 | 0.08 (0.08–0.08) | 0.08 (0.03–0.21) | 0.91 | 0.01 | 0.27 | 0.05 | 5.00 |
| V1 Dense k5 | 3 | 38 | 0.30 (0.29–0.32) | 0.29 (0.17–0.45) | 0.70 | 0.00 | 0.54 | 0.26 | 5.00 |

## multi_document/both

| Configuration | runs | n | accuracy | majority (95% CI) | abstained | partial | facts in evidence | all facts | passages |
|---|---:|---:|---|---|---:|---:|---:|---:|---:|
| V1 k5 | 3 | 84 | 0.37 (0.36–0.37) | 0.37 (0.27–0.48) | 0.62 | 0.01 | 0.58 | 0.31 | 5.00 |
| V1 k10 | 3 | 84 | 0.69 (0.69–0.69) | 0.69 (0.59–0.78) | 0.30 | 0.01 | 0.76 | 0.56 | 10.00 |
| V2 | 3 | 84 | 0.87 (0.83–0.89) | 0.87 (0.78–0.93) | 0.13 | 0.00 | 0.87 | 0.78 | 11.33 |
| V1 BM25 k5 | 3 | 84 | 0.20 (0.20–0.20) | 0.20 (0.13–0.30) | 0.79 | 0.00 | 0.35 | 0.18 | 5.00 |
| V1 Dense k5 | 3 | 84 | 0.42 (0.42–0.42) | 0.42 (0.32–0.52) | 0.58 | 0.00 | 0.63 | 0.36 | 5.00 |

## multi_document/v1.1-only

| Configuration | runs | n | accuracy | majority (95% CI) | abstained | partial | facts in evidence | all facts | passages |
|---|---:|---:|---|---|---:|---:|---:|---:|---:|
| V1 k5 | 3 | 16 | 0.12 (0.12–0.12) | 0.12 (0.03–0.36) | 0.85 | 0.02 | 0.50 | 0.12 | 5.00 |
| V1 k10 | 3 | 16 | 0.50 (0.50–0.50) | 0.50 (0.28–0.72) | 0.50 | 0.00 | 0.66 | 0.38 | 10.00 |
| V2 | 3 | 16 | 0.88 (0.88–0.88) | 0.88 (0.64–0.97) | 0.12 | 0.00 | 0.94 | 0.88 | 8.06 |
| V1 BM25 k5 | 3 | 16 | 0.19 (0.19–0.19) | 0.19 (0.07–0.43) | 0.79 | 0.02 | 0.41 | 0.12 | 5.00 |
| V1 Dense k5 | 3 | 16 | 0.50 (0.50–0.50) | 0.50 (0.28–0.72) | 0.50 | 0.00 | 0.72 | 0.50 | 5.00 |

## multi_fact/both

| Configuration | runs | n | accuracy | majority (95% CI) | abstained | partial | facts in evidence | all facts | passages |
|---|---:|---:|---|---|---:|---:|---:|---:|---:|
| V1 k5 | 3 | 92 | 0.86 (0.85–0.86) | 0.86 (0.77–0.92) | 0.13 | 0.02 | 0.88 | 0.82 | 5.00 |
| V1 k10 | 3 | 92 | 0.96 (0.96–0.96) | 0.96 (0.89–0.98) | 0.04 | 0.00 | 0.96 | 0.93 | 10.00 |
| V2 | 3 | 92 | 1.00 (1.00–1.00) | 1.00 (0.96–1.00) | 0.00 | 0.00 | 0.98 | 0.97 | 9.77 |
| V1 BM25 k5 | 3 | 92 | 0.31 (0.30–0.32) | 0.32 (0.23–0.42) | 0.64 | 0.05 | 0.41 | 0.22 | 5.00 |
| V1 Dense k5 | 3 | 92 | 0.91 (0.91–0.91) | 0.91 (0.84–0.96) | 0.08 | 0.01 | 0.93 | 0.91 | 5.00 |

## multi_fact/v1.1-only

| Configuration | runs | n | accuracy | majority (95% CI) | abstained | partial | facts in evidence | all facts | passages |
|---|---:|---:|---|---|---:|---:|---:|---:|---:|
| V1 k5 | 3 | 8 | 0.50 (0.50–0.50) | 0.50 (0.22–0.78) | 0.46 | 0.04 | 0.56 | 0.25 | 5.00 |
| V1 k10 | 3 | 8 | 0.88 (0.88–0.88) | 0.88 (0.53–0.98) | 0.12 | 0.00 | 0.75 | 0.50 | 10.00 |
| V2 | 3 | 8 | 1.00 (1.00–1.00) | 1.00 (0.68–1.00) | 0.00 | 0.00 | 0.94 | 0.88 | 10.12 |
| V1 BM25 k5 | 3 | 8 | 0.00 (0.00–0.00) | 0.00 (0.00–0.32) | 1.00 | 0.00 | 0.19 | 0.00 | 5.00 |
| V1 Dense k5 | 3 | 8 | 0.25 (0.25–0.25) | 0.25 (0.07–0.59) | 0.75 | 0.00 | 0.56 | 0.25 | 5.00 |

## multi_hop/both

| Configuration | runs | n | accuracy | majority (95% CI) | abstained | partial | facts in evidence | all facts | passages |
|---|---:|---:|---|---|---:|---:|---:|---:|---:|
| V1 k5 | 3 | 86 | 0.13 (0.13–0.14) | 0.13 (0.07–0.21) | 0.87 | 0.00 | 0.40 | 0.10 | 5.00 |
| V1 k10 | 3 | 86 | 0.33 (0.30–0.35) | 0.33 (0.24–0.43) | 0.67 | 0.00 | 0.53 | 0.24 | 10.00 |
| V2 | 3 | 86 | 0.41 (0.38–0.43) | 0.38 (0.29–0.49) | 0.59 | 0.00 | 0.63 | 0.33 | 12.92 |
| V1 BM25 k5 | 3 | 86 | 0.01 (0.00–0.01) | 0.01 (0.00–0.06) | 0.99 | 0.00 | 0.19 | 0.00 | 5.00 |
| V1 Dense k5 | 3 | 86 | 0.11 (0.08–0.15) | 0.10 (0.06–0.19) | 0.89 | 0.00 | 0.32 | 0.06 | 5.00 |

## multi_hop/v1.1-only

| Configuration | runs | n | accuracy | majority (95% CI) | abstained | partial | facts in evidence | all facts | passages |
|---|---:|---:|---|---|---:|---:|---:|---:|---:|
| V1 k5 | 3 | 14 | 0.07 (0.07–0.07) | 0.07 (0.01–0.31) | 0.93 | 0.00 | 0.19 | 0.00 | 5.00 |
| V1 k10 | 3 | 14 | 0.10 (0.07–0.14) | 0.07 (0.01–0.31) | 0.90 | 0.00 | 0.31 | 0.07 | 10.00 |
| V2 | 3 | 14 | 0.05 (0.00–0.07) | 0.07 (0.01–0.31) | 0.95 | 0.00 | 0.45 | 0.02 | 13.52 |
| V1 BM25 k5 | 3 | 14 | 0.00 (0.00–0.00) | 0.00 (0.00–0.22) | 1.00 | 0.00 | 0.17 | 0.00 | 5.00 |
| V1 Dense k5 | 3 | 14 | 0.10 (0.07–0.14) | 0.07 (0.01–0.31) | 0.90 | 0.00 | 0.33 | 0.00 | 5.00 |

## Comparisons (exact McNemar on per-question majority labels; Fisher exact for unpaired cell contrasts)

| Role | Family | Comparison | cell | n | acc A | acc B | B only | A only | p | p (Holm) |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| primary | primary | V2 vs V1 k10 | multi_hop/both | 86 | 0.33 | 0.38 | 11 | 6 | 0.332 | — |
| secondary | gradient | single vs multi_document | V1 k5 | 219 | 0.89 | 0.37 | Fisher | — | 6.95e-16 | 6.26e-15 |
| secondary | gradient | single vs multi_fact | V1 k5 | 227 | 0.89 | 0.86 | Fisher | — | 0.541 | 1 |
| secondary | gradient | single vs multi_hop | V1 k5 | 221 | 0.89 | 0.13 | Fisher | — | 1.91e-31 | 2.29e-30 |
| secondary | gradient | multi_document vs multi_hop | V1 k5 | 170 | 0.37 | 0.13 | Fisher | — | 0.000328 | 0.00164 |
| secondary | gradient | single vs multi_document | V1 k10 | 219 | 0.97 | 0.69 | Fisher | — | 6.43e-09 | 4.5e-08 |
| secondary | gradient | single vs multi_fact | V1 k10 | 227 | 0.97 | 0.96 | Fisher | — | 0.718 | 1 |
| secondary | gradient | single vs multi_hop | V1 k10 | 221 | 0.97 | 0.33 | Fisher | — | 8.34e-27 | 9.17e-26 |
| secondary | gradient | multi_document vs multi_hop | V1 k10 | 170 | 0.69 | 0.33 | Fisher | — | 1.98e-06 | 1.19e-05 |
| secondary | gradient | single vs multi_document | V2 | 219 | 0.93 | 0.87 | Fisher | — | 0.237 | 0.711 |
| secondary | gradient | single vs multi_fact | V2 | 227 | 0.93 | 1.00 | Fisher | — | 0.00633 | 0.0253 |
| secondary | gradient | single vs multi_hop | V2 | 221 | 0.93 | 0.38 | Fisher | — | 1.97e-18 | 1.97e-17 |
| secondary | gradient | multi_document vs multi_hop | V2 | 170 | 0.87 | 0.38 | Fisher | — | 3.17e-11 | 2.54e-10 |
| secondary | pipeline | V2 vs V1 k10 | single/both | 135 | 0.97 | 0.93 | 2 | 8 | 0.109 | 0.219 |
| secondary | pipeline | V2 vs V1 k10 | multi_document/both | 84 | 0.69 | 0.87 | 22 | 7 | 0.00813 | 0.0244 |
| secondary | pipeline | V2 vs V1 k10 | multi_fact/both | 92 | 0.96 | 1.00 | 4 | 0 | 0.125 | 0.219 |
| secondary | k | k10 vs k5 | single/both | 135 | 0.89 | 0.97 | 11 | 0 | 0.000977 | 0.00195 |
| secondary | k | k10 vs k5 | multi_document/both | 84 | 0.37 | 0.69 | 27 | 0 | 1.49e-08 | 5.96e-08 |
| secondary | k | k10 vs k5 | multi_fact/both | 92 | 0.86 | 0.96 | 9 | 0 | 0.00391 | 0.00391 |
| secondary | k | k10 vs k5 | multi_hop/both | 86 | 0.13 | 0.33 | 17 | 0 | 1.53e-05 | 4.58e-05 |
| secondary | retriever | BM25 vs Hybrid | single/both | 135 | 0.89 | 0.45 | 0 | 59 | 3.47e-18 | 2.78e-17 |
| secondary | retriever | BM25 vs Hybrid | multi_document/both | 84 | 0.37 | 0.20 | 5 | 19 | 0.00661 | 0.0331 |
| secondary | retriever | BM25 vs Hybrid | multi_fact/both | 92 | 0.86 | 0.32 | 0 | 50 | 1.78e-15 | 1.24e-14 |
| secondary | retriever | BM25 vs Hybrid | multi_hop/both | 86 | 0.13 | 0.01 | 0 | 10 | 0.00195 | 0.0117 |
| secondary | retriever | Dense vs Hybrid | single/both | 135 | 0.89 | 0.90 | 13 | 12 | 1 | 1 |
| secondary | retriever | Dense vs Hybrid | multi_document/both | 84 | 0.37 | 0.42 | 24 | 20 | 0.652 | 1 |
| secondary | retriever | Dense vs Hybrid | multi_fact/both | 92 | 0.86 | 0.91 | 11 | 6 | 0.332 | 1 |
| secondary | retriever | Dense vs Hybrid | multi_hop/both | 86 | 0.13 | 0.10 | 5 | 7 | 0.774 | 1 |

## Accuracy by question type (stratum both, mean over runs)

| Type | V1 k5 | V1 k10 | V2 | V1 BM25 k5 | V1 Dense k5 |
|---|---:|---:|---:|---:|---:|
| champion (n=22) | 0.95 | 0.95 | 0.95 | 0.77 | 0.77 |
| final_score (n=21) | 0.90 | 1.00 | 0.95 | 0.52 | 0.90 |
| golden_ball (n=4) | 1.00 | 1.00 | 1.00 | 0.50 | 1.00 |
| golden_boot (n=11) | 0.91 | 1.00 | 0.91 | 0.45 | 1.00 |
| golden_glove (n=3) | 0.67 | 0.67 | 1.00 | 0.67 | 1.00 |
| host (n=22) | 1.00 | 1.00 | 1.00 | 0.64 | 0.85 |
| multi_document (n=84) | 0.37 | 0.69 | 0.87 | 0.20 | 0.42 |
| multi_fact (n=92) | 0.86 | 0.96 | 1.00 | 0.31 | 0.91 |
| multi_hop (n=86) | 0.13 | 0.33 | 0.41 | 0.01 | 0.11 |
| runner_up (n=20) | 0.95 | 0.95 | 0.95 | 0.35 | 0.78 |
| top_scorer (n=10) | 0.70 | 1.00 | 0.70 | 0.30 | 1.00 |
| total_goals (n=22) | 0.73 | 0.95 | 0.85 | 0.00 | 1.00 |

## Failed runs (excluded, kept under outputs/predictions/_failed_synthetic/)

| Run | Configuration | Errors | Reason |
|---|---|---:|---|
| 20261206-173731_v1-on-synthetic_v2_hybrid_k10 | V1 k10 | 26 | API 402 (insufficient balance) x24, citation ValueError x2 |
| 20261206-173726_v2-on-synthetic_v2_hybrid_k5 | V2 | 167 | API 402 (insufficient balance) |
| 20261206-175005_v2-on-synthetic_v2_hybrid_k5 | V2 | 448 | API 402 (insufficient balance) |
| 20261206-174319_v1-on-synthetic_v2_dense_k5 | V1 Dense k5 | 244 | API 402 (insufficient balance) |
| 20261206-174907_v1-on-synthetic_v2_dense_k5 | V1 Dense k5 | 440 | API 402 (insufficient balance) |
| 20261206-175315_v1-on-synthetic_v2_dense_k5 | V1 Dense k5 | 448 | API 402 (insufficient balance) |
