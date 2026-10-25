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
  "num_hops": 1,
  "notes": ""
}
```

Field requirements:

- `gold_answer` is the canonical answer used for reporting.
- `accepted_answers` contains equivalent forms, such as `USA` and `United States`.
- `gold_documents` and `gold_passages` are always arrays, even for one document or passage.
- Every passage ID must exactly match a `chunk_id` in `data/processed/chunks.jsonl`.
- `num_hops` is `1` for V1 questions.
- `notes` records answer aliases, formatting rules, or special interpretation details.

## Annotation rules

Questions and annotations must be created independently of RAG predictions. Use
the fixed corpus directly to determine the answer and supporting evidence.

For each item, verify that:

1. The question is answerable from the fixed corpus.
2. The canonical answer is supported by the cited passage.
3. Every cited passage belongs to a document listed in `gold_documents`.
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
