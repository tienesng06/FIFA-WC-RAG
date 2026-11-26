# Synthetic benchmark: pre-registration

Written 2026-11-25 and committed **before any run on this benchmark**. Anything changed after the first
run is listed under "Deviations" at the end, with the reason and date.

## 1. Purpose

The hand-written benchmarks (V1: 30 questions, V2: 20) are too small to separate configurations
statistically: the corpus effect on them is +6/−1 and +5/−1 questions, with p = 0.125 and 0.219
(exact McNemar). The synthetic set is generated from an independent reference table and graded
automatically, so it can be large and needs no manual labels. It is reported **separately** from the
50 hand-written questions.

## 2. Frozen inputs

| Input | Value |
|---|---|
| Facts (reviewed by B, 2026-11-20) | `benchmark/synthetic/facts.json`, sha256 `4f3cf0cb115a…` |
| Questions | `benchmark/synthetic/questions.json`, sha256 `895dec6ed265…` (`design_version: synthetic-questions-1`) |
| Gold evidence per question | `benchmark/synthetic/gold_evidence.json`, sha256 `e8308c0ec740…`; resolved to `benchmark/resolved/{v1,v1.1}/synthetic/` |
| Corpus v1 / v1.1 chunks | sha256 `809ca7299ef0…` / `8dc776a4587b…` |
| Generator | `dsv4flash` = deepseek-v4-flash, temperature 0.0, prompt `rag-v1-001` |
| RAG V2 decomposer | `query-decomposition-v2-002`, at most 4 sub-questions, original question included, no evidence cap (`configs/rag_v2.yaml`) |
| Retrievers | BM25 (k1 1.5, b 0.75); Dense all-MiniLM-L6-v2; Hybrid RRF (rrf_k 60, candidate_k 50) (`configs/retrieval.yaml`) |
| Grader | `src/evaluation/auto_grader.py`, version `auto-grade-1`, sha256 `5e05263e1a52…` |
| Scorer and comparisons | `scripts/evaluate_synthetic.py`, `configs/eval_synthetic.yaml` |

## 3. Questions

Built by `python -m scripts.build_synthetic_questions` (seed 2026; no LLM).

- **Facts.** 149 facts from `benchmark/annotations/reference_facts.json` (22 tournaments, 1930–2022).
  The fact "2014 Golden Ball" is stated in neither corpus and is excluded, which leaves 148.
- **Single-fact questions (148).** These cover nine types: champion, host, runner-up, final score, total
  goals, Golden Ball, Golden Boot (1982+), top scorer (before 1982) and Golden Glove.
  - Each type has two or three neutral templates. Each question takes its template from
    `random.Random("2026:<question id>")`.
  - Templates never use an infobox label: "Champions", "Runners-up", "Host country", "Goals scored",
    "Top scorer", "Best player" or "Best goalkeeper". The builder refuses any question that contains one.
  - Award names (Golden Ball / Boot / Glove, Lev Yashin Award) are part of what is asked, so questions keep them.
- **Composite questions (40).** Each needs two facts and is correct only if both are answered.
  - `multi_document` (20): the same fact type for two tournaments.
  - `multi_fact` (20): two fact types for one tournament: host + champion, champion + runner-up,
    champion + final score, total goals + Golden Boot / top scorer, or champion + Golden Ball.
  - The two facts of a pair never share an answer string.
- **Strata.** A fact is `both` when a sentence in each corpus states it explicitly, and `v1.1-only` when
  only v1.1 states it (rule: `facts.json` → `criterion`). A composite is `both` only if both of its facts are.

| | both | v1.1-only |
|---|---:|---:|
| single | 135 | 13 |
| composite | 36 | 4 |

## 4. Grading (`auto-grade-1`)

Each question has `answer_parts`, a list of parts, and each part is a list of accepted strings.
Before matching, the grader removes inline citations, folds accents and case, and unifies dashes.

- **correct:** every part is matched.
- **partial:** some parts, but not all, are matched.
- **incorrect:** no part is matched.
- **abstained:** the answer is exactly the abstention string.
- **error:** the pipeline returned an error. Errors count as not correct.

How strings match:

- **Scores** match in either team order, with no digit on either side.
- **Numbers** must have no digit, comma or decimal point next to them.
- **Names** match at word boundaries. `exclude` strings are masked before matching, so "West Germany"
  does not count as the answer "Germany".
- **Final scores** require the score after extra time. The shoot-out result is not required.

**Known limit.** A hedged answer that names the right entity together with a wrong one is still graded
correct. To measure this, one random sample of 60 graded answers (seed 2026, drawn from all step 3 runs)
is labelled by hand: Claude drafts the labels and Member B reviews them. Agreement with the grader is
reported. The grader is **not** changed after the runs unless the audit finds a bug; any such change is
recorded as a deviation, and results are reported with both versions.

## 5. Runs

Every run uses the same question file and generator settings, with 3 runs per configuration.
Retrieval is deterministic, so the repeats measure generator and decomposer variation, not sample size.

