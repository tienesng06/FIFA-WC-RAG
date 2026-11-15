# Báo cáo tiến độ — đến 15/11/2026

**Đề tài:** Evaluating Retrieval-Augmented Generation for FIFA World Cup Question Answering
**Thành viên:** Member A (Khánh), Member B (Tiến Anh)
**Giai đoạn hiện tại:** Phase 7 (RAG V2, query decomposition) đã chạy end-to-end;
Phase 8 (Evaluate V2) đang thực hiện, chậm so với kế hoạch (hạn theo PLAN: 15/11).

---

## 1. Tóm tắt

- Đã hoàn thành Phase 0–6: corpus V1, benchmark V1/V2, ba baseline retrieval
  (BM25, Dense, Hybrid RRF), pipeline RAG V1 có citation, và đánh giá V1 kèm
  error analysis.
- Tuần 6: implement RAG V2 bằng **query decomposition** và chạy được end-to-end
  trên benchmark V2 (20 câu). Chạy thêm baseline V1-on-V2 với cùng retriever,
  generator và prompt để so sánh.
- Kết quả sơ bộ: V2 đưa được nhiều evidence cần thiết vào context hơn
  (passage recall 0.36 → 0.55, document recall 0.59 → 0.80). Số câu trả lời
  đúng tăng từ 9 lên 12 trên 20 câu.
- **Run kiểm soát** (V1 với k = 10, số passage xấp xỉ V2) cũng đạt 12/20 câu
  đúng. Vậy phần lớn cải thiện về câu trả lời đến từ việc có **nhiều context
  hơn**, chưa chứng minh được là nhờ decomposition. V2 vẫn hơn ở độ phủ evidence
  (passage recall 0.55 so với 0.45).
- Nhóm comparison và các phép tính số học vẫn là điểm yếu chính ở mọi cấu hình.
- Bộ test tự động: 205 test, tất cả pass.

## 2. Tiến độ theo phase

| Tuần | Phase | Nội dung | Trạng thái |
|---|---|---|---|
| 1 | P0–P1 | Scope, corpus V1 (Kaggle Wikipedia, 23 tài liệu → 728 chunk, có manifest SHA-256) | Hoàn thành |
| 2 | P2 | Benchmark V1 (30 câu đơn, 6 loại) và V2 (20 câu compositional, 4 loại × 5) | Hoàn thành |
| 3 | P3 | BM25 và Dense (all-MiniLM-L6-v2 + FAISS); thêm Hybrid RRF làm Baseline C | Hoàn thành |
| 4 | P4 | RAG V1: prompt builder, generator (DeepSeek V4 Flash, temperature 0), kiểm tra citation, run manifest | Hoàn thành |
| 5 | P5–P6 | Metrics retrieval/answer/citation, citation annotation theo claim, error taxonomy | Hoàn thành |
| 6 | P7 | RAG V2 (query decomposition), V1-on-V2 baseline, V2-on-V2 run | Code hoàn thành và đã sửa lỗi prompt; chờ chạy lại để freeze |
| 7 | P8 | Evaluate V2: metric chính thức, all-support recall, error analysis V2 | Đang thực hiện; đã có metric retrieval sơ bộ và run kiểm soát k = 10 |

## 3. Công việc đã hoàn thành và kết quả đạt được

### 3.1 RAG V1 trên benchmark V1 (30 câu, k = 5)

| Retriever | Recall@1 | Recall@5 | MRR@5 | Grounded success | Abstain | Citation P / R (strict) |
|---|---|---|---|---|---|---|
| BM25 | 0.433 | 0.700 | 0.514 | 20/30 | 8 | 1.00 / 0.97 |
| Dense | 0.500 | 0.767 | 0.601 | 22/30 | 6 | 0.97 / 1.00 |
| Hybrid RRF\* | 0.633 | 0.767 | 0.689 | 23/30 | 6 | 1.00 / 1.00 |

