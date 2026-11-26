# V2 evaluation: run-to-run variation (3 runs per configuration)

Answer labels: reviewed. Values are mean (min–max) over runs.

| Metric | v1_k5 | v1_k10 | v2 |
|---|---|---|---|
| Correct (of 20) | 9.7 (9–10) | 11.3 (11–12) | 11.3 (11–12) |
| Abstained | 9.7 (9–10) | 7.7 (7–8) | 8.0 (7–9) |
| Incorrect or partial | 0.7 (0–1) | 1.0 (1–1) | 0.7 (0–1) |
| Gold passage coverage | 0.43 (0.43–0.43) | 0.50 (0.50–0.50) | 0.54 (0.52–0.56) |
| All gold passages | 0.25 (0.25–0.25) | 0.35 (0.35–0.35) | 0.32 (0.30–0.35) |
| Gold document coverage | 0.68 (0.68–0.68) | 0.83 (0.83–0.83) | 0.84 (0.82–0.86) |
| Evidence passages | 5.0 (5.0–5.0) | 10.0 (10.0–10.0) | 10.2 (9.8–10.5) |

## Correct answers by question type (mean over runs)

| Type | n | v1_k5 | v1_k10 | v2 |
|---|---:|---:|---:|---:|
| multi_document | 5 | 3.7 | 4.3 | 4.0 |
| comparison | 5 | 1.0 | 1.0 | 1.0 |
| multi_hop | 5 | 5.0 | 5.0 | 5.0 |
| aggregation | 5 | 0.0 | 1.0 | 1.3 |

## Per question (correct runs out of 3)

| Question | Type | v1_k5 | v1_k10 | v2 | V2 sub-questions |
|---|---|---:|---:|---:|---|
| v2_001 | multi_document | 3 | 3 | 3 | 2, 2, 2 |
| v2_002 | multi_document | 2 | 1 | 3 | 2, 2, 2 |
| v2_003 | multi_document | 3 | 3 | 3 | 2, 2, 2 |
| v2_004 | multi_document | 3 | 3 | 3 | 2, 2, 2 |
| v2_005 | multi_document | 0 | 3 | 0 | 2, 2, 2 |
| v2_006 | comparison | 0 | 0 | 0 | 2, 2, 3 |
| v2_007 | comparison | 0 | 0 | 0 | 2, 2, 2 |
| v2_008 | comparison | 3 | 3 | 3 | 2, 2, 2 |
| v2_009 | comparison | 0 | 0 | 0 | 2, 2, 2 |
| v2_010 | comparison | 0 | 0 | 0 | 2, 2, 2 |
| v2_011 | multi_hop | 3 | 3 | 3 | 2, 2, 2 |
| v2_012 | multi_hop | 3 | 3 | 3 | 1, 1, 1 |
| v2_013 | multi_hop | 3 | 3 | 3 | 2, 2, 2 |
| v2_014 | multi_hop | 3 | 3 | 3 | 2, 3, 1 |
| v2_015 | multi_hop | 3 | 3 | 3 | 2, 2, 2 |
| v2_016 | aggregation | 0 | 0 | 3 | 4, 4, 4 |
| v2_017 | aggregation | 0 | 0 | 0 | 1, 1, 2 |
| v2_018 | aggregation | 0 | 0 | 0 | 3, 3, 3 |
| v2_019 | aggregation | 0 | 0 | 0 | 3, 3, 3 |
| v2_020 | aggregation | 0 | 3 | 1 | 1, 2, 4 |

Unstable questions (correct in some runs only): v1_k5: v2_002; v1_k10: v2_002; v2: v2_020
