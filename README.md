# RAG FIFA World Cup Question Answering

> **Evaluating Retrieval-Augmented Generation for FIFA World Cup Question Answering: From Single-Fact Retrieval to Multi-Hop Evidence Synthesis**

## Overview

This project designs, implements, and systematically evaluates a Retrieval-Augmented Generation (RAG) system that answers natural-language questions about FIFA World Cup history using a fixed Wikipedia-based knowledge corpus.

The main research objective is to study **how retrieval quality, question complexity, and evidence synthesis affect answer correctness and citation quality**.

## Research Questions

| RQ | Question |
|----|----------|
| **RQ1** | How accurately can a standard RAG pipeline answer single-fact questions? |
| **RQ2** | How does performance change when questions require multiple passages? |
| **RQ3** | Which retrieval strategy provides the best trade-off (BM25 vs Dense vs Hybrid)? |
| **RQ4** | How strongly is retrieval quality related to downstream answer and citation correctness? |

## Project Structure

```
.
├── data/
│   ├── raw/                  # Raw Wikipedia HTML/text dumps
│   ├── processed/            # Cleaned, normalized documents
│   └── corpus/               # Final chunked corpus with metadata
├── benchmark/
│   ├── v1/                   # Single-fact QA benchmark
│   └── v2/                   # Multi-hop / compositional QA benchmark
├── src/
│   ├── corpus/               # Data collection & preprocessing
│   ├── retrieval/            # BM25, dense, hybrid retrievers
│   ├── generation/           # LLM prompting & answer generation
│   ├── evaluation/           # Metrics: Recall@k, MRR, EM, F1, citation
│   └── utils/                # Shared utilities
├── notebooks/                # Exploratory analysis & result visualization
├── scripts/                  # CLI scripts for pipeline steps
├── experiments/              # Experiment configs & result logs
├── tests/                    # Unit tests
├── requirements.txt
├── pyproject.toml
└── README.md
```

## Pipeline Architecture

```
Wikipedia Corpus
      ↓
Preprocessing / Chunking
      ↓
┌───────────────┬─────────────────┐
│ BM25 Index    │ Vector Index    │
└───────────────┴─────────────────┘
      ↓
Retriever (+ optional Reranker)
      ↓
Top-k Evidence Passages
      ↓
LLM Generation
      ↓
Answer + Passage-level Citations
      ↓
Evaluation Framework
```

## Evaluation Metrics

### Retrieval
- Recall@k (k = 1, 3, 5, 10)
- Mean Reciprocal Rank (MRR)
- Precision@k, nDCG@k (optional)

### Answer Quality
- Exact Match (EM)
- Token-level F1
- Semantic similarity (for V2)

### Citation Quality
- Citation Correctness (Precision)
- Citation Completeness (Recall)

## Setup

```bash
# Clone the repository
git clone <repo-url>
cd <repo-name>

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Phases

| Phase | Description | Status |
|-------|-------------|--------|
| 0 | Problem definition & scope | ✅ Done |
| 1 | Build the corpus | 🔲 Todo |
| 2 | Create evaluation benchmark | 🔲 Todo |
| 3 | Implement retrieval baselines | 🔲 Todo |
| 4 | Build RAG V1 | 🔲 Todo |
| 5 | Evaluate V1 | 🔲 Todo |
| 6 | Error analysis V1 | 🔲 Todo |
| 7 | Extend to RAG V2 | 🔲 Todo |
| 8 | Evaluate V2 | 🔲 Todo |
| 9 | Ablation experiments | 🔲 Todo |
| 10 | Final analysis | 🔲 Todo |

## References

1. Lewis et al. (2020). *Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks*. NeurIPS 2020.
2. Karpukhin et al. (2020). *Dense Passage Retrieval for Open-Domain Question Answering*. EMNLP 2020.
3. Thakur et al. (2021). *BEIR: A Heterogeneous Benchmark for Zero-shot Evaluation of Information Retrieval Models*.
4. Yang et al. (2018). *HotpotQA: A Dataset for Diverse, Explainable Multi-hop Question Answering*. EMNLP 2018.
5. Es et al. (2024). *RAGAs: Automated Evaluation of Retrieval Augmented Generation*. EACL 2024.
6. Gao et al. (2023). *Enabling Large Language Models to Generate Text with Citations*. EMNLP 2023.
7. Wallat et al. (2025). *Correctness is not Faithfulness in RAG Attributions*. ICTIR 2025.

## License

MIT
