# Evaluating Retrieval-Augmented Generation for FIFA World Cup Question Answering

> A Citation-Aware RAG System for FIFA World Cup Question Answering

## Overview

This project designs, implements, and systematically evaluates a Retrieval-Augmented Generation (RAG) system that answers natural-language questions about FIFA World Cup history using a fixed Wikipedia-based knowledge corpus.

## Research Questions

- **RQ1**: How accurately can a standard RAG pipeline answer single-fact questions?
- **RQ2**: How does performance change for multi-passage questions?
- **RQ3**: Which retrieval strategy provides the best trade-off (BM25 vs Dense vs Hybrid)?
- **RQ4**: How strongly is retrieval quality related to answer and citation correctness?

## Project Structure

```
.
├── data/                    # Data storage (gitignored large files)
│   ├── raw/                 # Raw Wikipedia HTML/text dumps
│   ├── processed/           # Cleaned and chunked passages
│   └── indices/             # Built retrieval indices
│       ├── bm25/
│       └── dense/
├── src/                     # Core source code (Python package)
│   ├── corpus/              # Phase 1: Corpus construction
│   ├── retrieval/           # Phase 3: Retrieval baselines
│   ├── generation/          # Phase 4 & 7: RAG V1 and V2
│   ├── evaluation/          # Phase 5 & 8: Evaluation metrics
│   └── utils/               # Shared utilities
├── benchmark/               # Phase 2: QA benchmark
│   ├── v1/                  # Single-fact questions
│   └── v2/                  # Multi-hop / compositional questions
├── scripts/                 # One-off runnable scripts
├── configs/                 # YAML configuration files
├── experiments/             # Experiment tracking and results
├── outputs/                 # System outputs (predictions, logs)
│   ├── predictions/
│   ├── results/
│   └── logs/
├── notebooks/               # Exploratory / analysis notebooks
└── tests/                   # Unit and integration tests
```

## Setup

```bash
pip install -r requirements.txt
```

## Usage

```bash
# 1. Collect and build corpus
python scripts/build_corpus.py

# 2. Build retrieval indices
python scripts/build_index.py --method bm25
python scripts/build_index.py --method dense

# 3. Run RAG V1
python scripts/run_rag.py --config configs/rag_v1.yaml

# 4. Evaluate
python scripts/evaluate.py --config configs/eval.yaml
```

## References

See [`project_0.md`](project_0.md) for full project guide and references.
