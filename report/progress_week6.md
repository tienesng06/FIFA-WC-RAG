# Báo cáo tiến độ — đến 15/11/2026

**Đề tài:** Evaluating Retrieval-Augmented Generation for FIFA World Cup Question Answering
**Thành viên:** Member A (Khánh), Member B (Tiến Anh)
**Giai đoạn hiện tại:** đã hoàn thành RAG V2 (query decomposition); đang đánh giá V2.

---

## 1. Tóm tắt

- Đã xây dựng xong toàn bộ hệ thống nền: corpus, hai bộ benchmark, ba phương
  pháp retrieval (BM25, Dense, Hybrid), pipeline RAG V1 có trích dẫn nguồn, và
  quy trình đánh giá kèm phân tích lỗi.
- Đã implement RAG V2 cho câu hỏi phức tạp bằng **query decomposition** (tách
  câu hỏi thành các câu hỏi con) và chạy được end-to-end.
- Kết quả sơ bộ: V2 tìm được nhiều evidence cần thiết hơn V1. Tuy nhiên, khi cho
  V1 cùng số đoạn văn bản, V1 trả lời đúng số câu tương đương V2. Lợi ích của
  decomposition hiện chủ yếu nằm ở việc tìm evidence, chưa thể hiện rõ ở câu
  trả lời.
- Câu hỏi so sánh và câu hỏi cần tính toán số liệu vẫn là điểm yếu chính.

## 2. Tiến độ theo giai đoạn

| Giai đoạn | Nội dung | Trạng thái |
|---|---|---|
| Corpus | Corpus V1 từ bộ dữ liệu Wikipedia trên Kaggle (23 bài về các kỳ World Cup, chia thành 728 đoạn) | Hoàn thành |
| Benchmark | V1: 30 câu hỏi một bước (6 loại). V2: 20 câu hỏi phức tạp (4 loại) | Hoàn thành |
| Retrieval | BM25, Dense và Hybrid (kết hợp hai phương pháp) | Hoàn thành |
| RAG V1 | Sinh câu trả lời bằng LLM, bắt buộc trích dẫn đoạn văn bản làm bằng chứng | Hoàn thành |
| Đánh giá V1 | Metric retrieval, câu trả lời, trích dẫn; phân tích nguyên nhân lỗi | Hoàn thành |
| RAG V2 | Query decomposition; chạy trên benchmark V2 cùng baseline V1 | Hoàn thành |
| Đánh giá V2 | Metric chính thức và phân tích lỗi cho V2 | Đang thực hiện |

## 3. Công việc đã hoàn thành và kết quả đạt được

### 3.1 RAG V1 trên benchmark V1 (30 câu)

| Retriever | Recall@5 | MRR@5 | Trả lời đúng và có trích dẫn đầy đủ | Từ chối trả lời | Độ chính xác trích dẫn |
|---|---|---|---|---|---|
| BM25 | 0.70 | 0.51 | 20/30 | 8 | 1.00 |
| Dense | 0.77 | 0.60 | 22/30 | 6 | 0.97 |
| Hybrid | 0.77 | 0.69 | 23/30 | 6 | 1.00 |

Nhận xét:

- Model hành xử an toàn: khi không tìm được bằng chứng, model từ chối trả lời
  thay vì bịa. Trích dẫn gần như luôn đúng, nên lỗi chủ yếu nằm ở bước
  **retrieval**, không phải ở bước sinh câu trả lời.
- Nguyên nhân lỗi phổ biến nhất là **lệch năm**: các bài về các kỳ World Cup
  có nội dung và cách viết rất giống nhau, nên retriever hay lấy nhầm đoạn của
  một kỳ khác.
- Hybrid xếp đoạn đúng lên cao hơn nhưng không tìm thêm được đoạn đúng nào so
  với Dense. Lý do: các đoạn của kỳ khác năm thường được cả hai phương pháp
  cùng chọn, nên được ưu tiên hơn đoạn đúng.

