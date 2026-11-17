# Evaluating Retrieval-Augmented Generation for FIFA World Cup Question Answering

> A Citation-Aware RAG System for FIFA World Cup Question Answering

## Overview

This project designs, implements, and systematically evaluates a Retrieval-Augmented Generation (RAG) system that answers natural-language questions about FIFA World Cup history using a fixed Wikipedia-based knowledge corpus.

## Research Questions

- **RQ1**: How accurately can a standard RAG pipeline answer single-fact questions?
- **RQ2**: How does performance change for multi-passage questions?
- **RQ3**: Which retrieval strategy provides the best trade-off (BM25 vs Dense vs Hybrid)?
- **RQ4**: How strongly is retrieval quality related to answer and citation correctness?

## Corpus Strategy

| Version | Data source | Purpose |
|---------|-------------|---------|
| **V1** | [Kaggle — FIFA World Cup Wikipedia Dataset](https://www.kaggle.com/datasets/ds22f1001123/fifa-world-cup-wikipedia-dataset) | 22 `.txt` files (1930–2026), pre-cleaned, base corpus for pipeline development & evaluation |
| **V1.1** | Kaggle + Wikipedia crawl | Expand coverage, measure corpus-quality impact using the same V1 pipeline |
| **V1.2** *(optional)* | + World Cup-related websites | Test robustness with heterogeneous data sources |

## Project Structure

```
.
├── data/                    # Data storage (gitignored large files)
│   ├── raw/                 # Kaggle dataset — 22 .txt files (one per tournament)
│   ├── processed/           # Cleaned and chunked passages (JSONL)
│   └── indices/             # Built retrieval indices
│       ├── bm25/
│       └── dense/
├── src/                     # Core source code (Python package)
│   ├── corpus/              # Phase 1: Corpus loading, cleaning, chunking
│   │   ├── collector.py     # BaseLoader + TxtFileLoader (V1); WikipediaLoader (V1.1)
│   │   ├── cleaner.py       # Text normalisation
│   │   └── chunker.py       # Token-level chunking with metadata
│   ├── retrieval/           # Phase 3: Retrieval baselines
│   │   ├── bm25_retriever.py
│   │   ├── dense_retriever.py
│   │   ├── hybrid_retriever.py
│   │   └── reranker.py
│   ├── generation/          # Phase 4 & 7: RAG V1 and V2
│   │   ├── rag_pipeline.py     # RAG V1 — basic single-hop pipeline
│   │   └── rag_pipeline_v2.py  # RAG V2 — query decomposition / multi-hop
│   ├── evaluation/          # Phase 5 & 8: Evaluation metrics
│   │   ├── retrieval_metrics.py  # Recall@k, MRR
│   │   ├── answer_metrics.py     # Exact Match, Token F1
│   │   ├── citation_metrics.py   # Citation precision & recall
│   │   └── error_analysis.py     # Failure taxonomy
│   └── utils/               # Shared utilities
├── benchmark/               # Phase 2: QA benchmark
│   ├── v1/                  # ~30 single-fact questions
│   └── v2/                  # ~20 multi-hop / compositional questions
├── scripts/                 # Runnable entry-point scripts
│   ├── build_corpus.py      # Phase 1: load → clean → chunk
│   ├── build_index.py       # Phase 3: build BM25 / dense index
│   ├── run_rag.py           # Phase 4 & 7: run pipeline on benchmark
│   ├── evaluate.py          # Phase 5: V1 metrics
│   └── evaluate_v2.py       # Phase 8: V1 vs V2 on benchmark V2 (all-support)
├── configs/                 # YAML configuration files
│   ├── corpus.yaml
│   ├── retrieval.yaml
│   ├── rag_v1.yaml
│   ├── rag_v2.yaml
│   └── eval.yaml
├── experiments/             # Experiment tracking and results
├── outputs/                 # System outputs
│   ├── predictions/
│   ├── results/
│   └── logs/
├── notebooks/               # Exploratory / analysis notebooks
└── tests/                   # Unit and integration tests
```

## Setup

```bash
# 1. Clone repo
git clone https://github.com/tienesng06/FIFA-WC-RAG.git
cd FIFA-WC-RAG

# 2. Install dependencies
pip install -r requirements.txt

# 3. Download the Kaggle dataset
#    https://www.kaggle.com/datasets/ds22f1001123/fifa-world-cup-wikipedia-dataset
#    Place the extracted .txt files into:  data/raw/
```

## Usage

```bash
# 1. Parse and chunk the corpus (reads from data/raw/)
python scripts/build_corpus.py --config configs/corpus.yaml
#    corpus v1.1: same 23 articles from Wikipedia HTML (tables, infobox, match boxes kept),
#    sentence-aware chunks with a "<title> — <section>" header; then build indices with --corpus-version v1.1
python scripts/build_corpus.py --config configs/corpus_v1_1.yaml
python -m scripts.compare_corpus_coverage --corpora v1 v1.1   # answer-fact coverage, no LLM calls
python -m scripts.audit_corpus --corpus-version v1.1             # consistency audit of structured facts

# 2. Build retrieval indices
python scripts/build_index.py --method bm25  --config configs/retrieval.yaml
python scripts/build_index.py --method dense --config configs/retrieval.yaml

# 3. Run RAG V1 (benchmark V1)
python -m scripts.run_rag --retriever bm25 --model dsv4flash

# 4. Run RAG V2 (multi-hop): V1-on-V2 baseline, then V2-on-V2
#    configs/rag_v2.yaml is layered over configs/rag_v1.yaml
python -m scripts.run_rag --pipeline v1 --benchmark benchmark/v2/questions.json --retriever hybrid --model dsv4flash
python -m scripts.run_rag --pipeline v2
#    add --dry-run to check retrieval/prompts without calling an LLM

# 5. Evaluate
python scripts/evaluate.py --config configs/eval.yaml
python -m scripts.evaluate_v2 --config configs/eval_v2.yaml   # V1 vs V2 on benchmark V2
```

## Implementation Plan

See [`PLAN.md`](PLAN.md) for the full 9-week sprint plan, task assignments, milestones, and corpus strategy.

## References

See [`project_0.md`](project_0.md) for the full project guide and academic references.
