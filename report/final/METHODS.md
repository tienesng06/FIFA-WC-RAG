# METHODS — how the systems and evaluation are actually implemented (code audit)

Audited 2026-12-07 against the code at `main` = `4e45dd8`. Use this file, together with `NUMBERS.md` (numbers), when
writing `sections/data.tex`, `systems.tex` and `evaluation.tex`. Each row says what the code does and where.
Status: ✓ = the current draft states it correctly; **fix** = the draft must change; **add** = missing from the draft.

## 1. Corpus and chunking

| Claim | What the code does | Source | Status |
|---|---|---|---|
| v1 chunking | cl100k_base token windows of 400, overlap 50, **within each section** (v1 has 201 section labels); a window can start mid-word; chunk text has no header | `src/corpus/chunker.py` (`strategy="tokens"`), `configs/corpus.yaml` | **add** "within each section" |
| v1.1 chunking | per section: whole lines packed up to 400 tokens incl. header; a longer line is split into sentences, an over-long sentence into token windows; overlap = trailing sentences up to ~50 tokens; header `<page title> — <section>` | `chunker.py` (`_units`, `_pack_sentences`), `configs/corpus_v1_1.yaml` | ✓ (say "per section") |
| What the retrievers see | only chunk `text` (v1: no article/section in text; v1.1: header in text) | `bm25_retriever.py`, `dense_retriever.py` | ✓ |
| What the generator sees | `chunk_id`, `doc_id` and `text` per passage. Chunk IDs are `<article>_chunk_NNN`, so **the generator knows the article in both corpora**, even though v1 text has no header | `prompt_builder.py` | **fix** data.tex: "carries no indication of its article" is true for the text the retrievers index, not for the prompt |

## 2. Retrievers

| Claim | What the code does | Source | Status |
|---|---|---|---|
| BM25 | `rank_bm25.BM25Okapi`, k1 1.5, b 0.75; tokens = lower-cased runs of Unicode letters/digits (`[^\W_]+`); no stop-word removal, no stemming | `bm25_retriever.py`, `src/utils/text_utils.py` | ✓ (tokeniser may be added) |
| Dense | all-MiniLM-L6-v2, normalised embeddings, FAISS `IndexFlatIP` (exact inner product = cosine), CPU | `dense_retriever.py` | ✓ |
| **Dense truncation** | the model reads at most **256 word pieces**; longer chunks are embedded from their beginning only: **245 of 728** v1 chunks and **690 of 1,370** v1.1 chunks are longer | `SentenceTransformer.max_seq_length` (not overridden anywhere) | **add** to Systems and Limitations |
| Hybrid | RRF: each retriever returns its top max(50, k); score = Σ 1/(60 + rank), rank from 1; ties broken by best single rank, then chunk ID | `hybrid_retriever.py` | ✓ |
| Index per corpus | every run loads `data/indices/<corpus>/...`; checked for all 45 valid template runs: 0 mismatches | `run_rag.py:load_retriever`, run_metadata | ✓ |
| Determinism | retrieval is deterministic (exact index, fixed tie-break) | as above | ✓ |

## 3. Pipelines and generator

| Claim | What the code does | Source | Status |
|---|---|---|---|
| RAG-V1 | question → top-k → prompt `rag-v1-001` → generator | `rag_pipeline.py` | ✓ |
| Output validation | cited IDs ⊆ retrieved; inline `[id]` ⊆ citations list; abstention (exact sentence) cites nothing; other answers cite ≥ 1; a violation is recorded as `error` (not correct) | `rag_pipeline.py` | ✓ |
| Retries | up to **3 attempts** (max_retries 2) for transient API errors (timeout, connection, rate limit, server) **and for malformed or truncated JSON output**; other API errors (e.g. 402) fail at once; citation-rule violations are **not retried** | `generator.py:generate` | **fix** systems.tex: also malformed output is retried; citation violations are not |
| Decomposer | one call, prompt `query-decomposition-v2-002`; 1–4 distinct sub-questions; keep years/names/World Cup context; cover every needed fact; do not answer or invent an unknown intermediate fact; same model, temperature 0, JSON mode, same retry rule | `query_decomposer.py` | ✓ |
| V2 queries | original question + each sub-question that differs from it (case- and whitespace-insensitive); **a sub-question equal to the original is dropped**, which is why single-fact questions average 1.5 queries and ~6 passages | `rag_pipeline_v2.py:retrieval_queries` | **add** (explains the passage-budget mismatch) |
| V2 merge | top 5 per query, round-robin by rank in query order, deduplicated by chunk ID, **no cap** (`max_evidence: null`), then the RAG-V1 generator/prompt/validation unchanged | `merge_passages`, `RAGPipelineV2.run` | ✓ |
| V2 evidence record | `retrieved_passages` of a V2 record = the merged evidence given to the generator, so evidence coverage of V2 is measured on what the generator saw | `RAGPipelineV2.run` | ✓ |
| Fallback | on decomposition failure the original question alone is used; 0 fallbacks in template runs | config `on_decomposition_failure: fallback`; NUMBERS §3 | ✓ |
| k = 10 control | chosen before the template sets to match V2's merged evidence on HW2: **10.2** passages (9.8–10.5 over 3 runs, corpus v1). The comment in `configs/rag_v2.yaml` says 10.6, but it was written on 2026-11-15, before the real runs of 2026-11-17; do not use 10.6 | `outputs/results/week7_v2/repeats/repeats.md` | **add** (one clause; a number is optional) |

