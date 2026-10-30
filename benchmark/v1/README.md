# V1 Benchmark — Single-Fact Questions

V1 contains 30 manually curated questions about facts that should normally be
answerable from one World Cup document and one supporting passage.

## Categories

There are five questions in each category:

- `champion`: champion or runner-up facts
- `host`: host country or host countries
- `venue`: final venue
- `score`: final score or match result
- `award`: individual tournament awards
- `statistic`: tournament statistics or records

## Item schema

Each item in `questions.json` uses this schema:

```json
{
  "id": "v1_001",
  "question": "Which team won the 2022 FIFA World Cup?",
  "question_type": "champion",
  "gold_answer": "Argentina",
  "accepted_answers": ["Argentina"],
  "gold_documents": ["2022_FIFA_World_Cup"],
  "gold_passages": ["2022_FIFA_World_Cup_chunk_037"],
  "acceptable_passages": ["2022_FIFA_World_Cup_chunk_037", "2022_FIFA_World_Cup_chunk_001", "2026_FIFA_World_Cup_chunk_001", "..."],
  "num_hops": 1,
  "notes": ""
}
```

Field requirements:

- `gold_answer` is the canonical answer used for reporting.
- `accepted_answers` contains equivalent forms, such as `USA` and `United States`.
- `gold_documents` and `gold_passages` are always arrays, even for one document or passage.
- Every passage ID must exactly match a `chunk_id` in `data/processed/chunks.jsonl`.
- `gold_passages` is the primary supporting passage. `acceptable_passages` lists
  every chunk that on its own explicitly states the answer, including the gold
  passage and chunks from other documents. The passages are alternatives: any
  one of them is sufficient evidence, so V1 Recall@k/MRR should count a hit on
  any acceptable passage. Do not use this field as an all-support set.
- The acceptance criterion, the verbatim supporting quote for each acceptable
  passage, and rejected candidates with reasons are recorded in
  `benchmark/annotations/v1_acceptable_passages.json`.
- `num_hops` is `1` for V1 questions.
- `notes` records answer aliases, formatting rules, or special interpretation details.

## Annotation rules

Questions and annotations must be created independently of RAG predictions. Use
the fixed corpus directly to determine the answer and supporting evidence.

For each item, verify that:

1. The question is answerable from the fixed corpus.
2. The canonical answer is supported by the cited passage.
3. Every `gold_passages` entry belongs to a document listed in `gold_documents`
   (`acceptable_passages` may come from other documents).
4. Accepted aliases do not introduce unsupported answers.

## File

```text
benchmark/v1/questions.json
```
# Benchmark V1

`questions.json` is the frozen V1 benchmark. Do not edit its questions or gold
annotations as part of corpus migrations.

An optional evidence field may be added in future benchmark revisions:

```json
"gold_evidence": [
  {"doc_id": "...", "section": "...", "quote": "...", "corpus_version": "v1"}
]
```

Each quote should be copied verbatim from the stated document and corpus
version. Existing questions without `gold_evidence` remain valid.
# Benchmark V1

`questions.json` is the frozen V1 benchmark. Do not edit its questions or gold
annotations as part of corpus migrations.

An optional evidence field may be added in future benchmark revisions:

```json
"gold_evidence": [
  {"doc_id": "...", "section": "...", "quote": "...", "corpus_version": "v1"}
]
```

Each quote should be copied verbatim from the stated document and corpus
version. Existing questions without `gold_evidence` remain valid.

## Revisions

Runs record the benchmark file's SHA-256 in `run_manifest.json`, which
identifies the revision a prediction run used.

- **v1-r1** — initial frozen benchmark (SHA-256 `02dce21e…`).
- **v1-r2** (2026-10-30, corpus v1) — added `acceptable_passages` to all 30
  items after a corpus-wide search and manual review (127 passages). A smoke
  test showed correct, supported answers citing introduction chunks that the
  single gold passage did not cover, so retrieval metrics would have counted
  them as misses. Corrected `v1_001` `gold_passages` from
  `1930_FIFA_World_Cup_chunk_017` (no winner statement) to `chunk_018`.
  Questions, answers, and `gold_documents` are unchanged. No evaluation had
  been run on v1-r1.