\* Hybrid RRF là ablation thêm (Baseline C), chạy với cùng generator và prompt.
Nhãn citation của cả ba run đã được duyệt. Nhãn root cause của Hybrid đã duyệt,
của BM25/Dense còn ở bản draft.

*Grounded success* là câu có evidence đúng trong top-k, trả lời đúng, và mọi
claim đều được citation hỗ trợ đầy đủ.

Nhận xét:

- Generator hành xử an toàn: khi không retrieve được evidence, model abstain
  thay vì bịa (14/16 retrieval miss ở BM25/Dense). Citation precision gần tuyệt
  đối, nên lỗi chủ yếu nằm ở **retrieval**, không ở generation (RQ4).
- Nguyên nhân lỗi phổ biến nhất là **R-YEAR-DRIFT**: retriever lấy đoạn của
  một kỳ World Cup khác năm có nội dung tương tự.
- Hybrid RRF xếp chunk đúng lên cao hơn (Recall@1 và MRR tăng) nhưng Recall@5
  không tăng. 4/7 lỗi của Hybrid là *fusion loss*: một retriever riêng đã đưa
  chunk đúng vào top-5, nhưng chunk khác năm xuất hiện ở cả hai danh sách nên
  được cộng điểm hai lần và đẩy chunk đúng xuống (RQ3).

### 3.2 RAG V2 — query decomposition (Tuần 6)

Pipeline:

1. LLM tách câu hỏi thành 1–4 câu hỏi con độc lập.
2. Retrieve top-5 cho câu gốc và từng câu con.
3. Gộp evidence và bỏ trùng theo `chunk_id`, ghi lại câu con nào tìm ra passage nào.
4. Sinh câu trả lời bằng **đúng** prompt và generator của V1.

Do đó V1 và V2 chỉ khác nhau ở cách thu thập evidence.

Phân công:

- Member A: module decomposition (structured JSON output, retry có giới hạn) và config.
- Member B: orchestration, runner chọn được V1/V2 và benchmark, trace evidence, test.

Kết quả trên benchmark V2 (20 câu, retriever Hybrid, `deepseek-v4-flash`). Cột
giữa là **run kiểm soát**: V1 với k = 10, để số passage trong prompt xấp xỉ V2.

| Chỉ số | V1-on-V2 (k = 5) | V1-on-V2 (k = 10, kiểm soát) | V2-on-V2 (k = 5 mỗi query) |
|---|---|---|---|
| Passage recall (gold passage nằm trong evidence) | 20/55 = 0.36 | 25/55 = 0.45 | 30/55 = 0.55 |
| Document recall | 27/46 = 0.59 | 35/46 = 0.76 | 37/46 = 0.80 |
| Câu có **mọi** gold document trong evidence | 11/20 | 13/20 | 15/20 |
| Câu có **mọi** gold passage trong evidence | 5/20 | 7/20 | 6/20 |
| Câu trả lời đúng (chấm sơ bộ\*\*) | 9/20 | 12/20† | 12/20 |
| Abstain | 9 | 7 | 7 |
| Số passage trung bình trong prompt | 5 | 10 | 10.6 (6–22) |
| Decomposition thành công | — | — | 20/20 (1 câu cần retry) |
| Chi phí API | $0.006 | $0.010 | $0.014 |

† Trong 12 câu đúng có v2_002: đáp án đúng nhưng không có citation inline, và
citation trong mảng không hỗ trợ claim về 1998. Ở đánh giá chính thức, câu này
sẽ là lỗi citation.

\*\* Chấm thủ công sơ bộ, chưa có metric tự động và chưa được hai thành viên
đối chiếu. Đánh giá chính thức (EM/F1, citation, all-support recall) thuộc Tuần 7.

Theo loại câu hỏi (số câu trả lời đúng, sơ bộ):

