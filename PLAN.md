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

Cả hai retriever phải implement:

```python
build_index(chunks) -> None
retrieve(query, top_k=5) -> list[dict]
```

Mỗi retrieved item phải có cùng shape:

```json
{
  "chunk_id": "...",
  "doc_id": "...",
  "text": "...",
  "score": 0.0
}
```

BM25 dùng tokenizer/normalization rules của project. Dense retrieval dùng
`all-MiniLM-L6-v2` với một FAISS CPU index đã được persist. Retriever scores
chỉ dùng để ranking bên trong cùng một method và **không** được diễn giải là
so sánh trực tiếp được giữa BM25 và Dense.

### Deliverables
- [ ] BM25 index hoạt động
- [ ] Dense (FAISS) index hoạt động
- [ ] Cả hai retrieve đúng format: `{chunk_id, doc_id, text, score}`

---

## Week 4 (19/10 – 25/10) — Phase 4: RAG V1 Pipeline

### Mục tiêu
Xây dựng pipeline RAG single-hop có thể reproduce cho benchmark V1. Mục tiêu
nghiên cứu là đo answer quality và citation quality với corpus, retriever,
prompt và generator config được cố định; đây là baseline để Week 5 evaluate.

### Thứ tự thực hiện và các điểm cần thống nhất trước khi code

1. **A + B thống nhất interfaces và prediction schema.** Dùng contract bên dưới;
   prompt/parser không được tự tạo chunk ID hoặc thay đổi retrieval results.
2. **B chốt generator config và API-key setup.** API secret chỉ lấy từ environment
   hoặc `.env`; `.env` phải được Git ignore. Chọn chính xác provider/model ID,
   temperature, timeout, retry limit và xác định provider có hỗ trợ seed không.
   Setting nào không được hỗ trợ thì ghi `null`.
3. **A implement PromptBuilder; B implement Generator** theo contract đã chốt.
   Hai task có thể chạy song song sau bước 1.
4. **A tích hợp `RAGPipelineV1`; B implement prediction logging/serialization.**
   Thống nhất error handling và logging fields trước khi tích hợp.
5. **A build CLI; A + B chạy tests và smoke test 5 câu.** Chỉ chạy toàn bộ V1
   benchmark sau khi smoke test, cost và runtime đã được kiểm tra.

### Interfaces và prediction records cần thống nhất

- Retriever nhận question và trả về list chunk dictionaries có ít nhất
  `chunk_id`, `doc_id`, `text`, numeric `score` (kèm source metadata).
- `PromptBuilder.build(question, passages) -> str`.
- `Generator.generate(prompt, passages) -> {"answer": str, "citations": list[str],
  "raw_response": str}`. Model nên trả về structured answer/citation object;
  parser phải xử lý malformed output một cách rõ ràng, không được coi là success
  một cách im lặng.
- `RAGPipelineV1.run(question, top_k=5) -> prediction record`, giữ nguyên các
  retrieved passage dictionaries gốc và validate từng citation dựa trên các
  `chunk_id` đã được retrieve.
- Nếu model output malformed, API retries đã hết, hoặc citation ID không hợp lệ,
  hãy lưu prediction record kèm error/status rõ ràng. Không âm thầm bỏ citation
  hoặc đánh dấu run là thành công. Có thể retry transient API errors với giới hạn;
  retry malformed output cũng phải có giới hạn và được log.
- Mỗi prediction record gồm `question_id`, `question`, `question_type`,
  `retrieved_passages`, `prompt`, `answer`, `citations`, `raw_response`,
  `model_name`, `temperature`, `seed`, `prompt_version`, `status`, và `error`.
  Lưu một JSONL record cho mỗi benchmark question để không mất failed examples.
- Lưu prompt version và toàn bộ generation settings cùng với predictions. Các field
  `gold_*` trong benchmark chỉ là labels, không được đưa vào retrieval/generation.

### Phân công

