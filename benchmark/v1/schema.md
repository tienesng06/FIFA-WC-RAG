# V1 Benchmark — Single-Fact Questions

This directory contains the **V1 evaluation benchmark** for the RAG FIFA World Cup project.

## Schema

Each benchmark item is a JSON object with the following fields:

```json
{
  "id":                    "v1_001",
  "question":              "Which team won the 2022 FIFA World Cup?",
  "question_type":         "champion",
  "gold_answer":           "Argentina",
  "gold_doc_ids":          ["2022_FIFA_World_Cup"],
  "gold_chunk_ids":        ["2022_FIFA_World_Cup__0003"],
  "gold_supporting_text":  "Argentina won the 2022 FIFA World Cup..."
}
```

## Question Types

| Type | Description |
|------|-------------|
| `champion` | Tournament winner |
| `runner_up` | Runner-up / finalist |
| `host` | Host country or city |
| `venue` | Final match venue |
| `score` | Final score or match result |
| `award` | Individual award (Golden Boot, Golden Ball, etc.) |
| `statistic` | Tournament statistics |

## Files

| File | Description |
|------|-------------|
| `questions.jsonl` | Benchmark questions (to be created in Phase 2) |
| `schema.md` | This file |

## Target Size

Aim for **at least 10 questions per category** (≥ 70 total items).