| Loại | V1 k = 5 | V1 k = 10 | V2 | Ghi chú |
|---|---|---|---|---|
| multi_document | 3/5 | 5/5† | 4/5 | v2_005 chỉ đúng ở k = 10 (lấy được đoạn năm 2022); V2 bỏ sót đoạn này |
| comparison | 1/5 | 1/5 | 1/5 | 4 câu so sánh tỉ số và số bàn trận chung kết abstain ở mọi cấu hình |
| multi_hop | 5/5 | 5/5 | 5/5 | Câu hỏi đã chứa sẵn fact trung gian nên V1 cũng làm được |
| aggregation | 0/5 | 1/5 | 2/5 | v2_016 chỉ V2 trả lời đúng, nhờ tách thành 4 câu con theo năm |

Nhận xét sơ bộ:

- Khi số passage tương đương, V1 và V2 trả lời đúng **cùng số câu** (12/20),
  nhưng không trùng câu: V2 giải được v2_016 (aggregation), còn V1 k = 10 giải
  được v2_005.
- V2 có độ phủ evidence tốt hơn với số passage gần bằng (passage recall 0.55 so
  với 0.45, đủ mọi gold document 15 so với 13). Tuy vậy, trên 20 câu, lợi thế
  này chưa chuyển thành nhiều câu trả lời đúng hơn.
- Vì vậy, khi so sánh V1 và V2 chính thức ở Tuần 7, nhóm sẽ báo cáo cả run kiểm
  soát để không gán nhầm hiệu ứng "nhiều context hơn" cho decomposition.

Ví dụ decomposition:

> *Among the 1998, 2010, 2018, and 2022 World Cups, how many were won by a team other than the host nation?*
> → 4 câu con "Who hosted the {năm} FIFA World Cup and which team won it?". V2 trả lời đúng "Three", trong khi V1 abstain.

## 4. Khó khăn và vấn đề đang gặp phải

### 4.1 Dữ liệu và benchmark

- **Corpus Kaggle khá đơn giản và thiếu bảng.** Kaggle chỉ có văn bản thuần,
  không giữ bảng tỉ số và thống kê, nên nhiều câu comparison/aggregation thiếu
  evidence dạng số. Hướng xử lý: corpus V1.1 bổ sung từ Wikipedia, làm thành một
  corpus version riêng để không phá so sánh hiện tại.
- **Benchmark nhỏ** (30 + 20 câu). Chênh lệch 1–3 câu chưa đủ để kết luận
  thống kê; nhóm báo cáo số đếm kèm mẫu số và dùng case study để giải thích.
- **Câu hỏi có nhiều đoạn trả lời hợp lệ.** Benchmark V1 được sửa thành revision
  `v1-r2` với trường `acceptable_passages`, để không phạt retriever khi lấy một
  đoạn khác nhưng cũng chứa đáp án.

### 4.2 Retrieval

- **Lệch năm (R-YEAR-DRIFT).** Các bài World Cup có cấu trúc và từ vựng rất
  giống nhau, nên retriever hay lấy đoạn của kỳ khác. Đây vẫn là nguyên nhân
  chính ở V2: ví dụ câu so sánh trận chung kết 1970/1998 lấy về các trận chung
  kết 1950/1958/2006.
- **Lỗi chunking.** Ví dụ ở câu v1_003: "France" nằm ở cuối chunk trước, chunk
  sau chứa "...winning the 1998 FIFA World Cup" nhưng mất chủ ngữ. Cả BM25 và
  Dense đều xếp chunk này hạng 1 dù nó không chứa đáp án.
- **Hybrid RRF không cải thiện Recall@5** vì fusion loss (mục 3.1). Tham số RRF
  (`rrf_k = 60`, `candidate_k = 50`) được cố định trước, không tune trên
  benchmark, để tránh overfit.

### 4.3 Generation và citation

