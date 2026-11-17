# Corpus v1.1: structured Wikipedia content, contextual chunks, remapped gold

Status: **built; audited (no open conversion errors); gold remapped to v1.1 (reviewed); retrieval compared; RAG on v1.1 run, scored and reviewed: see `rag/README.md`.**
This is a local experiment and has not been pushed.

## What changed relative to v1

| | v1 (Kaggle) | v1.1 |
|---|---|---|
| Source | Kaggle plain-text dump of 23 articles | Same 23 article titles fetched on 2026-11-17 via MediaWiki `action=parse`; revision IDs in `manifests/corpus_v1.1_sources.json` |
| Infobox | dropped | `<title> – Key: value.` lines (host, champions, runners-up, goals scored, attendance, …) |
| Tables | dropped or flattened | one line per row, `Column: value; …`; row and column spans expanded; header rows repeated mid-table (award tables) handled |
| Match boxes | dropped | one line per match: `<title> – <stage> match on <date>: A x–y B. Goals – …. Penalties: A p–q B (takers …). Winner: …. Venue: …. Attendance: ….` (661 matches) |
| Goal-scorer lists | names under a separate "N goals" line | `N goals: Name`, `Own goals: Name (against …)` |
| Chunking | 400-token windows, 50-token overlap; can start mid-word | whole lines (paragraph, table row, match) up to 400 tokens; longer lines split at sentences; about 50 tokens of overlap |
| Chunk header | none | `<page title> — <section path>` on every chunk |
| Size | 728 chunks, 141k tokens | 1,370 chunks, 349k tokens, median 276 tokens |

Code and configuration:

- `src/corpus/wiki_html.py`: converts the article HTML.
- `WikipediaLoader(api: parse)`: snapshots the raw HTML with a SHA-256, resumes an interrupted fetch, and honours
  `Retry-After` on HTTP 429.
- `DocumentChunker(strategy="sentences", context_header=True)`.
- Config: `configs/corpus_v1_1.yaml`. Its `snapshot_dir` points to the saved snapshot, so rebuilds run offline.
- The defaults are unchanged: rebuilding v1 with the new code reproduces all 728 v1 chunks exactly.

## Data audit

`python -m scripts.audit_corpus --corpus-version v1.1` checks every structured line. Report:
`audit/audit_v1.1.md`. The reference table `benchmark/annotations/reference_facts.json` covers hosts, champion,
runner-up, final score, total goals and Golden Ball/Boot/Glove for 1930–2022. It was compiled independently of
both corpora and is a draft that needs review.

| Check | Items checked | Open issues |
|---|---:|---:|
| A. listed goals = score (match lines) | 609 (the other 51 are 0–0) | 0 |
| A. winner clause agrees with the score (finals) | 22 | 0 |
| B. standings: Pld = W+D+L, GD = GF−GA, Pts = 2 or 3 × W + D | 1,059 rows | 0 |
| C. infobox Champions / Runners-up = final's winner / loser | 22 finals | 0 |
| D. award lines (Golden Ball/Boot/Glove, Yashin) = reference winner | 24 lines | 0 |
| D. infobox Best player / Best goalkeeper / Top scorer = reference award | 40 fields | 0 |
| E. goal-scorer list total = tournament goals | 21 lists | 0 (1 acknowledged) |
| F. infobox host, champion, runner-up, goals; final score = reference | 22 tournaments | 0 |
| G. residue (footnote digits after award names, BOM, duplicated words) | all lines | 0 (3 acknowledged) |

**Errors the audit and gold work found, all fixed in the converter:**

| Error | Example of the wrong text | Fix |
|---|---|---|
| Award table headers repeated mid-table | "Golden Ball: Kylian Mbappé 8 goals" (it is the Golden Boot) | every header row relabels the rows below it |
| Shoot-out takers read as scorers | 2022 final "Goals – Argentina: …; Messi; Dybala; Paredes …" | rows after "Penalties" become `Penalties: A 4–2 B (takers …)` |
| Location-map cells in venue tables | "Berlin: Gelsenkirchen", "Johannesburg: Port Elizabeth" | map cells blanked with spans kept; header = row whose non-empty cells are headers |
| Tables nested in a cell | 2006 base camps flattened into one string | nested tables linearized separately ("Team: Angola; City: Celle.") |
| Full-width title row used as column name | "Teams listed by FIFA ranking … – Country: Brazil" | title row becomes a prefix ("… — Rank: 1; Country: Brazil.") |
| Bare footnote mark kept | "Golden Ball: Oliver Kahn 1" | `<sup>` marks dropped when a note after the table starts with the same mark |
| "Own goals" heading without a number | "Ruud Krol (for Bulgaria)" reads as a scorer line | `Own goals: …` |
| Score order is home–away | "Brazil 0–3 France" is easy to misread | match lines add `Winner: France.` / `Winner: Argentina (4–2 on penalties).` |
| Long match line split across chunks | 2022 final cut after the score | lines that fit stay whole |

**Acknowledged, not conversion errors:**

- The 1966 scorer list sums to 90 while the match boxes give the official 89. Wikipedia itself credits Banishevskiy
  with 2 goals in the list and 1 in the match boxes, and this is left as in the source.
- "Lang Lang", "Waka Waka" and "Hayya Hayya" are real names.

