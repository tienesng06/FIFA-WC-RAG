# Synthetic benchmark results

Grader `auto-grade-1`; benchmark sha256 `895dec6ed265…`; scored 2026-11-26T02:35:14Z. Accuracy = mean over runs (min–max); majority = correct in more than half of the runs, with a Wilson 95% interval.

## single/both

| Configuration | runs | n | accuracy | majority (95% CI) | abstained | partial | facts in evidence | all facts | passages |
|---|---:|---:|---|---|---:|---:|---:|---:|---:|
| V1 k5 @v1 | 3 | 135 | 0.67 (0.67–0.67) | 0.67 (0.58–0.74) | 0.33 | 0.00 | 0.57 | 0.57 | 5.00 |
| V1 k5 @v1.1 | 3 | 135 | 0.89 (0.89–0.89) | 0.89 (0.82–0.93) | 0.11 | 0.00 | 0.84 | 0.84 | 5.00 |
| V1 k10 @v1 | 3 | 135 | 0.75 (0.75–0.76) | 0.76 (0.68–0.82) | 0.25 | 0.00 | 0.66 | 0.66 | 10.00 |
| V1 k10 @v1.1 | 3 | 135 | 0.97 (0.96–0.97) | 0.97 (0.93–0.99) | 0.03 | 0.00 | 0.96 | 0.96 | 10.00 |
| V2 @v1 | 3 | 135 | 0.71 (0.70–0.73) | 0.72 (0.64–0.79) | 0.29 | 0.00 | 0.62 | 0.62 | 6.23 |
| V2 @v1.1 | 3 | 135 | 0.91 (0.90–0.91) | 0.90 (0.84–0.94) | 0.09 | 0.00 | 0.85 | 0.85 | 6.00 |
| V1 k3 @v1.1 | 3 | 135 | 0.78 (0.77–0.78) | 0.78 (0.70–0.84) | 0.22 | 0.00 | 0.70 | 0.70 | 3.00 |
| V1 k15 @v1.1 | 3 | 135 | 0.99 (0.99–0.99) | 0.99 (0.95–1.00) | 0.01 | 0.00 | 0.98 | 0.98 | 15.00 |
| V1 BM25 k5 @v1.1 | 3 | 135 | 0.44 (0.44–0.45) | 0.44 (0.36–0.53) | 0.54 | 0.00 | 0.40 | 0.40 | 5.00 |
| V1 Dense k5 @v1.1 | 3 | 135 | 0.90 (0.90–0.90) | 0.90 (0.83–0.94) | 0.10 | 0.00 | 0.87 | 0.87 | 5.00 |

## single/v1.1-only

| Configuration | runs | n | accuracy | majority (95% CI) | abstained | partial | facts in evidence | all facts | passages |
|---|---:|---:|---|---|---:|---:|---:|---:|---:|
| V1 k5 @v1 | 3 | 13 | 0.23 (0.23–0.23) | 0.23 (0.08–0.50) | 0.77 | 0.00 | 0.00 | 0.00 | 5.00 |
| V1 k5 @v1.1 | 3 | 13 | 0.85 (0.85–0.85) | 0.85 (0.58–0.96) | 0.15 | 0.00 | 0.77 | 0.77 | 5.00 |
| V1 k10 @v1 | 3 | 13 | 0.23 (0.23–0.23) | 0.23 (0.08–0.50) | 0.77 | 0.00 | 0.00 | 0.00 | 10.00 |
| V1 k10 @v1.1 | 3 | 13 | 1.00 (1.00–1.00) | 1.00 (0.77–1.00) | 0.00 | 0.00 | 0.92 | 0.92 | 10.00 |
| V2 @v1 | 3 | 13 | 0.23 (0.23–0.23) | 0.23 (0.08–0.50) | 0.77 | 0.00 | 0.00 | 0.00 | 5.59 |
| V2 @v1.1 | 3 | 13 | 0.92 (0.92–0.92) | 0.92 (0.67–0.99) | 0.08 | 0.00 | 0.87 | 0.87 | 5.72 |
| V1 k3 @v1.1 | 3 | 13 | 0.54 (0.54–0.54) | 0.54 (0.29–0.77) | 0.46 | 0.00 | 0.46 | 0.46 | 3.00 |
| V1 k15 @v1.1 | 3 | 13 | 1.00 (1.00–1.00) | 1.00 (0.77–1.00) | 0.00 | 0.00 | 0.92 | 0.92 | 15.00 |
| V1 BM25 k5 @v1.1 | 3 | 13 | 0.54 (0.54–0.54) | 0.54 (0.29–0.77) | 0.46 | 0.00 | 0.38 | 0.38 | 5.00 |
| V1 Dense k5 @v1.1 | 3 | 13 | 0.77 (0.77–0.77) | 0.77 (0.50–0.92) | 0.23 | 0.00 | 0.69 | 0.69 | 5.00 |