| Task | Owner | File(s) | Done |
|------|-------|---------|------|
| Thống nhất interfaces, failure policy, prediction schema, và chọn retriever (BM25 hoặc Dense) | A + B | `src/generation/`, `configs/rag_v1.yaml` | ☐ |
| Implement prompt với evidence-only, citation-per-claim, và abstention instructions; version hóa template | A | `src/generation/prompt_builder.py` | ☐ |
| Implement generator adapter, structured-output parsing, timeout, bounded retries, và explicit failures | B | `src/generation/generator.py` | ☐ |
| Cấu hình provider, exact model identifier, temperature, timeout/retries, optional seed, và API key chỉ lấy từ environment | B | `configs/rag_v1.yaml`, `.env.example`, `.gitignore` | ☐ |
| Tích hợp retriever, prompt builder, generator; validate cited IDs với retrieved chunks và giữ nguyên retrieval scores | A | `src/generation/rag_pipeline.py` | ☐ |
| Implement prediction writer: một JSONL record cho mỗi question, bao gồm cả failed cases và run metadata | B | `src/utils/io_utils.py`, `outputs/predictions/` | ☐ |
| Implement CLI để chọn retriever/config, đọc V1 questions, chạy toàn bộ questions, và ghi versioned JSONL output | A | `scripts/run_rag.py` | ☐ |
| Viết unit/integration tests cho prompt, parsing, citations, empty retrieval, retries/failures, và output schema | A + B | `tests/test_generation/` | ☐ |
| Smoke test 5 câu V1; kiểm tra answerability, citation IDs, và failure records trước khi chạy full | A + B | `outputs/predictions/` | ☐ |
| Chạy full V1 benchmark với fixed settings và lưu lại reproducibility metadata | A + B | `outputs/predictions/` | ☐ |

### RAG V1 interface contract

Pipeline phải theo flow sau:

```text
Retriever → PromptBuilder → Generator → RAGPipelineV1
```

Generator trả về:

```json
{
  "answer": "...",
  "citations": ["chunk_id"],
  "raw_response": "..."
}
```

Prediction record của pipeline phải có ít nhất:

```json
{
  "question_id": "v1_001",
  "question": "...",
  "retrieved_passages": [],
  "prompt": "...",
  "answer": "...",
  "citations": [],
  "raw_response": "...",
  "model_name": "...",
  "temperature": 0.0,
  "seed": null,
  "prompt_version": "v1",
  "status": "success",
  "error": null
}
```

Implementation phải validate rằng các cited IDs có mặt trong retrieved
passages. Ghi lại model version, temperature, prompt version, và random
seed (khi được hỗ trợ) để đảm bảo reproducibility. Xử lý API failures bằng
bounded retries và một explicit failure record.

### Prompt template cần enforce

```
1. Answer ONLY using the supplied evidence passages.
2. Cite the passage ID (e.g. [chunk_042]) supporting each claim.
3. If the evidence is insufficient, say "Cannot be determined from the given evidence."
```

### Expected outputs và acceptance checks

**Member A:** `PromptBuilder`, `RAGPipelineV1` đã tích hợp, và CLI có thể chạy
V1 benchmark với bất kỳ retrieval index nào đã được cấu hình; pipeline tests
verify contract shape và đảm bảo unsupported citation IDs không thể được báo
cáo là success.

**Member B:** `Generator` đã cấu hình với bounded failure handling, secure
environment-based secret setup, prediction logging/writer, và tests cho cả
valid và malformed model responses cũng như API failures.

**Shared:** các record smoke-test 5 câu có answers và valid citations;
sau đó là một file JSONL có version với đúng một prediction record cho mỗi V1
question, bao gồm cả explicit failure records, kèm một run manifest/config
snapshot. Mọi successful citations phải trỏ tới các retrieved chunk IDs.
Không commit secrets.

### Deliverables
- [ ] RAG V1 chạy end-to-end
- [ ] Output format và citation validation khớp với contract
- [ ] Predictions cho mọi V1 benchmark question, với failures được biểu diễn rõ ràng
- [ ] Automated generation/pipeline tests và run metadata

---

## Week 5 (26/10 – 01/11) — Phase 5 + 6: Evaluate V1 & Error Analysis

### Mục tiêu
Evaluate retrieval, answer correctness, và citation quality một cách riêng biệt,
sau đó dùng một error taxonomy có thể reproduce để giải thích retrieval quality
ảnh hưởng thế nào tới grounded answers. Freeze các prediction artifacts của
Week 4 trước khi scoring.

### Thứ tự thực hiện và các quyết định cần lock trước khi code

1. **A + B freeze evaluation inputs và annotation rules:** benchmark revision,
   prediction run IDs, retrieval cutoffs, answer normalization, citation unit
   (claim hay passage), cách xử lý abstentions/errors, và aggregation rules.