## 4. Gold evidence and metrics

| Claim | What the code does | Source | Status |
|---|---|---|---|
| Quote → chunk | a chunk satisfies a fact if, after collapsing whitespace and case-folding, it contains one of the fact's quotes **and** has the quote's `doc_id` | `scripts/resolve_gold.py` | ✓ |
| Recall@k / All-support@k / MRR | as in evaluation.tex; MRR = 1/rank of the first chunk satisfying any needed fact within the top 20, else 0; questions with an empty group are skipped | `scripts/evaluate_retrieval.py` | ✓ |
| Evidence coverage (end-to-end) | from `retrieved_passages` of each record; `all_facts` = every group hit | `scripts/evaluate_synthetic.py:evidence` | ✓ |
| Auto-grader | strips inline citations; NFKD accent folding, case folding, dash and quote unification; label error if status ≠ success; abstained if the stripped answer equals the abstention sentence; else correct/partial/incorrect by parts; names at word boundaries; numbers with no adjacent digit (or `,`/`.` before); scores `a-b` with no adjacent digit; `exclude` strings masked first | `src/evaluation/auto_grader.py` | ✓ |
| Score in either order | handled by the **aliases** (both orders are listed per fact), not by a grader rule | `scripts/build_synthetic_facts.py` | ✓ wording ok ("matches in either team order") |
| Citation metrics | claim-level; only inline citations count; precision = pairs labelled ≥ threshold / pairs; recall = claims with ≥ 1 pair ≥ threshold / claims (uncited claims count); micro-averaged; strict threshold 2, lenient 1 | `src/evaluation/citation_metrics.py`, `CITATION_GUIDE.md` | ✓ |
| Pilot | A and B labelled the same seeded pilot form independently | `benchmark/annotations/citations/v1/pilot/` | ✓ |

## 5. Statistics

| Claim | What the code does | Source | Status |
|---|---|---|---|
| Majority label | correct in more than half of the runs (2 of 3) | `evaluate_synthetic.py` | ✓ |
| Wilson CI | z = 1.95996, on majority labels | `wilson` | ✓ |
| McNemar | exact two-sided binomial on discordant questions | `mcnemar_exact` | ✓ |
| Fisher | `scipy.stats.fisher_exact`, two-sided, on majority counts of two cells | `evaluate_synthetic.py` | ✓ |
| Holm | step-down within each family; the primary comparison is excluded from adjustment | `evaluate_synthetic.py` | ✓ |
| Repeats | 3 runs per configuration; deviation of Syn1 (second rerun) in `benchmark/synthetic/PREREGISTRATION.md` | config `failed_runs` | ✓ |

## 6. Edits to make in the drafts (summary)

1. `data.tex`: v1 windows are cut within sections; "no indication of its article" refers to the indexed text only
   (the prompt carries chunk and article IDs).
2. `systems.tex` (Dense): add the 256-word-piece limit and the share of truncated chunks; mention in Limitations.
3. `systems.tex` (Generator): retries also cover malformed/truncated JSON; citation-rule violations are not retried.
4. `systems.tex` (RAG-V2): sub-questions identical to the original are dropped; k = 10 was chosen to match V2's HW2 mean
   of 10.2 passages (not the 10.6 in the config comment); the same-budget comparison is in NUMBERS.md §3 ("RAG-V2 vs hybrid top-n at the same budget").