## composite/both

| Configuration | runs | n | accuracy | majority (95% CI) | abstained | partial | facts in evidence | all facts | passages |
|---|---:|---:|---|---|---:|---:|---:|---:|---:|
| V1 k5 @v1 | 3 | 36 | 0.54 (0.53–0.56) | 0.53 (0.37–0.68) | 0.46 | 0.00 | 0.58 | 0.44 | 5.00 |
| V1 k5 @v1.1 | 3 | 36 | 0.55 (0.53–0.56) | 0.56 (0.40–0.70) | 0.44 | 0.02 | 0.71 | 0.50 | 5.00 |
| V1 k10 @v1 | 3 | 36 | 0.67 (0.67–0.67) | 0.67 (0.50–0.80) | 0.33 | 0.00 | 0.67 | 0.58 | 10.00 |
| V1 k10 @v1.1 | 3 | 36 | 0.76 (0.75–0.78) | 0.75 (0.59–0.86) | 0.22 | 0.02 | 0.86 | 0.72 | 10.00 |
| V2 @v1 | 3 | 36 | 0.64 (0.64–0.64) | 0.64 (0.48–0.78) | 0.36 | 0.00 | 0.68 | 0.58 | 9.70 |
| V2 @v1.1 | 3 | 36 | 0.92 (0.92–0.92) | 0.92 (0.78–0.97) | 0.08 | 0.00 | 0.90 | 0.83 | 10.28 |
| V1 k3 @v1.1 | 3 | 36 | 0.36 (0.36–0.36) | 0.36 (0.22–0.52) | 0.63 | 0.01 | 0.54 | 0.33 | 3.00 |
| V1 k15 @v1.1 | 3 | 36 | 0.89 (0.89–0.89) | 0.89 (0.75–0.96) | 0.11 | 0.00 | 0.93 | 0.86 | 15.00 |
| V1 BM25 k5 @v1.1 | 3 | 36 | 0.19 (0.19–0.19) | 0.19 (0.10–0.35) | 0.81 | 0.00 | 0.28 | 0.11 | 5.00 |
| V1 Dense k5 @v1.1 | 3 | 36 | 0.56 (0.53–0.58) | 0.56 (0.40–0.70) | 0.44 | 0.00 | 0.72 | 0.53 | 5.00 |

## composite/v1.1-only

| Configuration | runs | n | accuracy | majority (95% CI) | abstained | partial | facts in evidence | all facts | passages |
|---|---:|---:|---|---|---:|---:|---:|---:|---:|
| V1 k5 @v1 | 3 | 4 | 0.17 (0.00–0.25) | 0.25 (0.05–0.70) | 0.83 | 0.00 | 0.38 | 0.00 | 5.00 |
| V1 k5 @v1.1 | 3 | 4 | 0.50 (0.50–0.50) | 0.50 (0.15–0.85) | 0.50 | 0.00 | 0.62 | 0.25 | 5.00 |
| V1 k10 @v1 | 3 | 4 | 0.42 (0.25–0.50) | 0.50 (0.15–0.85) | 0.50 | 0.08 | 0.38 | 0.00 | 10.00 |
| V1 k10 @v1.1 | 3 | 4 | 0.75 (0.75–0.75) | 0.75 (0.30–0.95) | 0.25 | 0.00 | 0.75 | 0.50 | 10.00 |
| V2 @v1 | 3 | 4 | 0.42 (0.25–0.50) | 0.50 (0.15–0.85) | 0.58 | 0.00 | 0.38 | 0.00 | 7.58 |
| V2 @v1.1 | 3 | 4 | 1.00 (1.00–1.00) | 1.00 (0.51–1.00) | 0.00 | 0.00 | 1.00 | 1.00 | 8.58 |
| V1 k3 @v1.1 | 3 | 4 | 0.50 (0.50–0.50) | 0.50 (0.15–0.85) | 0.50 | 0.00 | 0.62 | 0.25 | 3.00 |
| V1 k15 @v1.1 | 3 | 4 | 1.00 (1.00–1.00) | 1.00 (0.51–1.00) | 0.00 | 0.00 | 1.00 | 1.00 | 15.00 |
| V1 BM25 k5 @v1.1 | 3 | 4 | 0.50 (0.50–0.50) | 0.50 (0.15–0.85) | 0.50 | 0.00 | 0.62 | 0.50 | 5.00 |
| V1 Dense k5 @v1.1 | 3 | 4 | 0.50 (0.50–0.50) | 0.50 (0.15–0.85) | 0.50 | 0.00 | 0.75 | 0.50 | 5.00 |