2. **A implement retrieval/answer metrics và tests; B chốt claim-level
   citation annotation format và citation metrics.** Giữ các metric modules
   có thể gọi độc lập và deterministic.
3. **A tích hợp evaluation CLI/report; B chuẩn bị manually annotated
   citation subset và error-analysis form.** Cross-check một shared sample nhỏ
   trước khi chia nhau công việc annotation.
4. **A + B score predictions của BM25 và Dense được tạo với cùng generator,
   prompt, và benchmark.** Nếu chỉ một retriever có generation predictions,
   hãy gắn nhãn việc so sánh là incomplete; không quy sự khác biệt của generator
   cho retrieval.
5. **Review các disagreements và publish tables cùng annotated error set.**

### Phân công

| Task | Owner | File(s) | Done |
|------|-------|---------|------|
| Freeze benchmark/prediction revisions và định nghĩa cách xử lý empty/error/abstention cho từng metric | A + B | `configs/eval.yaml`, `outputs/results/` | ☐ |
| Implement Recall@k, MRR, passage/document all-support recall với relevance granularity rõ ràng | A | `src/evaluation/retrieval_metrics.py` | ☐ |
| Implement normalized Exact Match và token F1 trên canonical và accepted answers | A | `src/evaluation/answer_metrics.py` | ☐ |
| Định nghĩa claim-level citation labels, annotation guide, và citation precision/recall aggregation | B | `src/evaluation/citation_metrics.py`, `benchmark/` | ☐ |
| Thêm metric tests bao phủ các case empty, perfect, partial, duplicate, và missing evidence | A | `tests/test_evaluation/` | ☐ |
| Implement evaluation CLI đọc benchmark cùng prediction JSONL và ghi machine-readable lẫn human-readable reports | A | `scripts/evaluate.py`, `outputs/results/` | ☐ |
| Double-annotate một pilot citation sample, resolve disagreements, rồi annotate phần subset đã thống nhất | A + B | `benchmark/annotations/` | ☐ |
| Classify ít nhất 20 representative failures theo retrieval/generation/citation taxonomy, link tới prediction IDs | B | `src/evaluation/error_analysis.py`, `outputs/results/` | ☐ |
| Tạo cross-table retrieval × answer × citation và kết quả per-category | B | `outputs/results/` | ☐ |
| Evaluate BM25 và Dense dưới cùng generation settings; ghi lại missing/failed cases và run IDs | A + B | `outputs/results/` | ☐ |

### Expected outputs theo từng member

- **A:** các retrieval/answer metric modules đã được test, evaluation CLI, và
  tables cho Recall@k, MRR, all-support recall, EM, và token F1.
- **B:** citation annotation guide và labeled subset, citation metrics đã được test,
  error-analysis records cho ít nhất 20 examples, và three-way cross-table.
- **Shared:** một results directory có thể reproduce với configs/input identifiers,
  metric definitions, reports cho BM25/Dense, và các annotation disagreements chưa giải quyết.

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

- `recall_at_k`: tỉ lệ questions có ít nhất một gold passage xuất hiện trong
  top-k retrieved passages.
- `all_support_recall`: tỉ lệ questions mà mọi gold passage (hoặc mọi required
  gold document, khi chọn document-level evaluation) đều được retrieve.
- `exact_match`: so sánh prediction với canonical answer và `accepted_answers`
  sau khi áp dụng các shared normalization rules.
- `token_f1`: token-level F1 so với canonical/accepted answer cho điểm tốt nhất.

Citation evaluation yêu cầu claim-level annotations vì `gold_passages` một mình
không cho biết passage nào support claim nào trong generated answer:

```json
"claims": [
  {
    "claim": "Argentina won the tournament",
    "supporting_passages": ["2022_FIFA_World_Cup_chunk_037"]
  }
]
```

Với citation annotations, dùng thang `0 = unsupported`, `1 = partially
supported`, và `2 = fully supported`. Định nghĩa citation precision là tỉ lệ
cited passages thực sự support các claims tương ứng, và citation recall là tỉ lệ
annotated claims được cover bởi ít nhất một correct citation.

### Deliverables
- [ ] Metrics cho BM25 và Dense trên V1 benchmark
- [ ] Error analysis table (≥20 examples phân loại thủ công)
- [ ] Xác định failure pattern chính