**Benchmark answers vs reference:** all champion, host, final-score and award gold answers of benchmark V1 match the
reference. The arithmetic in the V2 gold answers (goal totals, differences, counts) was checked against the same
facts.

**Not covered by automatic checks:**

- Prose paragraphs are Wikipedia text as fetched.
- Venue, squad, discipline and broadcasting tables were reviewed by sampling only.
- The 2026 tournament has no independent reference.

## Gold remapping (benchmark files unchanged)

The gold evidence is defined per fact, independent of any corpus.

- `benchmark/annotations/gold_evidence/v1.json` and `v2.json` (schema `gold-evidence-2`, **draft, needs review**) list,
  per question, each needed fact with verbatim alternative quotes.
- A chunk satisfies a fact when it contains one of the fact's quotes in the quote's article.
- V1 has 30 facts (one per question). Its quotes are the reviewed `acceptable_passages` quotes plus one structured
  line where v1.1 has one: infobox Champions or Host country, the final's match line, labelled award lines, and
  Attendance or Goals scored. Infobox "Top scorer", "Best player" and "Best goalkeeper" lines are rejected for award
  questions, following the existing V1 rule.
- V2 has 54 facts, written from each question's gold answer and notes.

`python -m scripts.resolve_gold --benchmark benchmark/<b>/questions.json --evidence
benchmark/annotations/gold_evidence/<b>.json --corpus-version <c> --out benchmark/resolved/<c>/<b>` writes the benchmark
with three fields:

- `gold_passage_groups`: one group of satisfying chunks per fact. All-support means every group is hit.
- `gold_passages`: one representative chunk per fact.
- `acceptable_passages`: every satisfying chunk.

It also writes `resolution.json`.

All 84 facts resolve in both corpora. Checks against the original gold:

- **V1 on corpus v1:** the groups equal the original `acceptable_passages` for all 30 questions.
- **V2 on corpus v1:** the groups contain every original gold passage except three, each dropped deliberately:
  - 2002 chunk_020 does not state the 2–0 score;
  - 2018 chunk_002 is an award list;
  - 2022 chunk_037 is a match report cut before the result.
  - The groups also accept 44 more chunks that state the same facts, for example tournament overview chunks. This is
    the narrow-gold problem found in Week 7.
- `scripts/evaluate_v2.py` scores groups when they are present. The Week 7 per-question scores are reproduced exactly.

## Retrieval with the remapped gold (no LLM calls)

Command: `python -m scripts.compare_corpus_coverage --proxy-facts benchmark/annotations/v2_answer_facts.json
--decomposition <three V2 runs>`. Full tables are in `coverage/`.

**Validation:** on corpus v1, Recall@5 on benchmark V1 is BM25 0.70, Dense 0.77 and Hybrid 0.77, identical to
Weeks 5–6.

| Benchmark | Retrieval | k | v1: facts found | v1: all facts | v1.1: facts found | v1.1: all facts |
|---|---|---:|---:|---:|---:|---:|
| V1 (30) | hybrid | 5 | 0.77 | 0.77 | **0.93** | **0.93** |
| V1 (30) | hybrid | 10 | 0.80 | 0.80 | **1.00** | **1.00** |
| V1 (30) | dense | 10 | 0.83 | 0.83 | **0.97** | **0.97** |
| V1 (30) | bm25 | 5 | **0.70** | **0.70** | 0.67 | 0.67 |
| V2 (20) | hybrid, original question | 5 | 0.61 | 0.40 | **0.68** | **0.45** |
| V2 (20) | hybrid, original question | 10 | 0.72 | 0.60 | **0.78** | 0.60 |
| V2 (20) | hybrid + decomposition (V2 queries, top-5 each; mean of 3 runs) | 5/query | 0.70 | 0.52 | **0.85** | **0.65** |

**Reading:**

- **Single-fact questions (benchmark V1) gain the most.** With hybrid, v1.1 finds the evidence for 28 of 30 questions
  in the top 5 (v1: 23) and for all 30 in the top 10.
- **Compositional questions (V2) gain most when combined with decomposition.** Retrieved facts rise from 70% to 85%,
  and fully supported questions from 52% to 65%. With one query per multi-tournament question the gain is small
  (all facts: 0.40 → 0.45 at k = 5; 0.60 → 0.60 at k = 10).
- **BM25 alone and dense on V2 do not improve or get slightly worse.** v1.1 has about twice as many chunks, and many
  are table rows that share terms across tournaments.
- The regex proxy (`--proxy-facts`) points the same way as the gold.

**Caveats:**

- The gold evidence files are drafts and need review (see below).
- v1.1 changes content and chunking together. A chunking-only ablation on the Kaggle text (`strategy: sentences`,
  `context_header: true`) would separate the two.

## Next steps

1. ~~Review the answer labels~~: done 2026-11-17 by Member B, with no label changed.
2. **Results:** `rag/README.md`. On benchmark V1, correct answers rise from 23 to 28 of 30. On benchmark V2, V2 rises
   from 11.3 to 14.7 and V1 k10 from 11.3 to 14.0 of 20.
3. **Follow-ups suggested by the errors:**
   - reword v2_018 ("final matches");
   - rank the final's chunk above "Match for third place";
   - reduce section-header weight for words such as "Host";
   - optionally, run a chunking-only ablation to separate content from chunking effects.