### 3.2 RAG V2 — query decomposition

Cách hoạt động: LLM tách câu hỏi phức tạp thành 1–4 câu hỏi con; hệ thống tìm
đoạn văn bản cho từng câu hỏi con, gộp lại và loại bỏ trùng lặp, rồi sinh câu
trả lời bằng đúng cách của V1. Nhờ vậy, V1 và V2 chỉ khác nhau ở bước tìm
evidence.

Ví dụ: câu *"Trong các kỳ 1998, 2010, 2018 và 2022, bao nhiêu kỳ có đội vô địch
không phải nước chủ nhà?"* được tách thành 4 câu hỏi con, mỗi câu hỏi chủ nhà
và đội vô địch của một năm. V2 trả lời đúng, còn V1 không tìm đủ thông tin.

Phân công: Member A làm module tách câu hỏi; Member B làm phần kết nối các bước
của pipeline và công cụ chạy thí nghiệm. Hai phần được ghép lại không phát sinh
xung đột.

Kết quả trên benchmark V2 (20 câu). Để so sánh công bằng, nhóm chạy thêm V1
với số đoạn văn bản xấp xỉ V2 (cột giữa):

| Chỉ số | V1 (5 đoạn) | V1 (10 đoạn) | V2 (~10 đoạn) |
|---|---|---|---|
| Tỉ lệ đoạn bằng chứng cần thiết được tìm thấy | 0.36 | 0.45 | 0.55 |
| Tỉ lệ bài liên quan được tìm thấy | 0.59 | 0.76 | 0.80 |
| Số câu trả lời đúng (chấm sơ bộ) | 9/20 | 12/20 | 12/20 |

Theo loại câu hỏi (số câu trả lời đúng, chấm sơ bộ):

| Loại câu hỏi | V1 (5 đoạn) | V1 (10 đoạn) | V2 |
|---|---|---|---|
| Nhiều tài liệu | 3/5 | 5/5 | 4/5 |
| So sánh | 1/5 | 1/5 | 1/5 |
| Nhiều bước suy luận | 5/5 | 5/5 | 5/5 |
| Tổng hợp / đếm | 0/5 | 1/5 | 2/5 |

Nhận xét:

- V2 tìm được nhiều evidence cần thiết nhất, và giúp rõ nhất ở loại câu hỏi
  tổng hợp / đếm.
- Khi V1 được cho cùng số đoạn văn bản, số câu trả lời đúng của hai bên bằng
  nhau. Vì vậy, khi đánh giá chính thức, nhóm luôn báo cáo kèm cấu hình kiểm
  soát này để không đánh giá quá cao hiệu quả của decomposition.
- Câu hỏi so sánh chưa cải thiện ở cấu hình nào.
- Kết quả trả lời đúng hiện là chấm sơ bộ; đánh giá chính thức đang được thực hiện.

## 4. Khó khăn và vấn đề đang gặp phải

### 4.1 Dữ liệu và benchmark

- **Dữ liệu còn đơn giản.** Bộ dữ liệu Kaggle chỉ có văn bản thuần, bị mất các
  bảng tỉ số và thống kê. Vì vậy, nhiều câu hỏi so sánh và tổng hợp thiếu số
  liệu để trả lời.
- **Benchmark còn nhỏ** (50 câu). Chênh lệch vài câu giữa các phương pháp chưa
  đủ để kết luận chắc chắn.

### 4.2 Retrieval

- **Lệch năm:** retriever hay lấy nhầm đoạn của kỳ World Cup khác năm. Đây vẫn
  là lỗi chính ở cả V1 và V2.
- **Chia đoạn chưa tốt:** có trường hợp câu bị cắt ngang giữa hai đoạn, làm
  mất thông tin quan trọng (ví dụ tên đội vô địch nằm ở đoạn trước).
