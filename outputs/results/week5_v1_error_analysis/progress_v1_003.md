# Progress — Case study v1_003: Dense abstains on an easy question, BM25 answers

Phần mở rộng của Week 5 error analysis (`report.md` cùng thư mục). Ghi lại cách
đo và kết quả đo cho một failure mà error analysis đã gán mã **R-CUTOFF**.
Chỉ dùng hai run V1 đã freeze; không có thay đổi code hay config.

## 1. Câu hỏi và kết quả

| | |
|---|---|
| Question ID | `v1_003` (type `champion`) |
| Question | Which team won the 1998 FIFA World Cup? |
| Gold answer | France |
| Relevance set (`acceptable_passages`) | `1998_FIFA_World_Cup_chunk_029` (gold), `1998_FIFA_World_Cup_chunk_001`, `1986_FIFA_World_Cup_chunk_006`, `2010_FIFA_World_Cup_chunk_024` |

| Run | Answer | answer_label | Retrieval hit @5 |
|---|---|---|---|
| BM25 `20261030-194900_v1_bm25_k5` | France won the 1998 FIFA World Cup, defeating defending champions Brazil 3–0 in the final to win their first title. `[1998_FIFA_World_Cup_chunk_001]` | correct, fully supported | Có (rank 5) |
| Dense `20261030-194956_v1_dense_k5` | Cannot be determined from the given evidence. | abstained | Không (rank 6) |

Cả hai run dùng cùng generator (`dsv4flash`, deepseek-v4-flash, temperature 0.0),
cùng prompt và benchmark v1-r2, nên khác biệt nằm ở retrieval.

## 2. Cách đo

1. Đọc `retrieved_passages` của `v1_003` trong `predictions.jsonl` của mỗi run
   (top-5 thực sự đưa vào prompt).
2. Load lại index đã freeze (`data/indices/v1/{bm25,dense}`) và retrieve top-7
   để thấy chunk ngay ngoài cutoff. Thứ hạng top-5 trùng với predictions.
3. Đọc toàn văn từng chunk trong `data/processed/v1/chunks.jsonl`, đặc biệt
   chunk liền kề `1974_FIFA_World_Cup_chunk_010` / `chunk_011`.
4. So thứ hạng chunk relevant đầu tiên với `first_relevant_rank_top100` trong
   `benchmark/annotations/v1_error_analysis.json`.

Lệnh tái hiện (không gọi LLM):

```bash
PYTHONPATH=. .venv/bin/python -c "
from src.utils.io_utils import corpus_paths
from src.retrieval.bm25_retriever import BM25Retriever
from src.retrieval.dense_retriever import DenseRetriever
p=corpus_paths('v1'); q='Which team won the 1998 FIFA World Cup?'
for n,r in [('bm25',BM25Retriever.load(p['bm25_index'])),('dense',DenseRetriever.load(p['dense_index']))]:
    print('==',n)
    for i,x in enumerate(r.retrieve(q,top_k=7),1): print(i,x['chunk_id'],round(x['score'],3),len(x['text']))
"
```

## 3. Kết quả đo

Thứ hạng (★ = thuộc relevance set; cột cuối là độ dài chunk, ký tự):

| Rank | BM25 | score | len | Dense | score | len |
|---|---|---|---|---|---|---|
| 1 | 1974_chunk_011 | 14.582 | 312 | 1974_chunk_011 | 0.649 | 312 |
| 2 | 1998_chunk_003 | 13.298 | 532 | 1998_chunk_032 | 0.643 | 160 |
| 3 | 1994_chunk_001 | 13.124 | 1769 | 1998_chunk_004 | 0.594 | 1845 |
| 4 | 1998_chunk_035 | 12.990 | 294 | 1978_chunk_001 | 0.576 | 1851 |
| 5 | **★ 1998_chunk_001** | 12.958 | 1428 | 1994_chunk_001 | 0.574 | 1769 |
| 6 | 1958_chunk_009 | 12.741 | 1744 | **★ 1998_chunk_001** | 0.566 | 1428 |
| 7 | 2006_chunk_001 | 12.672 | 1945 | 1978_chunk_015 | 0.552 | 95 |

