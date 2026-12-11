# Evaluating Retrieval-Augmented Generation for FIFA World Cup Question Answering

An empirical study of how retrieval-augmented generation (RAG) behaves as question complexity increases.
The questions are about the FIFA World Cups from 1930 to 2026 and are answered from a fixed corpus of
Wikipedia tournament articles. The repository holds the code, configurations, question sets and per-question
results behind the final report, which is distributed separately as a PDF.

## What is and is not in this repository

Included:

- code for corpus construction, retrieval (BM25, dense, hybrid), the RAG pipelines (RAG-V1 and RAG-V2 with
  query decomposition) and evaluation;
- the configuration files of every run;
- the four question sets with fact-level gold evidence and annotations (`benchmark/`);
- the per-question grades and the metrics of every run (`outputs/results/`).

**Not included:** the corpus text (`data/`) and the raw prediction files (`outputs/predictions/`, which hold
the retrieved passages, prompts and raw model responses). Both are in `.gitignore`. The corpora can be rebuilt
from their sources (see below), but not guaranteed identically.

## Repository layout

```
.
├── src/
│   ├── corpus/        # loading, Wikipedia HTML conversion (wiki_html.py), cleaning, chunking
│   ├── retrieval/     # BM25, dense (FAISS), hybrid retrievers
│   ├── generation/    # prompt builder, generator, query decomposer, RAG-V1 and RAG-V2 pipelines
│   ├── evaluation/    # retrieval/answer/citation metrics, rule-based answer grader, error analysis
│   └── utils/
├── scripts/           # entry points: build corpus/index, run RAG, score runs, resolve gold
├── experiments/       # k-ablation summary
├── configs/           # YAML configs for corpora, retrieval, pipelines and each evaluation
├── manifests/         # corpus manifests (v1.1: Wikipedia revision IDs and content hashes)
├── benchmark/         # question sets, gold evidence, annotations, pre-registrations
├── outputs/results/   # metrics and per-question grades of every run
├── tests/
├── PLAN.md            # project plan (working document)
└── project_0.md       # project brief
```

## Question sets

| Set (report name) | Folder | Questions | Content |
|---|---|---:|---|
| HW1 | `benchmark/v1/` | 30 | hand-written single-fact questions |
| HW2 | `benchmark/v2/` | 20 | hand-written multi-passage questions: comparison, aggregation, multi-document, multi-hop |
| Syn1 | `benchmark/synthetic/` | 188 | template questions: single fact, multi-fact, multi-document |
| Syn2 | `benchmark/synthetic_v2/` | 448 | Syn1 design plus multi-hop questions |

- Fact-level gold evidence: `benchmark/annotations/gold_evidence/{v1,v2}.json` for HW1/HW2 and
  `benchmark/synthetic*/gold_evidence.json` for Syn1/Syn2.
- Gold resolved to the passages of each corpus: `benchmark/resolved/<corpus>/<set>/questions.json`.
- Pre-registrations of the synthetic sets: `benchmark/synthetic*/PREREGISTRATION.md`.
  The local Syn1 run manifests and `outputs/results/synthetic/README.md` cite commit `704614f`. After a rebase and
  the removal of commit-message trailers, the public commit is `ff10df0`, with identical pre-registered files. Its
  commit date (2026-12-06) is later than the runs; its author date (2026-11-25) is the original one.
- Other annotations (citation labels, error analysis, grader audits): `benchmark/annotations/`.

## Results

Each folder under `outputs/results/` has a `report.md` or `README.md` that describes it. Folder names follow
the project timeline.

| Folder | Content |
|---|---|
| `retrieval/` | retrieval-only Recall@k, all-support@k and MRR for every set × corpus × retriever (no LLM) |
| `synthetic/`, `synthetic_v2/` | Syn1 and Syn2 runs: `metrics.json`, `per_question.jsonl` (one grade per run × question), `report.md` |
| `corpus_v1_1/` | corpus v1 vs v1.1: audit of structured facts, evidence coverage, RAG repeats on HW1 and HW2 |
| `week5_v1_metrics/`, `week5_v1_error_analysis/` | HW1 on corpus v1: answer and citation metrics, error analysis |
| `v1_hybrid_ablation/` | HW1 with the hybrid retriever: metrics and citation metrics |
| `week7_v2/` | HW2: RAG-V1 vs RAG-V2, including repeat runs |
| `week8_k_ablation/` | number of retrieved passages (k), from the HW2 repeat runs |