- **Hybrid chưa cải thiện như kỳ vọng**, do các đoạn sai năm được cả hai phương
  pháp cùng ưu tiên.

### 4.3 Đánh giá

- **Chấm trích dẫn tốn nhiều công sức** vì phải chấm tay từng ý trong câu trả
  lời. Nhóm đã xây dựng hướng dẫn chấm và cho hai thành viên chấm chung một mẫu
  để thống nhất tiêu chí.
- **Metric khớp chính xác (exact match) không phù hợp**, vì model trả lời bằng
  câu đầy đủ thay vì chỉ ghi đáp án. Nhóm dùng thêm metric khớp từng phần và
  chấm tay.

### 4.4 RAG V2

- **So sánh V1 và V2 dễ bị sai lệch:** V2 đưa vào nhiều đoạn văn bản hơn V1,
  nên một phần cải thiện có thể chỉ do có nhiều thông tin hơn. Nhóm xử lý bằng
  cách thêm cấu hình kiểm soát như ở mục 3.2.
- **Lỗi trong prompt tách câu hỏi** làm một số lần chạy phải thử lại. Lỗi đã
  được sửa; các thí nghiệm V2 sẽ được chạy lại để có kết quả chính thức.

## 5. Kế hoạch thực hiện trong thời gian tới

Từ nay đến khi kết thúc đồ án, nhóm ưu tiên **mở rộng dữ liệu và benchmark**
trước. Đây là hai hạn chế lớn nhất hiện tại (mục 4.1): nếu chưa khắc phục thì
mọi so sánh giữa các phương pháp vẫn dựa trên ít câu hỏi và thiếu evidence. Sau
đó nhóm dùng bộ dữ liệu mới để đánh giá lại và tiếp tục cải tiến các phương pháp.

**1. Bổ sung dữ liệu (ưu tiên cao nhất)**

- Xây corpus mới từ Wikipedia, giữ lại các bảng tỉ số và thống kê giải mà
  corpus Kaggle đang thiếu. Đây là nguyên nhân chính khiến các câu so sánh và
  tổng hợp chưa trả lời được.
- Cải thiện cách chia đoạn: chia theo ranh giới câu và gắn tên giải đấu, năm
  vào mỗi đoạn, để giảm lỗi mất thông tin và lỗi lệch năm (mục 4.2).
- Corpus hiện tại được giữ lại làm mốc so sánh.

**2. Mở rộng benchmark (ưu tiên cao)**

- Bổ sung câu hỏi, nhất là các loại so sánh, tổng hợp và nhiều bước suy luận,
  để kết quả đủ tin cậy khi so sánh các phương pháp.
- Câu hỏi mới vẫn được viết từ corpus, độc lập với kết quả của hệ thống, và có
  hai người kiểm tra chéo.

**3. Đánh giá lại các phương pháp trên dữ liệu mới**

- So sánh BM25, Dense, Hybrid và RAG V1 / V2 trên corpus và benchmark mới, đồng
  thời đối chiếu với kết quả hiện tại để thấy tác động của dữ liệu.
- Hoàn thiện đánh giá V2 theo từng loại câu hỏi và phân tích lỗi, luôn kèm cấu
  hình kiểm soát để so sánh công bằng.

**4. Tiếp tục cải tiến phương pháp**

- Thí nghiệm có kiểm soát về số đoạn văn bản đưa vào model và loại retriever.
- Thử các cách giảm lỗi lệch năm, ví dụ ưu tiên đoạn đúng năm hoặc xếp hạng
  lại kết quả tìm kiếm.
- Bổ sung metric đánh giá câu trả lời phù hợp hơn exact match.

**5. Hoàn thiện đồ án**

- Tổng hợp kết quả để trả lời các câu hỏi nghiên cứu và viết báo cáo cuối kèm
  phần hạn chế.
- Hoàn thiện tài liệu hướng dẫn và đảm bảo các kết quả chính tái lập được.