## Comparisons (exact McNemar on per-question majority labels)

| Role | Family | Comparison | cell | n | acc A | acc B | B only | A only | p | p (Holm) |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| primary | primary | Corpus, V1 k5 | single/both | 135 | 0.67 | 0.89 | 34 | 4 | 6.04e-07 | — |
| secondary | corpus | Corpus, V1 k5 | composite/both | 36 | 0.53 | 0.56 | 5 | 4 | 1 | 1 |
| secondary | corpus | Corpus, V1 k10 | single/both | 135 | 0.76 | 0.97 | 31 | 2 | 1.31e-07 | 6.54e-07 |
| secondary | corpus | Corpus, V1 k10 | composite/both | 36 | 0.67 | 0.75 | 8 | 5 | 0.581 | 1 |
| secondary | corpus | Corpus, V2 | single/both | 135 | 0.72 | 0.90 | 29 | 4 | 1.09e-05 | 4.37e-05 |
| secondary | corpus | Corpus, V2 | composite/both | 36 | 0.64 | 0.92 | 10 | 0 | 0.00195 | 0.00586 |
| secondary | pipeline | V2 vs V1 k10 @v1.1 | single/both | 135 | 0.97 | 0.90 | 0 | 9 | 0.00391 | 0.0156 |
| secondary | pipeline | V2 vs V1 k10 @v1.1 | composite/both | 36 | 0.75 | 0.92 | 8 | 2 | 0.109 | 0.328 |
| secondary | pipeline | V2 vs V1 k10 @v1 | single/both | 135 | 0.76 | 0.72 | 3 | 8 | 0.227 | 0.453 |
| secondary | pipeline | V2 vs V1 k10 @v1 | composite/both | 36 | 0.67 | 0.64 | 0 | 1 | 1 | 1 |
| secondary | k | k3 vs k5 | single/both | 135 | 0.89 | 0.78 | 0 | 15 | 6.1e-05 | 0.000366 |
| secondary | k | k3 vs k5 | composite/both | 36 | 0.56 | 0.36 | 0 | 7 | 0.0156 | 0.0312 |
| secondary | k | k10 vs k5 | single/both | 135 | 0.89 | 0.97 | 11 | 0 | 0.000977 | 0.00293 |
| secondary | k | k10 vs k5 | composite/both | 36 | 0.56 | 0.75 | 8 | 1 | 0.0391 | 0.0391 |
| secondary | k | k15 vs k5 | single/both | 135 | 0.89 | 0.99 | 13 | 0 | 0.000244 | 0.00122 |
| secondary | k | k15 vs k5 | composite/both | 36 | 0.56 | 0.89 | 12 | 0 | 0.000488 | 0.00195 |
| secondary | retriever | BM25 vs Hybrid | single/both | 135 | 0.89 | 0.44 | 0 | 60 | 1.73e-18 | 1.04e-17 |
| secondary | retriever | BM25 vs Hybrid | composite/both | 36 | 0.56 | 0.19 | 0 | 13 | 0.000244 | 0.000977 |
| secondary | retriever | Dense vs Hybrid | single/both | 135 | 0.89 | 0.90 | 13 | 12 | 1 | 1 |
| secondary | retriever | Dense vs Hybrid | composite/both | 36 | 0.56 | 0.56 | 8 | 8 | 1 | 1 |
| secondary | retriever | Dense vs BM25 | single/both | 135 | 0.44 | 0.90 | 66 | 5 | 1.19e-14 | 5.95e-14 |
| secondary | retriever | Dense vs BM25 | composite/both | 36 | 0.19 | 0.56 | 16 | 3 | 0.00443 | 0.0133 |

## Accuracy by question type (stratum both, mean over runs)

