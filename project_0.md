# Project Guide: Evaluating Retrieval-Augmented Generation for FIFA World Cup Question Answering

## 1. Title

**Evaluating Retrieval-Augmented Generation for FIFA World Cup Question Answering: From Single-Fact Retrieval to Multi-Hop Evidence Synthesis**

Alternative shorter title:

**A Citation-Aware RAG System for FIFA World Cup Question Answering**

---

## 2. Goal

The goal of this project is to design, implement, and systematically evaluate a Retrieval-Augmented Generation (RAG) system that answers natural-language questions about FIFA World Cup history using a fixed Wikipedia-based knowledge corpus.

The project should not focus only on building a working RAG application. Its main research objective is to study **how retrieval quality, question complexity, and evidence synthesis affect answer correctness and citation quality**.

### Main research questions

**RQ1.** How accurately can a standard RAG pipeline answer single-fact questions about FIFA World Cup history when the answer is contained in one retrieved passage?

**RQ2.** How does the performance of the RAG pipeline change when questions require information from multiple passages or documents?

**RQ3.** Which retrieval strategy provides the best trade-off between retrieval quality and system complexity for this domain?

Possible comparison:

- lexical retrieval such as BM25;
- dense embedding retrieval;
- optional hybrid retrieval;
- optional reranking of the retrieved candidates.

**RQ4.** How strongly is retrieval quality related to downstream answer correctness and citation correctness?

A useful final analysis is therefore not simply:

> “What is the accuracy of the system?”

but rather:

> retrieval succeeds/fails → generation succeeds/fails → citation succeeds/fails.

This allows the project to identify **where the RAG pipeline breaks down**.

### Expected outcome

The project should deliver:

1. a reproducible FIFA World Cup Wikipedia corpus;
2. a RAG question-answering system with source citations;
3. a manually curated benchmark containing questions, gold answers, and supporting evidence;
4. quantitative evaluation at retrieval, answer-generation, and citation levels;
5. error analysis explaining the main failure modes;
6. an extended V2 system for multi-document / multi-hop questions.

---

## 3. Detailed Plan

### Phase 0 — Problem definition and scope

Before implementation, define a fixed information scope.

Recommended scope:

- FIFA Men's World Cup tournaments covered by the selected Wikipedia snapshot;
- tournament pages;
- final-match pages;
- team/tournament performance information;
- hosts and venues;
- scores and tournament outcomes;
- players, awards, or statistics only if the group wants to include them.

It is important to use a **fixed corpus snapshot** rather than continuously querying live Wikipedia. This makes experiments reproducible.

Each source document should retain metadata such as:

- page title;
- source URL;
- section heading;
- document ID;
- passage/chunk ID.

These fields will later be required for citation evaluation.

---

### Phase 1 — Build the corpus

#### Step 1. Collect documents

Construct a controlled Wikipedia corpus about FIFA World Cup history.

Possible collection strategies:

- selected Wikipedia pages for every World Cup tournament;
- linked pages for finals, teams, players, stadiums, etc.;
- a broader crawl restricted to World Cup-related pages.

For an undergraduate project, a **controlled domain corpus** is preferable to crawling all of Wikipedia.

#### Step 2. Clean and normalize text

Remove or separately handle:

- navigation text;
- references section;
- infobox formatting noise;
- duplicated content;
- irrelevant tables;
- markup.

However, tables may contain useful World Cup statistics. The group should explicitly decide whether:

1. tables are excluded in the first version; or
2. tables are converted into textual statements.

Document this choice because it directly affects what questions the system is expected to answer.

#### Step 3. Chunk documents

Test one reasonable default first, for example:

- 200–500 tokens per chunk;
- small overlap between adjacent chunks.

Later, chunk size can optionally become one experimental variable.

Each chunk should keep its original document metadata so that a generated answer can cite the source passage.

---

### Phase 2 — Create the evaluation benchmark

This is one of the most important parts of the project.

Do **not** evaluate only with casually written demo questions.

Create a benchmark where every item contains at least:

```text
question
question_type
gold_answer
gold_document(s)
gold_supporting_passage(s)
```

Citation/source annotations should ideally be prepared independently of the RAG system's retrieval output.

#### V1 benchmark — single-fact questions

Examples:

- Which team won the 2022 FIFA World Cup?
- Which country hosted the 2010 World Cup?
- Where was the 2014 World Cup final played?
- Who scored in a particular final?