- **Đánh giá citation cần chấm tay theo từng claim.** Nhóm xây guideline, thang
  hỗ trợ 0/1/2, và pilot double-annotation (10 câu) để thống nhất tiêu chí trước
  khi chấm toàn bộ.
- **EM bằng 0** dù câu trả lời đúng, vì model trả lời bằng câu đầy đủ kèm
  citation. Vì vậy nhóm dùng thêm token F1 và chấm answer label thủ công.

### 4.4 RAG V2

- **Prompt decomposition ghi sai tên key** (`sub_question` thay vì
  `sub_questions`). Test bằng API giả không phát hiện; khi chạy API thật có 1/20
  câu bị parser từ chối ở lần đầu và phải retry. **Đã sửa** (prompt version
  `query-decomposition-v2-002`), kèm test kiểm tra prompt và parser dùng cùng
  tên key. Sẽ có hiệu lực ở lần chạy freeze tiếp theo.
- **So sánh V1 và V2 không công bằng nếu chỉ dùng k = 5.** V2 đưa trung bình
  10.6 passage vào prompt, V1 chỉ có 5. Run kiểm soát V1 k = 10 xác nhận lo ngại
  này: V1 cũng đạt 12/20, nên phần lớn cải thiện đến từ việc có nhiều context
  hơn (mục 3.2).
- **Một regression:** v2_005 chuyển từ trả lời một phần sang abstain, dù cả hai
  run đều thiếu passage năm 2022.
- **Provenance.** Run V1-on-V2 k = 5 và run V2 được chạy khi phần merge code
  decomposition chưa được commit, nên `git_commit` trong manifest chưa trỏ đúng
  code đã chạy. Sẽ chạy lại sau khi commit bản sửa prompt (chi phí khoảng
  $0.02). Run kiểm soát k = 10 đã chạy trên commit `ff56026` nên không bị ảnh
  hưởng.
- **Hoàn thiện các phần còn sót của Tuần 6:**
  - Runner từ chối config khi giới hạn số câu con của decomposer và của pipeline khác nhau.
  - Run metadata ghi thêm version của decomposer.
  - README cập nhật lệnh chạy V1/V2.
  - Thay các test placeholder bằng test kiểm tra record V2 giữ đủ mọi trường của V1, để cùng script đánh giá chấm được cả hai.
  - Hiện có 205 test, tất cả pass.

### 4.5 Quy trình làm việc nhóm

- Một lần revert nhầm một merge PR trên GitHub làm mất code trên `main`, đã khôi
  phục bằng revert-of-revert và kiểm tra lại toàn bộ test và metrics.
- Hai thành viên làm song song trên các branch riêng. Interface giữa
  decomposition và orchestration được chốt bằng một contract viết sẵn (dict
  `sub_questions` / `status` / `metadata`), nên khi merge không có conflict.

## 5. Kế hoạch thực hiện trong thời gian tới (hoàn tất Tuần 7 — Evaluate V2)

Theo PLAN, Tuần 7 kết thúc ngày 15/11. Nhóm đang chậm vì cần sửa prompt và
freeze lại các run trước khi chấm tay. Nếu chấm trên run chưa freeze, kết quả
sẽ phải làm lại.

1. Commit bản sửa prompt decomposition, rồi chạy lại và freeze V1-on-V2
   (k = 5 và k = 10) và V2-on-V2.
2. Chốt chính sách `max_evidence` (giữ không giới hạn, hoặc giới hạn bằng số
   passage của V1), dựa trên kết quả run kiểm soát ở mục 3.2.
3. Tính metric chính thức: Recall@k, EM/F1, citation P/R, passage-level và
   document-level all-support recall, theo `question_type` và `num_hops`.
4. Error analysis ít nhất 15 lỗi V2, với một mẫu chung được hai thành viên chấm
   độc lập rồi đối chiếu.
5. Duyệt nhãn root cause còn ở bản draft của BM25/Dense (`v1_error_analysis.json`).