---

## Week 6 (02/11 – 08/11) — Phase 7: RAG V2 (Multi-hop)

### Mục tiêu
Chọn **1 cải tiến** và implement cho câu hỏi compositional/multi-hop.

> **TIP:** Khuyến nghị: **Query Decomposition** — dễ implement, dễ đánh giá, có thể so sánh rõ ràng với V1.

### Thứ tự thực hiện và các quyết định cần lock trước khi code

1. **A + B xác nhận V2 question categories và required evidence cho từng question.**
   Giữ nguyên frozen V2 benchmark trong suốt experiment; sửa các annotation
   defects trong một benchmark revision có version riêng.
2. **A implement decomposition dựa trên một strict structured-output contract.**
   Thống nhất maximum sub-question count, hành vi khi decomposition bị empty/malformed,
   và có giữ lại original question làm một retrieval query hay không.
3. **B tích hợp decomposition với shared retriever và V1 generator.**
   Deduplicate passages theo `chunk_id`, lưu lại sub-question nào đã retrieve
   từng passage, và dùng cùng generator/prompt settings như V1.
4. **A cấu hình V2 run; B mở rộng runner.** Cả hai phiên bản phải chọn được
   bằng cùng một CLI và ghi ra các prediction records tương thích.
5. **Chạy V1-on-V2 baseline trước bằng hệ thống Week 4, sau đó V2-on-V2.** Freeze
   model, prompt, retriever, top-k policy, và benchmark revision để so sánh.
6. **Chạy tests và smoke cases cho mọi V2 question type trước khi full inference.**

### Phân công

| Task | Owner | File(s) | Done |
|------|-------|---------|------|
| Freeze V2 benchmark revision và map required supporting passages/documents cho từng item | A + B | `benchmark/v2/` | ☐ |
| Chạy và lưu lại V1-on-V2 baseline trước khi thay đổi pipeline | A | `outputs/predictions/` | ☐ |
| Thống nhất decomposition schema, maximum sub-question count, và malformed/empty-output policy | A + B | `src/generation/` | ☐ |
| Implement query decomposition với structured parsing và bounded failure handling | A | `src/generation/query_decomposer.py` | ☐ |
| Implement V2 orchestration: decompose, retrieve theo từng sub-question, deduplicate/trace evidence, aggregate, generate | B | `src/generation/rag_pipeline_v2.py` | ☐ |
| Cấu hình V2 retriever, decomposition, và generation settings, đồng thời kế thừa/fix các V1 model settings | A | `configs/rag_v2.yaml` | ☐ |
| Mở rộng runner cho V1/V2, benchmark selection, retriever selection, output path, và run metadata | B | `scripts/run_rag.py` | ☐ |
| Test decomposition, deduplication, evidence traceability, citation validation, và failure paths | A + B | `tests/test_generation/` | ☐ |
| Smoke-test từng V2 category, sau đó chạy V2 predictions với fixed settings | A + B | `outputs/predictions/` | ☐ |
| *(Optional)* Thêm reranker chỉ sau khi so sánh V2 chính đã chạy được; giữ nó là một run/config riêng | B | `src/retrieval/reranker.py` | ☐ |

### Expected outputs theo từng member

- **A:** decomposition component có version cho V2, config, V1-on-V2 baseline, và
  tests/fixtures chứng minh hành vi của decomposition.
- **B:** V2 orchestration và CLI integration với per-sub-question retrieval
  trace, deduplicated evidence, final answer/citations, và explicit failures.
- **Shared:** file V2 prediction JSONL hoàn chỉnh cùng V1-on-V2 baseline JSONL, mỗi file
  có benchmark/config/model identifiers và một record cho mỗi question.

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

V2 sẽ chỉ implement **query decomposition** làm cải tiến chính. Iterative
retrieval và reranking vẫn là optional và không được trộn vào so sánh chính
trừ khi được document riêng. V2 output phải ghi lại các generated sub-questions,
retrieved passages cho từng sub-question, merged deduplicated evidence, answer,
và citations.

### Deliverables
- [ ] V1 baseline results trên V2 benchmark
- [ ] RAG V2 pipeline chạy end-to-end
- [ ] V2 predictions cho benchmark V2

---

## Week 7 (09/11 – 15/11) — Phase 8: Evaluate V2