Note: `week7_v2/` and `week8_k_ablation/` score evidence against the earlier passage-level gold, while the report and `corpus_v1_1/` use fact-level gold: for the same HW2 runs on corpus v1, "questions with all required evidence" goes from 25% to 35% (k = 5 → 10) with passage-level gold and from 0.40 to 0.60 with fact-level gold; the answer counts are identical (29/60 → 34/60 correct).

The final report is in `report/final/` (LaTeX sources, `paper.tex`). Its numbers, tables and figures are computed
from the files above by `report/final/make_numbers.py` (writes the tables of `NUMBERS.md`, which maps each number to
its source file) and `report/final/make_figures.py` (writes `tables/` and `figures/`); `METHODS.md` records where the
code implements each method the report describes. The raw predictions of the 36 runs that the post-hoc analyses read
are attached to the GitHub release `report-v1`; extract the archive at the repo root.

## Installation

Python 3.10.

```bash
git clone https://github.com/tienesng06/FIFA-WC-RAG.git
cd FIFA-WC-RAG
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest
```

Package versions in `requirements.txt` are taken from the environment used to prepare the repository and may
differ from the one used for the experiments. The dense retriever downloads `all-MiniLM-L6-v2` from Hugging Face
on first use. Only running the RAG pipelines needs an API key (`OPENAI_API_KEY` or `DEEPSEEK_API_KEY`, see
`configs/rag_v1.yaml`); building, retrieval-only evaluation and scoring do not.

## Rebuilding the corpora

`data/` is not in the repository, so both corpora must be rebuilt before any retrieval.

> **Not re-run during the repository cleanup:** the `build_corpus` and `build_index` commands below. Only their
> `--help` was checked; the results in `outputs/results/` were checked against the existing local corpora and indices.

**Corpus v1** comes from the Kaggle
[FIFA World Cup Wikipedia dataset](https://www.kaggle.com/datasets/ds22f1001123/fifa-world-cup-wikipedia-dataset).
Put its `.txt` files in `data/raw/kaggle/`, then:

```bash
python -m scripts.build_corpus --config configs/corpus.yaml
```

**Corpus v1.1** is a snapshot of the same 23 English Wikipedia tournament articles, fetched as rendered HTML in
November 2026. `configs/corpus_v1_1.yaml` reads that snapshot from `snapshot_dir` (`data/raw/wikipedia/2026-11-17`),
which is not included. To fetch the articles again, copy the config, set `snapshot_dir: null` in the copy, and run:

```bash
python -m scripts.build_corpus --config <your copy of configs/corpus_v1_1.yaml>
```

Fetching again returns the current revisions, which are newer than the snapshot, so the corpus and therefore the
results may differ. `manifests/corpus_v1.1_sources.json` lists the revision ID and content SHA-256 of every page
in the original snapshot, so a difference can be detected. The gold in `benchmark/resolved/` refers to the chunk
IDs of the original corpora; for a different corpus, re-resolve it into a new folder with
`python -m scripts.resolve_gold` (see `--help`).

Then build the indices for each corpus:

```bash
for v in v1 v1.1; do
  python -m scripts.build_index --method bm25  --corpus-version $v
  python -m scripts.build_index --method dense --corpus-version $v
done
```

## Retrieval-only evaluation

Retrieval is deterministic and needs no LLM. With both corpora and their indices built:

```bash
python -m scripts.evaluate_retrieval --output-dir /tmp/retrieval_check
```

and compare with `outputs/results/retrieval/`. The default `--output-dir` is `outputs/results/retrieval`, which
overwrites the committed results.

## Running and scoring RAG

`python -m scripts.run_rag --help` lists the options (pipeline, benchmark, retriever, k, corpus version,
`--dry-run` to check retrieval and prompts without calling an LLM). Runs are written to `outputs/predictions/`.
`run_rag` was not re-run during the repository cleanup (it calls the LLM API).
Runs are scored without LLM calls, for example `python -m scripts.evaluate_synthetic --config configs/eval_synthetic.yaml`;
the `output_dir` in each `configs/eval*.yaml` is where the results are written.

## Licence

The code is released under the MIT License (`LICENSE`). The Wikipedia quotes under `benchmark/` (gold evidence
and annotations) come from English Wikipedia and are licensed under
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