| Step | Configuration | Corpora | Runs |
|---|---|---|---:|
| 3 | RAG V1, hybrid, k = 5 | v1, v1.1 | 3 + 3 |
| 3 | RAG V1, hybrid, k = 10 | v1, v1.1 | 3 + 3 |
| 3 | RAG V2, hybrid, top-5 per query | v1, v1.1 | 3 + 3 |
| 4 (Exp 1) | RAG V1, hybrid, k = 3 and k = 15 (k = 5 and 10 reused from step 3) | v1.1 | 3 + 3 |
| 4 (Exp 2) | RAG V1, BM25 and Dense, k = 5 (Hybrid reused from step 3) | v1.1 | 3 + 3 |

Rules for running:

- **Command:** `python -m scripts.run_rag --pipeline <v1|v2> --benchmark benchmark/synthetic/questions.json
  --retriever <r> --model dsv4flash --top-k <k> --corpus-version <c>`.
- **Order:** runs of the same configuration are started one after another; different configurations may
  run in parallel.
- **Failed runs:** a run that stops before the end, or that has errors on more than 5% of its questions,
  is rerun once. The failed run is kept and listed in the report.
- **Time budget (Exp 2):** if time runs short, Exp 2 drops to **1 run per retriever**, rather than being
  skipped. The report must then say that Exp 2 has one run per configuration.

## 6. Hypotheses and analysis

The unit of analysis is the question. Each question gets a per-configuration **majority label**: correct
in more than half of its runs. Paired comparisons use the exact two-sided McNemar test on these labels.

- **Primary (H1).** On single-fact questions in stratum `both` (n = 135), RAG V1 k = 5 is more often
  correct on corpus v1.1 than on v1. The test is two-sided at α = 0.05, with no adjustment because it is
  the only primary test.
- **Secondary.** These are reported with unadjusted p and a Holm adjustment inside each family
  (`configs/eval_synthetic.yaml`):
  - **corpus:** the v1 vs v1.1 contrast for V1 k5 (composites), V1 k10 and V2, each on single/both and
    composite/both;
  - **pipeline:** V2 vs V1 k10 on each corpus (equal passage budget, as in Week 7);
  - **k** (Exp 1): k = 3, 10 and 15, each against k = 5 on v1.1;
  - **retriever** (Exp 2): BM25 vs Hybrid, Dense vs Hybrid, and Dense vs BM25 at k = 5 on v1.1.
- **Descriptive only:**
  - **Stratum `v1.1-only`.** v1 is expected to fail here, so this stratum shows how much coverage v1.1
    gains, not how well the two corpora retrieve the same facts.
  - **Composites** for every family.
  - **Per-type accuracy, abstention and partial rates.**
  - **Evidence coverage:** the share of needed facts with a satisfying chunk in the evidence, and the
    share of questions with every needed fact covered.
- **Reported for every cell:** accuracy as mean (min–max) over runs; majority accuracy with a Wilson 95%
  interval; the discordant counts and p of each comparison.
- **Expected power.** With about 135 paired questions, a difference of about 15 points is detectable at
  α = 0.05 with power 0.8, based on the estimate of the earlier analysis (about 85 questions needed for 15 points).
  Smaller differences may not reach significance and are reported as such.

## 7. Limitations known in advance

- Questions are generated from templates, so they are more uniform than real user questions.
- The facts come from one reference table. The table was reviewed, but it is not an official source.
- Questions are about the facts both corpora were checked against. Questions that need something other
  than these nine fact types are not covered.
- Corpus v1.1 is a 2026 Wikipedia revision, while v1 is an older Kaggle dump. They differ in content as
  well as in chunking, and there is no chunking-only ablation.
- The same model (deepseek-v4-flash) generates every answer. Results may not transfer to other models.

## Deviations

1. **Second rerun for three configurations (2026-11-26).** The first launch (2026-11-25 16:36) ran all 10
   configurations at once.
   - **First launch:** 11 runs failed under the registered rule. The causes were DeepSeek 402 (insufficient
     balance), 429 (more than 5 concurrent requests), and one run-ID collision between the two V2 configurations.
   - **First reruns:** these were made once, as registered, with at most 4 processes.
   - **What went wrong in the reruns:** the laptop went to sleep during them. Three reruns then exceeded 5%
     errors: V2 @v1 (17), V2 @v1.1 (17) and Dense k5 @v1.1 (34), all `APIConnectionError`. One process hung,
     so V1 k10 @v1, k3 @v1.1 and k15 @v1.1 never started.
   - **Second reruns:** the three failed configurations were rerun a second time, and the three that never
     started were run for the first time.
   - **Bookkeeping:** every failed run is kept in `outputs/predictions/_failed_synthetic/` and listed under
     `failed_runs` in `configs/eval_synthetic.yaml`.
   - **Effect on results:** none. Retrieval is deterministic, and the failures came from the infrastructure,
     not from the answers.