| Type | V1 k5 @v1 | V1 k5 @v1.1 | V1 k10 @v1 | V1 k10 @v1.1 | V2 @v1 | V2 @v1.1 | V1 k3 @v1.1 | V1 k15 @v1.1 | V1 BM25 k5 @v1.1 | V1 Dense k5 @v1.1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| champion (n=22) | 0.86 | 0.95 | 0.95 | 0.92 | 0.94 | 0.95 | 0.94 | 0.95 | 0.76 | 0.77 |
| final_score (n=21) | 0.71 | 0.90 | 0.81 | 1.00 | 0.86 | 0.95 | 0.86 | 1.00 | 0.49 | 0.90 |
| golden_ball (n=4) | 0.25 | 1.00 | 0.75 | 1.00 | 0.25 | 1.00 | 0.75 | 1.00 | 0.50 | 1.00 |
| golden_boot (n=11) | 0.36 | 0.91 | 0.61 | 1.00 | 0.33 | 0.91 | 0.91 | 1.00 | 0.45 | 1.00 |
| golden_glove (n=3) | 0.67 | 0.67 | 0.67 | 0.67 | 0.67 | 0.78 | 0.67 | 1.00 | 0.67 | 1.00 |
| host (n=22) | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.95 | 1.00 | 0.64 | 0.86 |
| multi_document (n=18) | 0.35 | 0.33 | 0.56 | 0.67 | 0.56 | 0.83 | 0.11 | 0.78 | 0.11 | 0.31 |
| multi_fact (n=18) | 0.72 | 0.76 | 0.78 | 0.85 | 0.72 | 1.00 | 0.61 | 1.00 | 0.28 | 0.80 |
| runner_up (n=20) | 0.90 | 0.95 | 1.00 | 0.95 | 0.90 | 0.97 | 0.75 | 0.95 | 0.35 | 0.80 |
| top_scorer (n=10) | 0.50 | 0.70 | 0.60 | 1.00 | 0.57 | 0.70 | 0.50 | 1.00 | 0.30 | 1.00 |
| total_goals (n=22) | 0.18 | 0.73 | 0.17 | 0.95 | 0.23 | 0.77 | 0.45 | 1.00 | 0.00 | 1.00 |

## Failed runs (excluded, kept under outputs/predictions/_failed_synthetic/)

| Run | Configuration | Errors | Reason |
|---|---|---:|---|
| 20261125-164344_v1-on-synthetic_bm25_k5 | V1 BM25 k5 @v1.1 | 12 | API 429 (concurrency limit 5) and 402 (insufficient balance) |
| 20261125-164443_v2-on-synthetic_hybrid_k5 | V2 @v1.1 | 129 | API 429 / 402 |
| 20261125-164446_v2-on-synthetic_hybrid_k5 | V2 @v1 | 126 | API 429 / 402 |
| 20261125-164448_v1-on-synthetic_hybrid_k5 | V1 k5 @v1 | 72 | API 429 / 402 |
| 20261125-164450_v1-on-synthetic_hybrid_k3 | V1 k3 @v1.1 | 73 | API 429 / 402 |
| 20261125-164511_v1-on-synthetic_hybrid_k5 | V1 k5 @v1.1 | 90 | API 429 / 402 |
| 20261125-164530_v1-on-synthetic_dense_k5 | V1 Dense k5 @v1.1 | 109 | API 429 / 402 |
| 20261125-164530_v1-on-synthetic_hybrid_k10 | V1 k10 @v1 | 108 | API 429 / 402 |
| 20261125-164544_v1-on-synthetic_hybrid_k10 | V1 k10 @v1.1 | 118 | API 429 / 402 |
| 20261125-164621_v1-on-synthetic_hybrid_k15 | V1 k15 @v1.1 | 150 | API 429 / 402 |
| 20261125-165001_v2-on-synthetic_hybrid_k5 | V2 @v1 | 184 | API 402; a second V2 run (@v1.1) started in the same second and crashed on the shared run ID |
| 20261125-170511_v2-on-synthetic_hybrid_k5 | V2 @v1 | 17 | rerun; APIConnectionError while the laptop slept |
| 20261125-170540_v2-on-synthetic_hybrid_k5 | V2 @v1.1 | 17 | rerun; APIConnectionError while the laptop slept |
| 20261125-170914_v1-on-synthetic_dense_k5 | V1 Dense k5 @v1.1 | 34 | rerun; APIConnectionError while the laptop slept |
