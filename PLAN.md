# 📋 Implementation Plan — FIFA World Cup RAG Project

> **Team size:** 2 người (Member A, Member B)
> **Timeline:** 28/09/2026 → 27/11/2026 (9 tuần)
> **Repo:** đã có skeleton structure

---

## Tổng quan Timeline

```mermaid
gantt
    title Project Timeline (28/09 – 27/11)
    dateFormat  YYYY-MM-DD
    axisFormat  %d/%m

    section Phase 0-1
    P0 Scope & P1 Corpus           :p01, 2026-09-28, 10d

    section Phase 2
    Benchmark V1 + V2              :p2, after p01, 7d

    section Phase 3
    Retrieval baselines            :p3, after p2, 7d

    section Phase 4
    RAG V1 pipeline                :p4, after p3, 7d

    section Phase 5-6
    Evaluate & Error analysis V1   :p56, after p4, 7d

    section Phase 7
    RAG V2 (multi-hop)             :p7, after p56, 7d

    section Phase 8
    Evaluate V2                    :p8, after p7, 5d

    section Phase 9
    Ablation experiments           :p9, after p8, 5d

    section Phase 10
    Final analysis & Report        :p10, after p9, 8d
```

---

## Chiến lược Corpus

> **Phân biệt quan trọng:** Corpus axis và Pipeline axis là **độc lập** nhau.
>
> ```
> Corpus axis:   V1 (Kaggle base) → V1.1 (+ Wikipedia crawl) → V1.2 (+ Web sources)
> Pipeline axis: RAG V1 (basic)   ─────────────────────────→ RAG V2 (multi-hop)
> ```
>
> Mở rộng corpus **không phải** nâng cấp pipeline. V1.1 dùng **đúng RAG V1 pipeline** để đo impact của corpus richer — đây là một ablation về corpus quality.

