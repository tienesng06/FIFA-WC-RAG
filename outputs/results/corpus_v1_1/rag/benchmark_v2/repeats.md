Answer labels: reviewed. Values are mean (min–max) over runs.

# Corpus v1 vs v1.1 on benchmark V2 (3 runs per configuration)

| Metric | V1 k5 @v1 | V1 k5 @v1.1 | V1 k10 @v1 | V1 k10 @v1.1 | V2 @v1 | V2 @v1.1 |
|---|---|---|---|---|---|---|
| Correct (of 20) | 9.7 (9–10) | 10.0 (10–10) | 11.3 (11–12) | 14.0 (14–14) | 11.3 (11–12) | 14.7 (14–15) |
| Abstained | 9.7 (9–10) | 9.0 (9–9) | 7.7 (7–8) | 5.3 (5–6) | 8.0 (7–9) | 5.0 (5–5) |
| Incorrect or partial | 0.7 (0–1) | 1.0 (1–1) | 1.0 (1–1) | 0.7 (0–1) | 0.7 (0–1) | 0.3 (0–1) |
| Gold passage coverage | 0.61 (0.61–0.61) | 0.68 (0.68–0.68) | 0.72 (0.72–0.72) | 0.78 (0.78–0.78) | 0.70 (0.69–0.72) | 0.86 (0.85–0.87) |
| All gold passages | 0.40 (0.40–0.40) | 0.45 (0.45–0.45) | 0.60 (0.60–0.60) | 0.60 (0.60–0.60) | 0.52 (0.50–0.55) | 0.68 (0.65–0.70) |
| Gold document coverage | 0.72 (0.72–0.72) | 0.85 (0.85–0.85) | 0.84 (0.84–0.84) | 0.90 (0.90–0.90) | 0.85 (0.82–0.88) | 0.97 (0.95–0.98) |
| Evidence passages | 5.0 (5.0–5.0) | 5.0 (5.0–5.0) | 10.0 (10.0–10.0) | 10.0 (10.0–10.0) | 10.2 (9.8–10.5) | 11.7 (11.6–11.8) |

## Correct answers by question type (mean over runs)

| Type | n | V1 k5 @v1 | V1 k5 @v1.1 | V1 k10 @v1 | V1 k10 @v1.1 | V2 @v1 | V2 @v1.1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| multi_document | 5 | 3.7 | 5.0 | 4.3 | 5.0 | 4.0 | 5.0 |
| comparison | 5 | 1.0 | 1.0 | 1.0 | 2.0 | 1.0 | 3.0 |
| multi_hop | 5 | 5.0 | 4.0 | 5.0 | 5.0 | 5.0 | 5.0 |
| aggregation | 5 | 0.0 | 0.0 | 1.0 | 2.0 | 1.3 | 1.7 |

## Per question (correct runs out of 3)

| Question | Type | V1 k5 @v1 | V1 k5 @v1.1 | V1 k10 @v1 | V1 k10 @v1.1 | V2 @v1 | V2 @v1.1 | V2 sub-questions |
|---|---|---:|---:|---:|---:|---:|---:|---|
| v2_001 | multi_document | 3 | 3 | 3 | 3 | 3 | 3 | 2, 2, 2 |
| v2_002 | multi_document | 2 | 3 | 1 | 3 | 3 | 3 | 2, 2, 2 |
| v2_003 | multi_document | 3 | 3 | 3 | 3 | 3 | 3 | 2, 2, 2 |
| v2_004 | multi_document | 3 | 3 | 3 | 3 | 3 | 3 | 2, 2, 2 |
| v2_005 | multi_document | 0 | 3 | 3 | 3 | 0 | 3 | 2, 2, 2 |
| v2_006 | comparison | 0 | 0 | 0 | 0 | 0 | 0 | 2, 2, 3 |
| v2_007 | comparison | 0 | 0 | 0 | 3 | 0 | 3 | 2, 2, 2 |
| v2_008 | comparison | 3 | 3 | 3 | 3 | 3 | 3 | 2, 2, 2 |
| v2_009 | comparison | 0 | 0 | 0 | 0 | 0 | 3 | 2, 2, 2 |
| v2_010 | comparison | 0 | 0 | 0 | 0 | 0 | 0 | 2, 2, 2 |
| v2_011 | multi_hop | 3 | 3 | 3 | 3 | 3 | 3 | 2, 2, 2 |
| v2_012 | multi_hop | 3 | 0 | 3 | 3 | 3 | 3 | 1, 1, 1 |
| v2_013 | multi_hop | 3 | 3 | 3 | 3 | 3 | 3 | 2, 2, 2 |
| v2_014 | multi_hop | 3 | 3 | 3 | 3 | 3 | 3 | 2, 3, 1 |
| v2_015 | multi_hop | 3 | 3 | 3 | 3 | 3 | 3 | 2, 2, 2 |
| v2_016 | aggregation | 0 | 0 | 0 | 0 | 3 | 0 | 4, 4, 4 |
| v2_017 | aggregation | 0 | 0 | 0 | 0 | 0 | 0 | 1, 1, 2 |
| v2_018 | aggregation | 0 | 0 | 0 | 0 | 0 | 0 | 3, 3, 3 |
| v2_019 | aggregation | 0 | 0 | 0 | 3 | 0 | 2 | 3, 3, 3 |
| v2_020 | aggregation | 0 | 0 | 3 | 3 | 1 | 3 | 1, 2, 4 |

Unstable questions (correct in some runs only): V1 k5 @v1: v2_002; V1 k5 @v1.1: none; V1 k10 @v1: v2_002; V1 k10 @v1.1: none; V2 @v1: v2_020; V2 @v1.1: v2_019