These questions should normally be answerable from **one passage or one document**.

Recommended categories:

1. champion / runner-up;
2. host country;
3. final venue;
4. score or match result;
5. individual award;
6. tournament statistic.

Aim for enough examples in each category that the group can report performance by question type rather than only one overall number.

#### V2 benchmark — compositional questions

V2 should contain explicitly defined categories.

##### A. Multi-document questions

Information must be retrieved from more than one source.

Example:

> Which countries hosted a World Cup before winning one for the first time?

##### B. Comparison questions

Example:

> Which team scored more goals in the 2014 and 2018 World Cup finals?

##### C. Multi-hop questions

The answer requires an intermediate fact.

Example structure:

> Identify the host of tournament X → retrieve the host's result in tournament Y → produce the final answer.

##### D. Aggregation questions

Example:

> Which country appeared in the most finals between 1990 and 2022?

This category is substantially harder for vanilla RAG because relevant evidence may be distributed across many documents.

The group does not need to solve every category equally well. Identifying where ordinary RAG stops working well is itself a valid research result.

---

### Phase 3 — Implement retrieval baselines

At minimum, compare two retrieval approaches.

#### Baseline A — BM25

Use a lexical/sparse retriever such as BM25.

This gives a strong and interpretable information-retrieval baseline.

#### Baseline B — Dense retrieval

Encode passages using a sentence/document embedding model and store them in a vector index.

Possible vector stores include:

- FAISS;
- Chroma;
- Qdrant;
- another equivalent vector database.

The particular vector database is not the research contribution; the retrieval method and evaluation are more important.

#### Optional Baseline C — Hybrid retrieval

Combine sparse and dense retrieval.

This is useful if time permits.

#### Optional Baseline D — Reranking

Retrieve a larger candidate set and rerank it using a cross-encoder or reranking model.

A useful experimental design is therefore:

```text
BM25
vs.
Dense Retrieval
vs.
Hybrid Retrieval (optional)
vs.
Retriever + Reranker (optional)
```

Keep the generator fixed while comparing retrieval methods. Otherwise it becomes difficult to determine which component caused the difference.

---

### Phase 4 — Build RAG V1

A basic pipeline can be:

```text
Question
   ↓
Retriever
   ↓
Top-k passages
   ↓
Prompt construction
   ↓
LLM
   ↓
Answer + citation(s)
```

The generation prompt should explicitly require:

1. answer only using the supplied evidence;
2. cite the passage/document supporting each factual claim;
3. state that the answer cannot be determined if the evidence is insufficient.

The system should retain:

- retrieved passage IDs;
- retrieval scores;
- prompt/context;
- generated answer;
- generated citations.

These logs will later support error analysis.

---

### Phase 5 — Evaluate V1

Evaluate the three components separately.

## 5.1 Retrieval evaluation

Useful metrics:

- **Recall@k** — whether a gold supporting passage appears in the top-k results;
- **MRR** — how highly the first relevant passage is ranked;
- **Precision@k** — optional when multiple retrieved passages are considered relevant;
- **nDCG@k** — optional if graded relevance annotations are available.

Recall@k is particularly important for RAG:

> If the required evidence is not retrieved, the generator has little chance to produce a properly grounded answer.

Report results for several values, for example:

```text
Recall@1
Recall@3
Recall@5
Recall@10
```

---

## 5.2 Answer evaluation

For short factoid questions:

- Exact Match;
- token-level F1;
- normalized string match.

For more complex V2 answers, exact match may be too strict.

Possible additions:

- manually scored correctness;
- semantic similarity;
- LLM-as-a-judge only as an auxiliary metric, not the sole ground truth.

A small manually evaluated subset is strongly recommended.

---

## 5.3 Citation evaluation

Citation evaluation should answer at least two questions.

### Citation correctness / precision

Does the cited passage actually support the statement?

### Citation completeness / recall

Are all factual claims that require evidence supported by citations?

The group can create a simple annotation rule:

```text
0 = citation does not support the claim
1 = partially supports the claim
2 = fully supports the claim
```

Or use binary supported / unsupported labels for a simpler study.

For advanced work, the group may also investigate the distinction between **citation correctness** and **citation faithfulness**: a citation may contain supporting information even if the model actually generated the statement from its internal parametric memory rather than relying on the retrieved evidence.

---

### Phase 6 — Error analysis for V1