| Tầng | Data source | Khi nào | Mục đích |
|------|-------------|---------|---------|\
| **V1** | [Kaggle — FIFA World Cup Wikipedia Dataset](https://www.kaggle.com/datasets/ds22f1001123/fifa-world-cup-wikipedia-dataset) | Ngay từ đầu | 23 file `.txt` sạch sẵn (1930–2026), corpus base để build & eval pipeline |
| **V1.1** | Kaggle + Wikipedia crawl | Sau khi V1 evaluated | Mở rộng coverage, đo impact lên Recall@k & EM với **cùng V1 pipeline** |
| **V1.2** *(optional)* | + World Cup-related websites | Nếu còn thời gian | Test robustness với heterogeneous/noisy data |

> **Thiết kế:** `src/corpus/collector.py` dùng interface `BaseLoader` — V1 implement `TxtFileLoader`, V1.1 thêm `WikipediaLoader`, V1.2 thêm `WebCrawler` — **không cần refactor pipeline**. Output format JSONL phải nhất quán giữa các loader.


---

## Week 1 (28/09 – 04/10) — Phase 0 + Phase 1: Scope & Corpus

### Mục tiêu
Xác định phạm vi corpus, load Kaggle dataset, và xây dựng pipeline parse → normalize → chunk.

> **Corpus V1:** Kaggle dataset — 23 file `.txt`, pre-cleaned (đã strip HTML, infoboxes, citation brackets `[1][2]`), section headers giữ format `== Section Title ==`. Bảng đã bị loại sẵn → không cần quyết định xử lý bảng.

### Phân công

| Task | Owner | File(s) | Done |
|------|-------|---------|------|
| Download Kaggle dataset, đặt vào `data/raw/` | A + B | `data/raw/` | ✅ |
| Viết `configs/corpus.yaml` — khai báo `data_source: local`, đường dẫn, metadata fields | A | `configs/corpus.yaml` | ✅ |
| Implement `BaseLoader` (ABC) + `TxtFileLoader` — đọc `.txt`, parse `== Section ==` headers, generate `doc_id` từ filename | A | `src/corpus/collector.py` | ✅ |
| Implement `TextCleaner` — normalize whitespace, loại bỏ phần thừa còn sót | B | `src/corpus/cleaner.py` | ✅ |
| Implement `DocumentChunker` — chunk 200–500 tokens, overlap, giữ metadata | B | `src/corpus/chunker.py` | ✅ |
| Viết script `build_corpus.py` — chạy end-to-end loader → cleaner → chunker | A | `scripts/build_corpus.py` | ✅ |
| Chạy full pipeline, lưu output vào `data/processed/` | A + B | `data/processed/` | ✅ |
| Viết tests cho chunker (metadata giữ đúng, token count hợp lệ) | B | `tests/test_corpus/test_chunker.py` | ✅ |

### Metadata mỗi chunk cần có

```json
{
  "chunk_id": "1930_wc_001",
  "doc_id": "1930_FIFA_World_Cup",
  "year": 1930,
  "page_title": "1930 FIFA World Cup",
  "source_url": "https://en.wikipedia.org/wiki/1930_FIFA_World_Cup",
  "section": "Tournament summary",
  "text": "...",
  "token_count": 312
}
```

> **Lưu ý:** `source_url` là canonical Wikipedia URL tương ứng với `page_title` (không crawl live). Mỗi loader tự quyết định có cung cấp `year` hay không; `DocumentChunker` chỉ giữ nguyên giá trị metadata đó.

### Deliverables
- [✅] `data/raw/` — 23 file `.txt` từ Kaggle dataset
- [✅] `data/processed/chunks.jsonl` — toàn bộ chunks với metadata đầy đủ
- [✅] `configs/corpus.yaml` — config V1 với `data_source: local`

### Kiểm tra chất lượng
- [✅] Spot-check 20 chunks ngẫu nhiên: text có sạch không? Section header đúng không?
- [✅] Thống kê: tổng số docs (= 23), tổng số chunks, token distribution

### Ghi chú cho V1.1 (việc làm sau khi V1 evaluated)
- `WikipediaLoader` — crawl live Wikipedia với rate limiting
- `WebCrawler` — crawl World Cup-related websites
- Chỉ implement sau khi V1 pipeline **ổn định và đã có kết quả evaluation**
- Dùng **cùng RAG V1 pipeline** để đo impact → ablation về corpus quality

---

## Week 2 (05/10 – 11/10) — Phase 2: Evaluation Benchmark

### Mục tiêu
Tạo bộ benchmark curated thủ công — đây là phần **quan trọng nhất** cho tính chất nghiên cứu.

### Phân công

| Task | Owner | File(s) | Done |
|------|-------|---------|------|
| **V1**: Viết ~30 câu hỏi single-fact, chia đều 6 categories | A + B | `benchmark/v1/questions.json` | ✅ |
| ↳ champion/runner-up (5 câu) | A | | ✅ |
| ↳ host country (5 câu) | B | | ✅ |
| ↳ final venue (5 câu) | A | | ✅ |
| ↳ score/match result (5 câu) | B | | ✅ |
| ↳ individual award (5 câu) | A | | ✅ |
| ↳ tournament statistic (5 câu) | B | | ✅ |
| Annotate `gold_answer` + `gold_documents` + `gold_passages` cho mỗi V1 question | A + B | `benchmark/v1/questions.json` | ✅ |
| **V2**: Viết ~20 câu hỏi compositional, chia 4 categories | A + B | `benchmark/v2/questions.json` | ✅ |
| ↳ Multi-document (5 câu) | A | | ✅ |
| ↳ Comparison (5 câu) | B | | ✅ |
| ↳ Multi-hop (5 câu) | A | | ✅ |
| ↳ Aggregation (5 câu) | B | | ✅ |
| Annotate `gold_answer` + **tất cả** `gold_documents` + `gold_passages` cho V2 | A + B | `benchmark/v2/questions.json` | ✅ |
| Cross-review: mỗi người review câu hỏi của người kia theo checklist evidence | A ↔ B | | ✅ |

### Schema mỗi benchmark item

```json
{
  "id": "v1_001",
  "question": "Which team won the 2022 FIFA World Cup?",
  "question_type": "champion",
  "gold_answer": "Argentina",
  "accepted_answers": ["Argentina"],
  "gold_documents": ["2022_FIFA_World_Cup"],
  "gold_passages": ["2022_FIFA_World_Cup_chunk_001"],
  "num_hops": 1,
  "notes": ""
}
```

### Quy tắc benchmark và annotation

1. **Schema thống nhất:** Dùng `gold_documents` và `gold_passages` ở cả V1 và V2. Không dùng các tên số ít `gold_document` hoặc `gold_passage`. V1 vẫn dùng array dù thường chỉ có một document/passage.

2. **Chunk ID thực tế:** `gold_passages` phải dùng chính xác các `chunk_id` có trong `data/processed/chunks.jsonl`, ví dụ `2022_FIFA_World_Cup_chunk_001`. Không tự đặt ID như `chunk_0142` nếu ID đó không tồn tại trong corpus.

3. **Answer normalization:** `gold_answer` lưu đáp án canonical dùng để báo cáo. `accepted_answers` lưu các cách viết tương đương được chấp nhận, ví dụ `USA` và `United States`. Với câu hỏi có nhiều đáp án hợp lệ, dùng một array trong `accepted_answers` và ghi rõ quy tắc trong `notes`. Không phụ thuộc vào output của RAG để tạo các alias này.

4. **Định nghĩa V2 categories:** Các category phải được gán theo quy tắc sau:
   - **Multi-document:** cần thông tin từ ít nhất hai document nhưng không yêu cầu một fact trung gian để tìm fact tiếp theo.
   - **Comparison:** so sánh trực tiếp giá trị của hai hoặc nhiều đội, cầu thủ hoặc giải đấu.
   - **Multi-hop:** cần suy luận theo chuỗi fact trung gian, trong đó kết quả của hop trước được dùng để truy vấn hoặc xác định hop sau.
   - **Aggregation:** cần đếm, nhóm, xếp hạng hoặc tổng hợp thông tin từ nhiều record/document.
   Nếu một câu hỏi phù hợp nhiều category, ưu tiên category thể hiện phép suy luận chính và giải thích trong `notes`.

5. **Quy tắc đếm hop:** `num_hops` là số bước evidence/reasoning cần thiết để đi từ câu hỏi đến đáp án. Ví dụ: tìm host của giải đấu X → dùng host đó để tìm thành tích ở giải đấu Y → trả lời đáp án thì `num_hops: 2`.

6. **V2 evidence annotation:** Với V2, phải ghi toàn bộ `gold_documents` và `gold_passages` cần thiết để suy ra đáp án, không chỉ ghi passage chứa câu trả lời cuối cùng. Với aggregation, ghi tất cả evidence records cần cho phép đếm/tổng hợp, hoặc ghi rõ trong `notes` nếu benchmark định nghĩa một evidence set tối thiểu.

7. **Cross-review:** Người review phải kiểm tra độc lập từ corpus: câu hỏi có answerable không, `gold_answer`/`accepted_answers` có đúng không, tất cả document/chunk IDs có hỗ trợ đáp án không, `question_type` và `num_hops` có phù hợp không, và câu hỏi có giả định nào ngoài corpus không.

### Deliverables
- [✅] `benchmark/v1/questions.json` — 30 câu single-fact
- [✅] `benchmark/v2/questions.json` — 20 câu multi-hop/compositional
- [✅] Mỗi câu có gold_answer, accepted_answers, gold_documents, gold_passages

> **IMPORTANT:** Annotation phải **độc lập** với output của hệ thống RAG. Tra cứu trực tiếp từ corpus, không dùng RAG để tìm passage rồi annotate.

---

## Week 3 (12/10 – 18/10) — Phase 3: Retrieval Baselines

### Mục tiêu
Implement 2 retrieval methods bắt buộc (BM25, Dense) + optional hybrid/reranking.

### Phân công

| Task | Owner | File(s) | Done |
|------|-------|---------|------|
| Implement `BM25Retriever` (rank-bm25) | A | `src/retrieval/bm25_retriever.py` | ☐ |
| Implement `DenseRetriever` (sentence-transformers + FAISS) | B | `src/retrieval/dense_retriever.py` | ☐ |
| Chốt shared retriever interface và output contract | A + B | `src/retrieval/base_retriever.py` | ☐ |
| Viết `build_index.py` — build & persist cả BM25 lẫn dense index | A | `scripts/build_index.py` | ☐ |
| Chạy build index, lưu vào `data/indices/` | A + B | `data/indices/` | ☐ |
| Test BM25: retrieve 5 queries, verify kết quả hợp lý | A | `tests/test_retrieval/test_bm25.py` | ☐ |
| Test Dense: retrieve 5 queries, verify kết quả hợp lý | B | `tests/test_retrieval/test_dense.py` | ☐ |
| Chọn embedding model `all-MiniLM-L6-v2`, FAISS index type, và ghi vào config | B | `configs/retrieval.yaml` | ☐ |
| *(Optional)* Implement `HybridRetriever` (RRF fusion) | A | `src/retrieval/hybrid_retriever.py` | ☐ |

### Shared retrieval contract

Both retrievers must implement:

```python
build_index(chunks) -> None
retrieve(query, top_k=5) -> list[dict]
```

Every retrieved item must have the same shape:

```json
{
  "chunk_id": "...",
  "doc_id": "...",
  "text": "...",
  "score": 0.0
}
```

BM25 uses the project tokenizer/normalization rules. Dense retrieval uses
`all-MiniLM-L6-v2` with a persisted FAISS CPU index. Retriever scores are used
for ranking within a method and must not be interpreted as directly comparable
between BM25 and Dense.

### Deliverables
- [ ] BM25 index hoạt động
- [ ] Dense (FAISS) index hoạt động
- [ ] Cả hai retrieve đúng format: `{chunk_id, doc_id, text, score}`

---

## Week 4 (19/10 – 25/10) — Phase 4: RAG V1 Pipeline

### Mục tiêu
Build end-to-end pipeline: Question → Retrieve → Prompt → LLM → Answer + Citations.

### Phân công

| Task | Owner | File(s) | Done |
|------|-------|---------|------|
| Implement `PromptBuilder` — template yêu cầu answer + cite | A | `src/generation/prompt_builder.py` | ☐ |
| Implement `Generator` — wrap OpenAI API (hoặc local model) | B | `src/generation/generator.py` | ☐ |
| Implement `RAGPipelineV1` — ghép retriever + prompt + generator | A | `src/generation/rag_pipeline.py` | ☐ |
| Chốt generator/pipeline interface và output contract | A + B | `src/generation/` | ☐ |
| Config API key, exact model name/version, temperature, retries | B | `configs/rag_v1.yaml`, `.env` | ☐ |
| Implement `run_rag.py` — chạy pipeline trên toàn bộ benchmark V1 | A | `scripts/run_rag.py` | ☐ |
| Pipeline logging: lưu retrieved IDs, scores, prompt, answer, citations | B | `outputs/predictions/` | ☐ |
| Chạy V1 pipeline trên benchmark V1, lưu predictions | A + B | `outputs/predictions/` | ☐ |
| Smoke test: chạy 5 câu, kiểm tra answer có citation không | A + B | | ☐ |

### RAG V1 interface contract

The pipeline must follow:

```text
Retriever → PromptBuilder → Generator → RAGPipelineV1
```

The generator returns:

```json
{
  "answer": "...",
  "citations": ["chunk_id"],
  "raw_response": "..."
}
```

The pipeline output must be:

```json
{
  "question": "...",
  "retrieved_passages": [],
  "prompt": "...",
  "answer": "...",
  "citations": []
}
```

The implementation must validate that cited IDs are present in the retrieved
passages. Record the model version, temperature, prompt version, and random
seed (when supported) for reproducibility. Handle API failures with bounded
retries and an explicit failure record.

### Prompt template cần enforce

```
1. Answer ONLY using the supplied evidence passages.
2. Cite the passage ID (e.g. [chunk_042]) supporting each claim.
3. If the evidence is insufficient, say "Cannot be determined from the given evidence."
```

### Deliverables
- [ ] RAG V1 chạy end-to-end
- [ ] Output format: `{question, retrieved_passages, prompt, answer, citations}`
- [ ] Predictions cho toàn bộ benchmark V1

---

## Week 5 (26/10 – 01/11) — Phase 5 + 6: Evaluate V1 & Error Analysis

### Mục tiêu
Đánh giá 3 tầng (retrieval → answer → citation) và phân loại lỗi.

### Phân công

| Task | Owner | File(s) | Done |
|------|-------|---------|------|
| Implement `recall_at_k`, `mrr`, and `all_support_recall` | A | `src/evaluation/retrieval_metrics.py` | ☐ |
| Implement `exact_match`, `token_f1` with `accepted_answers` support | A | `src/evaluation/answer_metrics.py` | ☐ |
| Define claim-level citation annotations and implement citation metrics | B | `src/evaluation/citation_metrics.py` | ☐ |
| Implement `evaluate.py` — chạy tất cả metrics, xuất bảng kết quả | A | `scripts/evaluate.py` | ☐ |
| Chạy evaluation trên BM25 + Dense predictions | A + B | `outputs/results/` | ☐ |
| **Error analysis**: phân loại ~20 lỗi thủ công (retrieval/gen/citation) | B | `src/evaluation/error_analysis.py` | ☐ |
| Tạo bảng Retrieval × Answer × Citation cross-table | B | `outputs/results/` | ☐ |
| Viết test cho metrics (edge cases: empty, perfect, partial) | A | `tests/test_evaluation/test_metrics.py` | ☐ |

### Bảng kết quả cần có

```
| Retriever | Recall@1 | Recall@3 | Recall@5 | Recall@10 | MRR |
|-----------|----------|----------|----------|-----------|-----|
| BM25      |          |          |          |           |     |
| Dense     |          |          |          |           |     |
```

```
| Retriever | EM   | Token F1 | Citation P | Citation R |
|-----------|------|----------|------------|------------|
| BM25      |      |          |            |            |
| Dense     |      |          |            |            |
```

### Metric definitions

- `recall_at_k`: proportion of questions for which at least one gold passage
  appears in the top-k retrieved passages.
- `all_support_recall`: proportion of questions for which every gold passage
  (or every required gold document, when document-level evaluation is chosen)
  is retrieved.
- `exact_match`: compare the prediction against the canonical answer and
  `accepted_answers` after the shared normalization rules are applied.
- `token_f1`: token-level F1 against the canonical/accepted answer that gives
  the best score.

Citation evaluation requires claim-level annotations because `gold_passages`
alone does not identify which passage supports each generated claim:

```json
"claims": [
  {
    "claim": "Argentina won the tournament",
    "supporting_passages": ["2022_FIFA_World_Cup_chunk_037"]
  }
]
```

For citation annotations, use the scale `0 = unsupported`, `1 = partially
supported`, and `2 = fully supported`. Define citation precision as the
fraction of cited passages that support the associated claims, and citation
recall as the fraction of annotated claims covered by at least one correct
citation.

### Deliverables
- [ ] Metrics cho BM25 và Dense trên V1 benchmark
- [ ] Error analysis table (≥20 examples phân loại thủ công)
- [ ] Xác định failure pattern chính

---

## Week 6 (02/11 – 08/11) — Phase 7: RAG V2 (Multi-hop)

### Mục tiêu
Chọn **1 cải tiến** và implement cho câu hỏi compositional/multi-hop.

> **TIP:** Khuyến nghị: **Query Decomposition** — dễ implement, dễ đánh giá, có thể so sánh rõ ràng với V1.

### Phân công

| Task | Owner | File(s) | Done |
|------|-------|---------|------|
| Chạy V1 pipeline trên benchmark V2 trước (baseline) | A | `outputs/predictions/` | ☐ |
| Implement `decompose_query()` — LLM tách câu hỏi phức tạp thành sub-questions | A | `src/generation/query_decomposer.py` | ☐ |
| Implement V2 pipeline: decompose → retrieve per sub-Q → aggregate → generate | B | `src/generation/rag_pipeline_v2.py` | ☐ |
| Config V2 | A | `configs/rag_v2.yaml` | ☐ |
| Update `run_rag.py` hỗ trợ `--version v2` | B | `scripts/run_rag.py` | ☐ |
| Chạy V2 pipeline trên benchmark V2 | A + B | `outputs/predictions/` | ☐ |
| *(Optional)* Implement `Reranker` nếu còn thời gian | B | `src/retrieval/reranker.py` | ☐ |

### V2 Pipeline

```
Complex question
    ↓ query_decomposer.decompose_query()
Sub-Q1 → Retriever → passages_1
Sub-Q2 → Retriever → passages_2
    ↓ deduplicate and aggregate evidence
PromptBuilder (merged passages)
    ↓
LLM → Answer + Citations
```

V2 will implement **query decomposition only** as the primary improvement.
Iterative retrieval and reranking remain optional and must not be mixed into
the main comparison unless separately documented. The V2 output must record
the generated sub-questions, retrieved passages per sub-question, the merged
deduplicated evidence, answer, and citations.

### Deliverables
- [ ] V1 baseline results trên V2 benchmark
- [ ] RAG V2 pipeline chạy end-to-end
- [ ] V2 predictions cho benchmark V2

---

## Week 7 (09/11 – 15/11) — Phase 8: Evaluate V2

### Mục tiêu
Đánh giá V2 và so sánh trực tiếp V1 vs V2.

### Phân công

| Task | Owner | File(s) | Done |
|------|-------|---------|------|
| Chạy metrics cho V1-on-V2 baseline | A | `outputs/results/` | ☐ |
| Chạy metrics cho V2-on-V2 | A | `outputs/results/` | ☐ |
| Tính **all-support recall** (tất cả gold passages/docs được retrieve?) | B | `src/evaluation/retrieval_metrics.py` | ☐ |
| Phân tích kết quả theo question_type (multi-doc, comparison, multi-hop, aggregation) | B | `outputs/results/` | ☐ |
| Phân tích kết quả theo số hops | A | `outputs/results/` | ☐ |
| Error analysis V2: phân loại ~15 lỗi thủ công | A + B | | ☐ |

### V2 evaluation requirements

- Report results by `question_type` and by `num_hops`.
- Compare V1-on-V2 and V2-on-V2 using the same benchmark, generator, and
  evaluation settings.
- Report both passage-level and document-level all-support recall when the
  gold annotation contains multiple passages/documents.
- When multiple sub-questions retrieve the same passage, deduplicate it before
  computing final evidence coverage and citation metrics.

### Bảng so sánh cần có

```
| Pipeline | Benchmark | Recall@5 | EM   | F1   | Cit-P | Cit-R | All-Support-R |
|----------|-----------|----------|------|------|-------|-------|---------------|
| V1       | V1        |          |      |      |       |       | —             |
| V1       | V2        |          |      |      |       |       |               |
| V2       | V2        |          |      |      |       |       |               |
```

### Deliverables
- [ ] V1 vs V2 comparison table
- [ ] Per-category breakdown cho V2
- [ ] Error analysis V2

---

## Week 8 (16/11 – 20/11) — Phase 9: Ablation Experiments

### Mục tiêu
Chọn **1–2 biến** để thí nghiệm có kiểm soát. Chỉ thay đổi 1 biến, giữ nguyên tất cả khác.

### Phân công

| Task | Owner | File(s) | Done |
|------|-------|---------|------|
| **Exp 1**: So sánh k = 1, 3, 5, 10 passages trong final prompt (cố định retriever + generator) | A | `experiments/` | ☐ |
| **Exp 2**: So sánh BM25 vs Dense (Hybrid optional) (cố định k + generator) | B | `experiments/` | ☐ |
| Chạy tất cả experiments, lưu results | A + B | `outputs/results/` | ☐ |
| Vẽ charts / bảng so sánh | B | `notebooks/` | ☐ |
| Viết nhận xét: more context giúp hay gây noise? | A | | ☐ |

### Experimental controls

For every ablation, keep the following fixed unless it is the experimental
variable: benchmark version, corpus snapshot, prompt template, generator/model
version, temperature, random seed, answer normalization, and evaluation
metrics. In Exp 1, `k` means the total number of retrieved passages included
in the final prompt. In Exp 2, compare BM25 and Dense with the same `k` and
generator; run Hybrid only if the baseline experiments are complete.

### Deliverables
- [ ] Bảng kết quả Exp 1 (varying k)
- [ ] Bảng kết quả Exp 2 (varying retriever)
- [ ] Phân tích: điểm nào context thêm bắt đầu gây noise?

---

## Week 9 (21/11 – 27/11) — Phase 10: Final Analysis & Report

### Mục tiêu
Tổng hợp tất cả kết quả, viết final analysis, hoàn thiện repo.

### Phân công

| Task | Owner | File(s) | Done |
|------|-------|---------|------|
| Viết final analysis trả lời 7 research questions | A + B | Report | ☐ |
| Tạo notebook tổng hợp visualisations (charts, tables) | B | `notebooks/` | ☐ |
| Clean up code and docstrings | A | toàn repo, trừ `README.md` | ☐ |
| Hoàn thiện `requirements.txt` (chỉ giữ dependencies thật sự dùng) | A | `requirements.txt` | ☐ |
| Hoàn thiện `README.md` và hướng dẫn reproducibility chạy lại từ đầu | B | `README.md` | ☐ |
| Review chéo toàn bộ | A ↔ B | | ☐ |

### Reproducibility checklist

The final README must document:

- corpus version and source snapshot;
- benchmark version and question counts;
- Python/dependency versions;
- retrieval models and index settings;
- generator model/version, temperature, and prompt version;
- random seeds and hardware/runtime assumptions;
- commands to rebuild the corpus, indexes, predictions, and evaluation tables;
- known limitations and any optional components that were not run.

### 7 câu hỏi cần trả lời trong Final Analysis

1. ✎ Loại câu hỏi nào vanilla RAG giải tốt?
2. ✎ Ở mức phức tạp nào hiệu suất sụt giảm rõ rệt?
3. ✎ Retrieval failure hay generation failure là nguồn lỗi chính?
4. ✎ Retrieval tốt hơn → answer tốt hơn? Luôn đúng không?
5. ✎ Answer đúng có đảm bảo citation đúng không?
6. ✎ Retrieval method nào phù hợp nhất cho domain FIFA World Cup?
7. ✎ Loại multi-hop nào vẫn còn khó với V2?

### Deliverables
- [ ] Final report / analysis
- [ ] Clean repo sẵn sàng submit
- [ ] README với hướng dẫn reproduce

---

## Tóm tắt phân công theo tuần

| Tuần | Dates | Phase | Member A | Member B |
|------|-------|-------|----------|----------|
| 1 | 28/09 – 04/10 | P0 + P1 | Collector, build_corpus, scope | Cleaner, Chunker, tests |
| 2 | 05/10 – 11/10 | P2 | V1 (3 cats) + V2 (2 cats) + annotation | V1 (3 cats) + V2 (2 cats) + annotation |
| 3 | 12/10 – 18/10 | P3 | BM25 retriever, build_index | Dense retriever, embedding config |
| 4 | 19/10 – 25/10 | P4 | Prompt builder, RAG pipeline, run_rag | Generator, logging, API config |
| 5 | 26/10 – 01/11 | P5 + P6 | Retrieval + answer metrics, evaluate.py | Citation metrics, error analysis |
| 6 | 02/11 – 08/11 | P7 | Query decomposition, V2 config | V2 pipeline integration, reranker |
| 7 | 09/11 – 15/11 | P8 | V1-vs-V2 metrics, per-hop analysis | All-support recall, per-type analysis |
| 8 | 16/11 – 20/11 | P9 | Exp 1 (varying k) | Exp 2 (varying retriever), charts |
| 9 | 21/11 – 27/11 | P10 | Final analysis, code cleanup | Visualisations, README, reproducibility |

---

## Milestones & Checkpoints

| Date | Milestone | Kiểm tra |
|------|-----------|----------|
| **04/10** | ✅ Corpus hoàn thành | Có JSONL chunks với metadata đầy đủ |
| **11/10** | ✅ Benchmark sẵn sàng | ~50 câu annotated (V1 + V2) |
| **18/10** | ✅ Retrieval chạy được | BM25 + Dense retrieve hợp lý |
| **25/10** | ✅ RAG V1 chạy end-to-end | Predictions cho V1 benchmark |
| **01/11** | ✅ V1 evaluated | Metrics tables + error analysis |
| **08/11** | ✅ RAG V2 chạy được | V2 predictions cho V2 benchmark |
| **15/11** | ✅ V2 evaluated | V1 vs V2 comparison table |
| **20/11** | ✅ Ablations done | 1–2 controlled experiments |
| **27/11** | 🏁 **Hoàn thành** | Clean repo + final analysis |

> **WARNING:** **Buffer:** Tuần 8 chỉ có 5 ngày (16–20/11) để dành buffer cho tuần 9. Nếu Phase 7–8 chậm, có thể giảm ablation xuống 1 experiment.

---

## Rủi ro & Mitigation

| Rủi ro | Xác suất | Mitigation |
|--------|----------|------------|
| **[V1]** Kaggle dataset thiếu thông tin cho một số câu benchmark | Thấp | Chỉ viết câu hỏi về nội dung có trong `.txt` files; bổ sung corpus ở V1.1 |
| **[V1]** LLM API cost cao | Trung bình | Dùng model rẻ (GPT-4o-mini) hoặc open-weight (Llama, Qwen) |
| **[V1]** Annotation benchmark mất nhiều thời gian | Cao | Chia đều, mỗi người 25 câu, cross-review chỉ 10 câu |
| **[V1]** Dense retrieval chậm trên máy yếu | Thấp | Dùng `all-MiniLM-L6-v2` (nhẹ) + FAISS CPU |
| **[V1]** Phase 7 (V2) phức tạp hơn dự kiến | Trung bình | Chọn query decomposition (đơn giản nhất), bỏ qua iterative retrieval |
| **[V1.1]** Wikipedia crawl bị block / rate limit | Trung bình | Dùng `wikipedia` Python lib với delay, hoặc Wikipedia dump offline |
| **[V1.1]** World Cup websites có cấu trúc HTML phức tạp | Trung bình | Chỉ crawl các trang có cấu trúc rõ ràng; dùng `BaseLoader` interface để thêm dần |