Gold passage chunk_029 (trận chung kết) không nằm trong top-7 của retriever nào;
cả hai chỉ có thể trả lời nhờ `acceptable_passages` chunk_001.

## 4. Nguyên nhân

Có 3 nguyên nhân cùng lúc:

1. **Chunk bị cắt mất chủ ngữ.** Câu gốc trong bài 1974 là "France have also
   held both trophies… by winning the 1998 FIFA World Cup followed by the UEFA
   Euro 2000." Khi chia chunk, "France" nằm ở chunk_010; chunk_011 bắt đầu bằng
   "…in a different order, by winning the 1998 FIFA World Cup…". Chunk_011 ngắn
   (312 ký tự) và khớp mạnh với câu hỏi ("won", "1998 FIFA World Cup") nên
   **cả BM25 lẫn Dense** đều xếp nó hạng 1, nhưng nó không còn tên đội vô địch.
   Một slot top-5 bị chiếm bởi chunk vô dụng.
2. **Dense ưu tiên độ giống bề mặt về chủ đề.** Các chunk nói *về* World Cup 1998
   nhưng không chứa người thắng (bảng xếp hạng FIFA chunk_032 chỉ 160 ký tự, bốc
   thăm vòng loại chunk_004) và các đoạn tóm tắt của giải *khác năm* (1978,
   1994) đều vượt chunk_001. Chunk_001 là đoạn mở đầu dài, phủ nhiều chủ đề
   (chủ nhà, thời gian, thể thức) nên embedding bị "pha loãng". Điểm Dense rất
   sát nhau (0.566–0.649), nên chênh lệch nhỏ cũng đẩy chunk đúng ra ngoài.
3. **Cutoff k=5.** Chunk đúng ở rank 6 với Dense. Chỉ cần k=6 là nó đã nằm trong
   context. Vì vậy error analysis gán câu này mã **R-CUTOFF**.

**So sánh với BM25:** BM25 trả lời đúng câu này. Chunk đúng ở hạng 5 (nhờ khớp
từ "won … 1998 FIFA World Cup" trong đoạn mở đầu), model trả lời "France" và
trích dẫn đầy đủ. Lợi thế rất mong manh: BM25 cũng bị chunk_011 chiếm rank 1 và
chunk_001 chỉ hơn rank 6 (1958_chunk_009) 0.217 điểm.

Generator hành xử đúng ở cả hai run: Dense không có evidence nên abstain thay vì
đoán, BM25 có evidence nên trả lời và trích đúng chunk.

## 5. Ý nghĩa cho báo cáo

- Ví dụ tốt cho RQ3: Dense thua BM25 ở một câu "dễ" không phải vì generator, mà vì
  (1) lỗi chunking và (2) Dense xếp chủ đề gần đúng trên nội dung trả lời.
- BM25 và Dense sai ở các câu khác nhau: hợp top-5 của hai retriever đạt R@5 = 0.93
  (28/30, tính từ `retrieved_passages` của hai run), nên đây là lý do để thử kết
  hợp hai retriever (hybrid/RRF).
- Hướng sửa có thể đo ở các bước sau (chưa thực hiện trong V1):
  - chunking theo ranh giới câu hoặc tăng overlap để không mất chủ ngữ;
  - ablation k=10 (6/16 retrieval miss @5 ở hai run có chunk relevant ở rank 6–10,
    theo `first_relevant_rank_top100` trong `v1_error_analysis.json`);
  - reranker hoặc ưu tiên chunk thuộc bài cùng năm với câu hỏi (cũng nhắm R-YEAR-DRIFT).

## 6. Giới hạn

- Một case trong benchmark 30 câu; dùng làm minh hoạ, không phải bằng chứng thống kê.
- Nhãn answer/citation của hai run vẫn ở trạng thái `draft` (claude-draft), chờ người duyệt.