### Mục tiêu
Evaluate V2 và so sánh trực tiếp V1 vs V2.

### Thứ tự thực hiện và các quyết định cần lock trước khi analysis

1. **Freeze các run V1-on-V2 và V2-on-V2 cùng metric/annotation versions.**
   Yêu cầu cùng questions và cùng generation settings; document mọi khác biệt
   về configuration không thể tránh khỏi.
2. **A tính các common metrics; B kiểm tra semantics của passage/document
   all-support với các multi-support questions.** Không coi việc retrieve một
   gold passage là full success khi câu hỏi cần nhiều passages.
3. **Generate các bảng aggregate, question-type, và hop-count bằng scripts.**
   Giữ denominators và các questions bị excluded/failed luôn hiển thị.
4. **A + B độc lập kiểm tra một shared sample của V2 errors, sau đó chia nhau
   phần manual analysis còn lại và reconcile các disagreements.**

### Phân công

| Task | Owner | File(s) | Done |
|------|-------|---------|------|
| Freeze input runs và so sánh benchmark, generator, prompt, và retriever metadata của chúng | A + B | `outputs/predictions/` | ☐ |
| Chạy common retrieval/answer/citation metrics cho V1-on-V2 và V2-on-V2 | A | `scripts/evaluate.py`, `outputs/results/` | ☐ |
| Verify và report passage-level và document-level all-support recall | B | `src/evaluation/retrieval_metrics.py` | ☐ |
| Tạo per-category breakdown cho multi-doc, comparison, multi-hop, và aggregation questions | B | `outputs/results/` | ☐ |
| Tạo per-hop-count analysis kèm sample sizes và số failed-run | A | `outputs/results/` | ☐ |
| Độc lập review một shared error sample, sau đó classify ít nhất 15 V2 errors và reconcile labels | A + B | `outputs/results/` | ☐ |
| Giải thích liệu V2 gains có tương ứng với evidence coverage, answers, và citations tốt hơn hay không | A + B | `outputs/results/` | ☐ |

### Expected outputs theo từng member

- **A:** metric outputs cho cả hai V2 benchmark runs, per-hop analysis, và
  comparison notes về configuration parity.
- **B:** all-support metrics đã được validate, per-question-type tables, và
  evidence coverage/deduplication results đã được kiểm tra.
- **Shared:** bảng so sánh V1-vs-V2, error labels cho ít nhất 15 examples,
  và một phần interpretation ngắn gọn dựa trên evidence về việc decomposition
  giúp ở đâu/thất bại ở đâu.

### Yêu cầu cho V2 evaluation

- Report kết quả theo `question_type` và theo `num_hops`.
- So sánh V1-on-V2 và V2-on-V2 dùng cùng benchmark, generator, và
  evaluation settings.
- Report cả passage-level và document-level all-support recall khi gold
  annotation chứa nhiều passages/documents.
- Khi nhiều sub-questions retrieve cùng một passage, deduplicate nó trước khi
  tính final evidence coverage và citation metrics.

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
Chọn **1–2 biến** để thí nghiệm có kiểm soát. Chỉ thay đổi 1 biến, giữ nguyên tất cả các yếu tố khác.

### Thứ tự thực hiện và các quyết định cần lock trước khi chạy

1. **A + B chọn experiments dựa trên findings của Week 5–7** và nêu rõ hypothesis,
   primary metric, và cách analysis trước khi chạy. Không thêm các experiment
   hybrid/reranking nếu chúng đe dọa việc hoàn thành các core runs.
2. **Freeze comparison inputs:** benchmark revision, corpus/index revision,
   generator/model, prompt version, temperature/seed, evaluation version, và
   failure handling.
3. **Pilot từng configuration trên một subset nhỏ cố định** để bắt các vấn đề về
   runtime hoặc output; sau đó chạy mọi configuration trên cùng một subset đầy đủ.
4. **Lưu raw predictions và run manifests, không chỉ aggregate tables.**
   Tính lại các bảng từ saved artifacts và document mọi failed runs.
5. **Diễn giải effect sizes và examples, bao gồm cả regressions.** Tránh các
   causal claims khi có nhiều hơn biến đã khai báo bị thay đổi.

### Phân công

