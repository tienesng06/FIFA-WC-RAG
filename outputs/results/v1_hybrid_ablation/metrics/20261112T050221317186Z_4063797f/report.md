# Week 5 V1 evaluation

Citation annotations may be drafts; check review_status before publishing.
Recall uses acceptable_passages (any hit). All-gold metrics use required gold IDs.
Cutoffs deeper than saved top_k are N/A; MRR is bounded by saved depth.

| Retriever | Metric | Value | N |
|---|---|---:|---:|
| bm25 | all_gold_documents@1 | 0.2667 | 30 |
| bm25 | all_gold_documents@10 | N/A | 0 |
| bm25 | all_gold_documents@3 | 0.6000 | 30 |
| bm25 | all_gold_documents@5 | 0.7333 | 30 |
| bm25 | all_gold_passages@1 | 0.1333 | 30 |
| bm25 | all_gold_passages@10 | N/A | 0 |
| bm25 | all_gold_passages@3 | 0.2333 | 30 |
| bm25 | all_gold_passages@5 | 0.2333 | 30 |
| bm25 | em | 0.0000 | 30 |
| bm25 | mrr@5 | 0.5144 | 30 |
| bm25 | recall@1 | 0.4333 | 30 |
| bm25 | recall@10 | N/A | 0 |
| bm25 | recall@3 | 0.5333 | 30 |
| bm25 | recall@5 | 0.7000 | 30 |
| bm25 | token_f1 | 0.2131 | 30 |

bm25 counts: {'success': 30, 'error': 0, 'missing': 0, 'abstained': 8}
Citation metrics: {'review_status': 'reviewed', 'provisional': False, 'n_eligible_answers': 22, 'n_claims': 32, 'n_pairs': 32, 'precision_strict': 1.0, 'recall_strict': 0.96875, 'precision_lenient': 1.0, 'recall_lenient': 0.96875}

| dense | all_gold_documents@1 | 0.5667 | 30 |
| dense | all_gold_documents@10 | N/A | 0 |
| dense | all_gold_documents@3 | 0.8667 | 30 |
| dense | all_gold_documents@5 | 0.9333 | 30 |
| dense | all_gold_passages@1 | 0.2667 | 30 |
| dense | all_gold_passages@10 | N/A | 0 |
| dense | all_gold_passages@3 | 0.4667 | 30 |
| dense | all_gold_passages@5 | 0.5667 | 30 |
| dense | em | 0.0000 | 30 |
| dense | mrr@5 | 0.6011 | 30 |
| dense | recall@1 | 0.5000 | 30 |
| dense | recall@10 | N/A | 0 |
| dense | recall@3 | 0.6667 | 30 |
| dense | recall@5 | 0.7667 | 30 |
| dense | token_f1 | 0.2184 | 30 |

dense counts: {'success': 30, 'error': 0, 'missing': 0, 'abstained': 6}
Citation metrics: {'review_status': 'reviewed', 'provisional': False, 'n_eligible_answers': 24, 'n_claims': 34, 'n_pairs': 36, 'precision_strict': 0.9722222222222222, 'recall_strict': 1.0, 'precision_lenient': 1.0, 'recall_lenient': 1.0}

| hybrid | all_gold_documents@1 | 0.5333 | 30 |
| hybrid | all_gold_documents@10 | N/A | 0 |
| hybrid | all_gold_documents@3 | 0.8667 | 30 |
| hybrid | all_gold_documents@5 | 0.9000 | 30 |
| hybrid | all_gold_passages@1 | 0.2333 | 30 |
| hybrid | all_gold_passages@10 | N/A | 0 |
| hybrid | all_gold_passages@3 | 0.4667 | 30 |
| hybrid | all_gold_passages@5 | 0.5000 | 30 |
| hybrid | em | 0.0000 | 30 |
| hybrid | mrr@5 | 0.6889 | 30 |
| hybrid | recall@1 | 0.6333 | 30 |
| hybrid | recall@10 | N/A | 0 |
| hybrid | recall@3 | 0.7667 | 30 |
| hybrid | recall@5 | 0.7667 | 30 |
| hybrid | token_f1 | 0.2193 | 30 |

hybrid counts: {'success': 30, 'error': 0, 'missing': 0, 'abstained': 6}
Citation metrics: {'review_status': 'reviewed', 'provisional': False, 'n_eligible_answers': 24, 'n_claims': 38, 'n_pairs': 40, 'precision_strict': 1.0, 'recall_strict': 1.0, 'precision_lenient': 1.0, 'recall_lenient': 1.0}

