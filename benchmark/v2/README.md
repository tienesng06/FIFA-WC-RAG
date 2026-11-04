# V2 Benchmark — Compositional and Multi-Hop Questions

V2 contains 20 manually curated compositional questions. Each category has
five questions and is designed to require more evidence synthesis than V1.

## Categories

### `multi_document`

The answer requires evidence from at least two documents, but does not require
an intermediate fact to identify the next retrieval target.

### `comparison`

The answer compares values from two or more tournaments, teams, players, or
matches. The comparison or arithmetic must be supported by the cited passages.

### `multi_hop`

The question requires an intermediate fact. The result of an earlier hop is
used to identify or retrieve the evidence needed for a later hop.

### `aggregation`

The answer requires counting, grouping, ranking, or combining evidence across
multiple records or documents.

If a question appears to fit multiple categories, assign the category that
represents its main reasoning operation and explain the choice in `notes`.

## Item schema

Each item in `questions.json` uses this schema:

```json
{
  "id": "v2_001",
  "question": "Which countries hosted the 2002 and 2014 FIFA World Cups?",
  "question_type": "multi_document",
  "gold_answer": "South Korea and Japan hosted 2002; Brazil hosted 2014",
  "accepted_answers": [
    "South Korea and Japan hosted 2002; Brazil hosted 2014",
    "2002: South Korea and Japan; 2014: Brazil"
  ],
  "gold_documents": [
    "2002_FIFA_World_Cup",
    "2014_FIFA_World_Cup"
  ],
  "gold_passages": [
    "2002_FIFA_World_Cup_chunk_001",
    "2014_FIFA_World_Cup_chunk_001"
  ],
  "num_hops": 1,
  "notes": ""
}
```

Field requirements:

- `gold_answer` is the canonical answer used for reporting.
- `accepted_answers` contains valid equivalent forms and should include the canonical answer.
- `gold_documents` and `gold_passages` are always arrays.
- `gold_passages` must contain every passage needed to derive the answer, not only the final answer passage.
- Every passage ID must exactly match a `chunk_id` in `data/processed/chunks.jsonl`.
- `num_hops` is at least `2` for `multi_hop` questions. Direct multi-document, comparison, and aggregation questions may use `1` when no intermediate retrieval step is required.
- `notes` records calculation details, aliases, category decisions, or evidence-set interpretation.

## Hop-count rule

Count the reasoning steps needed to move from the question to the answer. For
example:

```text
Identify the host of tournament X → use that fact to identify tournament Y → retrieve Y's winner
num_hops = 2
```

## Annotation and review rules

Annotations must be created independently of RAG predictions. Use the fixed
corpus directly.

For every item, verify that:

1. The question is answerable from the corpus.
2. The category matches the main reasoning operation.
3. The canonical answer and accepted aliases are correct.
4. All supporting documents and passages are listed.
5. The `num_hops` value follows the hop-count rule.

## File

```text
benchmark/v2/questions.json
```
# Benchmark V2

`questions.json` is the frozen V2 benchmark. Do not edit its questions or gold
annotations as part of corpus migrations.

An optional evidence field may be added in future benchmark revisions:

```json
"gold_evidence": [
  {"doc_id": "...", "section": "...", "quote": "...", "corpus_version": "v1"}
]
```

Use one entry for each source quote needed to support the answer. Each quote
should be copied verbatim from the stated document and corpus version. Existing
questions without `gold_evidence` remain valid.