| Task | Owner | File(s) | Done |
|------|-------|---------|------|
| Chọn 1–2 experiments từ các failure patterns đã quan sát; preregister hypothesis, primary metrics, và controls | A + B | `experiments/` | ☐ |
| Định nghĩa reproducible run configs/IDs cho việc thay đổi k; giữ retriever và generator cố định | A | `experiments/` | ☐ |
| Định nghĩa reproducible run configs/IDs cho BM25 vs Dense ở k cố định; chỉ chạy Hybrid nếu core comparison đã hoàn thành | B | `experiments/` | ☐ |
| Pilot, thực thi mọi selected conditions trên cùng một benchmark subset, và lưu raw predictions/manifests | A + B | `outputs/predictions/`, `outputs/results/` | ☐ |
| Generate comparison tables/charts từ saved results, bao gồm sample counts và failures | B | `notebooks/`, `outputs/results/` | ☐ |
| Phân tích liệu context bổ sung có cải thiện evidence recall hay chỉ thêm distracting passages; kèm examples | A | `outputs/results/` | ☐ |
| Cross-check rằng chỉ biến đã khai báo bị thay đổi và chạy lại các aggregate calculations | A + B | `experiments/` | ☐ |

### Expected outputs theo từng member

- **A:** k-ablation configs/results và analysis về ảnh hưởng của context size.
- **B:** retriever comparison configs/results và các visualizations có thể reproduce.
- **Shared:** raw prediction artifacts, manifests, metric tables, và một phần
  interpretation ngắn gọn kèm limitations cho mỗi experiment đã hoàn thành.

### Experimental controls

Với mọi ablation, giữ cố định các yếu tố sau trừ khi nó là experimental
variable: benchmark version, corpus snapshot, prompt template, generator/model
version, temperature, random seed, answer normalization, và evaluation
metrics. Ở Exp 1, `k` nghĩa là tổng số retrieved passages được đưa vào
final prompt. Ở Exp 2, so sánh BM25 và Dense với cùng `k` và generator; chỉ
chạy Hybrid nếu các baseline experiments đã hoàn thành.

### Deliverables
- [ ] Bảng kết quả Exp 1 (varying k)
- [ ] Bảng kết quả Exp 2 (varying retriever)
- [ ] Phân tích: điểm nào context thêm bắt đầu gây noise?

---

## Week 9 (21/11 – 27/11) — Phase 10: Final Analysis & Report

### Mục tiêu
Tổng hợp tất cả kết quả, viết final analysis, hoàn thiện repo.

### Thứ tự thực hiện

1. **A + B inventory và freeze final artifacts.** Xác nhận corpus và benchmark
   revisions, predictions, evaluation outputs, và experiment manifests; chạy lại
   các reproducibility checks còn thiếu trước khi viết claims.
2. **Draft phần evidence/results narrative trước phần conclusions.** Mọi claim
   về retrieval, answer, citation, hoặc complexity phải trỏ tới một saved
   table/example và nêu rõ evaluation scope của nó.
3. **A và B viết các sections/artifacts được giao một cách song song.** Dùng một
   tài liệu terminology và metric-definition chung; reconcile các khác biệt về số liệu.
4. **Cross-review claims với raw predictions và scripts.** Reproduce ít nhất
   một primary result từ clean checkout/environment.
5. **Clean và package chỉ sau khi results đã được freeze.** Giữ lại configs và
   scripts cần thiết để tái tạo outputs; document limitations và các optional
   experiments không thực hiện được.

### Phân công

| Task | Owner | File(s) | Done |
|------|-------|---------|------|
| Inventory và freeze các phiên bản data, benchmark, prediction, evaluation, và experiment được dùng trong report | A + B | `outputs/`, `configs/` | ☐ |
| Draft các research-method/results sections trả lời bảy câu hỏi với evidence-linked claims | A + B | Report | ☐ |
| Tạo final charts/tables và verify giá trị của chúng với machine-readable results | B | `notebooks/`, `outputs/results/` | ☐ |
| Clean code/docstrings mà không làm thay đổi frozen experiment behavior; giữ các entry points đã được test | A | toàn repo | ☐ |
| Audit/pin chỉ các dependencies cần thiết và document các giả định về Python/platform | A | `requirements.txt` | ☐ |
| Viết README reproduction guide gồm corpus/benchmark revisions, commands, model/config, outputs, và limitations | B | `README.md` | ☐ |
| Reproduce trong clean environment ít nhất một retrieval build, một prediction/evaluation path, và một key result | A + B | `README.md`, `outputs/` | ☐ |
| Cross-review các report statements, tables, citations, code, và reproducibility instructions | A ↔ B | Report, repo | ☐ |
| Verify không có secrets, local caches, hoặc generated files ngoài ý muốn bị tracked | A + B | Git repository | ☐ |

