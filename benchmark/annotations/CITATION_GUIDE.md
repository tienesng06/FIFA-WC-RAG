# Citation annotation guide (claim level)

Version `citation-claims-1`. Used by `src/evaluation/citation_metrics.py` and
`scripts/run_error_analysis.py`.

Citation quality cannot be read off `gold_passages`: they say which chunks
*could* answer the question, not whether a passage the model cited supports
the sentence it is attached to. Annotators therefore label every claim in a
generated answer against the passages cited for it.

## What is annotated

One file per prediction run in `benchmark/annotations/citations/<corpus>/<run_id>.json`.
The prediction file itself is gitignored, so each annotation item copies the
answer text, and the file records `predictions_sha256`; the scorer refuses to
run if the predictions changed after annotation.

```json
{
  "schema_version": "citation-claims-1",
  "run_id": "20261030-194900_v1_bm25_k5",
  "predictions_sha256": "…",
  "annotator": "B",
  "review_status": "reviewed",
  "items": [
    {
      "question_id": "v1_001",
      "answer": "Uruguay won the 1930 FIFA World Cup, defeating Argentina 4–2 in the final. [1930_FIFA_World_Cup_chunk_001]",
      "answer_label": "correct",
      "claims": [
        {"claim": "Uruguay won the 1930 FIFA World Cup.",
         "citations": ["1930_FIFA_World_Cup_chunk_001"],
         "support": {"1930_FIFA_World_Cup_chunk_001": 2}},
        {"claim": "Uruguay defeated Argentina 4–2 in the 1930 final.",
         "citations": ["1930_FIFA_World_Cup_chunk_001"],
         "support": {"1930_FIFA_World_Cup_chunk_001": 2}}
      ],
      "notes": ""
    }
  ]
}
```

## Procedure

Annotate from the answer, the cited passages' text, and the benchmark question.
Do not look at retrieval scores or at the other annotator's labels.

1. **Answer label** — judge the answer against `gold_answer` / `accepted_answers`:
   - `correct`: states the gold answer (any accepted form); extra true details allowed.
   - `partial`: gives part of the answer or a less specific answer (city instead
     of stadium) without contradicting the gold answer, including hedged answers.
   - `incorrect`: commits to a wrong answer.
   - `abstained`: the answer is exactly the abstention string
     `Cannot be determined from the given evidence.`
   - `error`: the prediction has `status = "error"`.
2. **Split into claims** — one claim per atomic, checkable fact. Split
   coordinated facts ("won the title, beating Italy 4–1" → winner; final score).
   Do not split a fact that only reads as one unit (a team and its score in one
   match). Rewrite each claim as a standalone sentence. Statements about the
   evidence itself ("the evidence does not specify …") are not claims.
3. **Attach citations** — a claim's citations are the inline `[chunk_id]`
   markers at the end of its sentence (or clause, when markers sit mid-sentence).
   Markers apply to every claim in the sentence they close. Chunk IDs that appear
   only in the JSON `citations` field, not inline, do not count: leave the
   claim's `citations` empty and explain in `notes`.
4. **Label support** — for each cited passage, judge support for that claim only:
   - `2` fully supports: the passage states or directly entails every part of the claim.
   - `1` partially supports: it supports some part (e.g. the city but not the
     stadium) or needs an unstated but plausible inference.
   - `0` does not support: unrelated, contradicts, or about a different tournament.

   Document context counts: an award list chunk from the 1970 article supports
   "… at the 1970 World Cup". Evidence from another tournament's article counts
   when it states the fact explicitly (same rule as `acceptable_passages`).

## Metrics

With threshold `t` (strict `t = 2`, lenient `t = 1`):

- **Citation precision** = (claim, cited passage) pairs labelled ≥ t ÷ all pairs.
- **Citation recall** = claims with at least one citation labelled ≥ t ÷ all claims.
  Uncited claims count in the denominator.

Both are micro-averaged over the run; per-question (macro) values are also
reported. Abstentions and errors have no claims: they are excluded from both
metrics and reported as counts, so a run cannot raise its citation scores by
abstaining without that being visible.

Per-answer citation label used in the cross-table: `fully_supported` (every
claim covered and every pair = 2), `partially_supported` (some pair ≥ 1 but not
fully), `unsupported` (all pairs 0), `uncited` (claims but no citations),
`no_claims`.

## Double annotation

1. Generate the shared pilot form: `python scripts/run_error_analysis.py --make-pilot 10`.
   It samples answered and abstained items across runs with a fixed seed
   (`error_analysis.pilot_seed` in `configs/eval.yaml`).
2. A and B fill copies of the form independently
   (`pilot/pilot_seed2026_A.json`, `pilot/pilot_seed2026_B.json`).
3. Compare with `citation_metrics.annotation_agreement`: it reports answer-label
   and support agreement with Cohen's kappa, and lists questions where the two
   annotators split claims differently. Resolve segmentation first, then labels.
4. Record resolved rules here, then annotate the remaining items. Set
   `review_status` to `reviewed` once a human has checked every item.

## V2 rules (benchmark V2, proposed 2026-11-17 by B; A to confirm)

Annotations for V2-benchmark runs live in `benchmark/annotations/citations/v2/`.

- **Derived claims.** A count, sum, difference or comparison that the answer
  computes from cited facts ("three of the four", "a difference of two goals",
  "Mbappé scored more") is not a separate claim. The underlying facts are the
  claims; whether the computation is right is judged only in `answer_label`.
  Reason: no single passage states a derived value, so as a claim it could
  never be fully supported, even when every fact behind it is.
- **Partial counts are incorrect.** An aggregation answer that commits to a
  wrong number because some evidence was missing ("two" when gold is 3) is
  `incorrect`, not `partial`.
- **Chunk boundaries.** If a cited chunk starts mid-sentence and the claim's
  subject is only in the previous chunk, label the pair `1`.
