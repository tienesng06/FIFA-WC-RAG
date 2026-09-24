# V2 Benchmark — Compositional & Multi-Hop Questions

This directory contains the **V2 evaluation benchmark** for the RAG FIFA World Cup project.

## Schema

Same base schema as V1, with additional fields:

```json
{
  "id":                    "v2_001",
  "question":              "Which countries hosted a World Cup before winning one for the first time?",
  "question_type":         "multi_document",
  "complexity":            "multi_document",
  "n_hops":                2,
  "gold_answer":           "Uruguay (1930 host, 1930 champion); ...",
  "gold_doc_ids":          ["1930_FIFA_World_Cup", "Uruguay_national_football_team"],
  "gold_chunk_ids":        ["1930_FIFA_World_Cup__0001", "Uruguay_national_football_team__0005"],
  "gold_supporting_text":  "...",
  "intermediate_facts":    ["Uruguay hosted in 1930", "Uruguay won in 1930"]
}
```

## Question Categories

| Category | `complexity` value | Description |
|----------|--------------------|-------------|
| Multi-document | `multi_document` | Evidence from multiple pages |
| Comparison | `comparison` | Compare facts across tournaments |
| Multi-hop | `multi_hop` | Intermediate fact required |
| Aggregation | `aggregation` | Aggregate over many events |

## Files

| File | Description |
|------|-------------|
| `questions.jsonl` | Benchmark questions (to be created in Phase 2) |
| `schema.md` | This file |

## Target Size

Aim for **at least 10 questions per category** (≥ 40 total items).