Every incorrect example should be assigned to a failure category.

Suggested taxonomy:

#### Retrieval errors

- relevant passage not retrieved;
- entity ambiguity;
- lexical mismatch;
- passage retrieved but ranked too low;
- chunk boundary separates required information.

#### Generation errors

- correct evidence retrieved but answer is wrong;
- hallucinated information;
- model ignores evidence;
- answer formatting / extraction error.

#### Citation errors

- correct answer but wrong citation;
- citation supports only part of the answer;
- missing citation;
- citation points to a relevant page but not the actual supporting passage.

A very useful final table is:

| Retrieval | Answer | Citation | Interpretation |
|---|---|---|---|
| Correct | Correct | Correct | Full success |
| Correct | Wrong | — | Generation failure |
| Correct | Correct | Wrong | Attribution failure |
| Wrong | Correct | Wrong/None | Possible parametric-memory answer |
| Wrong | Wrong | — | Retrieval failure |

This analysis makes the project substantially more research-oriented than simply reporting one end-to-end accuracy number.

---

### Phase 7 — Extend to RAG V2

The central question of V2 should be:

> What changes when the answer cannot be obtained from a single retrieved passage?

Test the original V1 pipeline on the V2 benchmark first.

This gives a meaningful baseline.

Then implement **one or two** improvements instead of trying many techniques.

Possible directions:

#### Direction A — Query decomposition

Decompose a complex question into simpler sub-questions.

Example:

```text
Complex question
   ↓
Sub-question 1 → retrieval
Sub-question 2 → retrieval
   ↓
Evidence aggregation
   ↓
Final answer
```

#### Direction B — Iterative / multi-hop retrieval

Use information found in the first retrieval step to formulate the next retrieval query.

#### Direction C — Larger candidate retrieval + reranking

Retrieve more passages before selecting a smaller evidence set.

#### Direction D — Evidence aggregation

Explicitly construct an intermediate evidence representation before generation.

For an undergraduate project, **query decomposition or iterative retrieval** would be particularly suitable because the difference from vanilla RAG can be clearly evaluated.

---

### Phase 8 — Evaluate V2

Use the same retrieval, answer, and citation metrics where possible.

Additionally evaluate:

- percentage of questions for which **all required supporting documents** are retrieved;
- performance by number of reasoning hops;
- performance by question type;
- performance difference between V1 and V2.

For multi-hop questions, an important metric is:

**All-support recall**

> Does the retrieved context contain every piece of evidence needed to construct the answer?

A system retrieving one of two necessary documents should not count as full retrieval success.

---

### Phase 9 — Ablation / controlled experiments

If time permits, choose **one or two** variables only.

Examples:

#### Experiment 1 — Number of retrieved passages

Compare:

```text
k = 1, 3, 5, 10
```

Study whether more context improves recall but also introduces distracting information.

#### Experiment 2 — Chunk size

Compare different chunk sizes while keeping all other components fixed.

#### Experiment 3 — Retrieval method

Compare BM25 vs dense vs hybrid.

This is probably the most valuable controlled experiment.

#### Experiment 4 — Reranking

Compare:

```text
retrieval only
vs.
retrieval + reranking
```

Avoid testing too many configurations. A smaller number of controlled experiments with good analysis is more valuable than a large parameter sweep without interpretation.

---

### Phase 10 — Final analysis

The final report should try to answer questions such as:

1. Which types of World Cup questions can vanilla RAG solve reliably?
2. At what question complexity does performance degrade significantly?
3. Is retrieval failure or generation failure the dominant source of error?
4. Does better retrieval consistently lead to better final answers?
5. Does higher answer accuracy necessarily imply correct citation?
6. Which retrieval approach is most suitable for this controlled domain?
7. What types of multi-hop questions remain difficult even after the V2 improvement?

The main contribution should therefore be framed as an **empirical study of RAG behavior under increasing question complexity**, rather than merely “we built a World Cup chatbot.”

---

## 4. Suggested implementation architecture

A reasonable implementation stack could be:

```text
Wikipedia corpus
      ↓
Preprocessing / chunking
      ↓
┌───────────────┬─────────────────┐
│ BM25 index    │ Vector index    │
└───────────────┴─────────────────┘
      ↓
Retriever / optional reranker
      ↓
Evidence passages
      ↓
LLM generation
      ↓
Answer + passage-level citations
      ↓
Evaluation framework
```

Possible tools:

- Python;
- Hugging Face Transformers / Sentence Transformers;
- FAISS, Chroma, or Qdrant;
- Elasticsearch / Pyserini / rank-bm25 for sparse retrieval;
- an LLM API or open-weight instruction model;
- RAGAS as one auxiliary evaluation framework.

Do not make LangChain/LlamaIndex itself the subject of the project. Frameworks can accelerate implementation, but the report should describe the underlying retrieval and generation pipeline clearly.

---

## 5. Recommended minimum deliverables

A realistic minimum successful project would contain:

### Dataset / corpus

- fixed FIFA World Cup Wikipedia corpus;
- metadata and reproducible preprocessing script.

### Benchmark

- V1 single-fact QA dataset;
- V2 multi-document / comparison / multi-hop subset;
- gold answers;
- gold supporting passages/documents.

### Systems

- BM25 retrieval baseline;
- dense-retrieval RAG;
- one V2 multi-hop improvement.

### Evaluation

- Recall@k;
- MRR;
- answer Exact Match/F1 where appropriate;
- citation correctness;
- citation completeness;
- error analysis.

### Final research result

A comparison showing how system behavior changes from:

```text
single-passage questions
        ↓
multi-document questions
        ↓
multi-hop / compositional questions
```

and identifying the bottlenecks responsible for the degradation.

---

## 6. Related References

### Core RAG

1. **Lewis, P. et al. (2020). _Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks_. NeurIPS 2020.**  
   Foundational RAG paper introducing generation conditioned on retrieved non-parametric memory.  
   https://proceedings.neurips.cc/paper/2020/hash/6b493230205f780e1bc26945df7481e5-Abstract.html

### Dense retrieval

2. **Karpukhin, V. et al. (2020). _Dense Passage Retrieval for Open-Domain Question Answering_. EMNLP 2020.**  
   Important reference for dense passage retrieval and a useful conceptual baseline against sparse retrieval.  
   https://aclanthology.org/2020.emnlp-main.550/

### Retrieval evaluation / baselines

3. **Thakur, N. et al. (2021). _BEIR: A Heterogeneous Benchmark for Zero-shot Evaluation of Information Retrieval Models_.**  
   Useful for understanding retrieval benchmarking and comparisons among sparse, dense, reranking, and late-interaction approaches.  
   https://arxiv.org/abs/2104.08663

### Multi-hop QA

4. **Yang, Z. et al. (2018). _HotpotQA: A Dataset for Diverse, Explainable Multi-hop Question Answering_. EMNLP 2018.**  
   Particularly relevant to V2 because questions require reasoning across multiple Wikipedia documents and the dataset contains supporting-fact annotations.  
   https://aclanthology.org/D18-1259/

### RAG evaluation

5. **Es, S. et al. (2024). _RAGAs: Automated Evaluation of Retrieval Augmented Generation_. EACL 2024 System Demonstrations.**  
   Introduces metrics for evaluating retrieval context and generation quality in RAG pipelines.  
   https://aclanthology.org/2024.eacl-demo.16/

### Citation-aware generation

6. **Gao, T., Yen, H., Yu, J., & Chen, D. (2023). _Enabling Large Language Models to Generate Text with Citations_. EMNLP 2023.**  
   Introduces ALCE, a benchmark specifically focused on answers with citations and metrics for citation quality. This is one of the most relevant references for this project.  
   https://aclanthology.org/2023.emnlp-main.398/

### Citation faithfulness

7. **Wallat, J., Heuss, M., de Rijke, M., & Anand, A. (2025). _Correctness is not Faithfulness in Retrieval Augmented Generation Attributions_. ICTIR 2025.**  
   Useful as an advanced reference because it distinguishes a citation that merely supports an answer from evidence that genuinely influenced the generated answer.  
   https://doi.org/10.1145/3731120.3744592

---

## 7. Recommended project positioning

The domain — FIFA World Cup history — is deliberately narrow and is not itself the main research novelty.

That is actually an advantage: it provides a controlled environment in which the group can accurately annotate gold answers and supporting evidence.

The project should therefore be positioned as:

> **an empirical evaluation of RAG under increasing retrieval and reasoning complexity, using FIFA World Cup history as a controlled knowledge domain.**

This framing is substantially stronger than:

> “building a chatbot about FIFA World Cup history.”

The most important scientific contribution should be the benchmark, controlled experiments, and failure analysis.