### Expected outputs theo từng member

- **A:** implementation đã được review, dependencies đã được clean, evidence của
  reproducibility run, và phần methods/results interpretation đồng tác giả.
- **B:** final visualizations/tables, README runbook, reproducibility evidence,
  và phần results/limitations interpretation đồng tác giả.
- **Shared:** final report trả lời đủ bảy research questions, repo clean và
  reproducible, và một final artifact manifest liên kết claims với data.

### Reproducibility checklist

README cuối cùng phải document:

- corpus version và source snapshot;
- benchmark version và question counts;
- phiên bản Python/dependency;
- retrieval models và index settings;
- generator model/version, temperature, và prompt version;
- random seeds và các giả định về hardware/runtime;
- commands để rebuild corpus, indexes, predictions, và evaluation tables;
- known limitations và mọi optional components không được chạy.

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

### Weekly handoff rule (Weeks 4–9)

Ở mỗi ranh giới giữa các tuần, các owners publish runnable artifact, config của
nó, tests hoặc validation evidence, và một handoff note ngắn nêu rõ revision
đã dùng cùng các known limitations. Các shared evaluation runs chỉ bắt đầu sau
khi cả hai members xác nhận inputs và settings. Điều này giúp research comparison
gắn với các recorded artifacts thay vì dựa vào trí nhớ hoặc local-only configuration.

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

### Acceptance evidence cho các milestones còn lại

| Milestone | Evidence tối thiểu để chấp nhận |
|-----------|----------------------------|
| **25/10 — RAG V1** | Versioned predictions cover mọi V1 question; smoke check 5 cases có valid citations hoặc explicit failure records; run config đã được lưu. |
| **01/11 — V1 evaluated** | Metrics BM25/Dense có thể reproduce, citation annotations/metric definitions, và ít nhất 20 linked error-analysis examples. |
| **08/11 — RAG V2** | V1-on-V2 baseline và V2 predictions cover cùng một V2 revision; decomposition và evidence trace được giữ lại. |
| **15/11 — V2 evaluated** | So sánh V1/V2 cùng settings, per-category/per-hop results, all-support recall, và ít nhất 15 reviewed errors. |
| **20/11 — Ablations** | Selected experiment(s) có saved configs, raw outputs, result tables, controls check, và interpretation. |
| **27/11 — Final** | Clean reproduction của primary result, report claims có thể truy vết tới artifacts, README commands đã được verify, không có secrets/local caches bị tracked. |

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
| **[V1]** Provider/model thay đổi hoặc API outage khiến predictions không thể reproduce | Trung bình | Pin exact model identifier/settings, lưu run manifest và raw response, giữ lại explicit failures; chỉ rerun dưới một run ID mới. |
| **[V1]** Citation-format drift hoặc malformed model output làm nhiễm evaluation | Trung bình | Yêu cầu structured output, validate citations với retrieved IDs, giữ lại malformed raw output và failure status, test các parser edge cases. |
| **[V1/V2]** Benchmark gold passage IDs không khớp với frozen corpus/index revision | Trung bình | Validate mọi gold IDs trước khi inference/evaluation; ghi lại corpus và benchmark revisions cùng nhau; xử lý mismatches bằng một version mới. |
| **[P5/P8]** Citation metrics trông có vẻ chính xác dù annotation sample nhỏ/thủ công | Trung bình | Report annotation coverage và denominators, double-annotate một pilot, reconcile disagreement, và mô tả claims là exploratory khi phù hợp. |
| **[P9]** Ablations bị confounded bởi thay đổi về model, prompt, hoặc index | Trung bình | Lưu per-run manifests và so sánh configs một cách tự động; mỗi experiment chỉ thay đổi một declared variable. |
| **[P10]** Generated outputs, secrets, hoặc local caches vô tình bị commit | Thấp | Review staged files, ignore `.env`, caches, và machine-specific artifacts; kiểm tra tường minh tracked files trước final push. |
