# Hội thoại, dữ kiện và đánh giá RAG điện thoại — 29/10/2026

**Cập nhật chế độ offline:** CLI chat hiện không gọi API mặc định; chỉ `--enable-llm` mới bật sinh văn bản. Bản tổng hợp catalog theo mẫu không được dùng làm kết quả generation LLM. Hướng dẫn và công cụ tổng hợp nhãn người: [OFFLINE_WORKFLOW.md](OFFLINE_WORKFLOW.md). API study dưới đây vẫn giữ trạng thái chưa đánh giá, không có lượt Gemini mới trong đợt offline.

Tài liệu mô tả phần đã triển khai/chạy, phân biệt kiểm thử phần mềm, nhãn tiêu chí tự động và đánh giá chất lượng của người thật. Không coi các kết quả dưới đây là hoàn thành toàn bộ nghiên cứu.

## 1. Thành phần đã cập nhật

`handset_dialogue.py` cung cấp trạng thái và facts cho nhánh `chat_app.py --handsets`:

- Giữ hãng, model, dung lượng, RAM và mạng qua các câu nối tiếp; rewrite mang lại các điều kiện đã giữ, không chỉ câu hỏi mới.
- Lưu nhu cầu mềm như chơi game/chụp ảnh/pin lâu trong phiên, tách khỏi thông số bắt buộc. Không coi một máy là chơi game tốt chỉ vì người dùng có nhu cầu đó. Reset xóa trạng thái; đây chưa phải sở thích dài hạn được học từ hành vi.
- Tránh hãng không để lại điều kiện nhà sản xuất hoặc model cũ mâu thuẫn. Ví dụ `Samsung Galaxy S21 128GB` → `không phải Samsung` không bị buộc tìm lại Samsung.
- Chuẩn hóa dung lượng từ metadata, gồm MB/GB/TB và pin ghi `Milliamp Hours`; giữ quote/đường dẫn trường để kiểm tra. Nhiều giá trị mâu thuẫn được giữ unknown.
- Trích tên chip chỉ khi xuất hiện trong trường CPU/processor hoặc features/description catalog, có quote chính xác. Không suy chip từ tên máy, review hoặc ảnh.
- RAM lớn hơn 32GB hoặc bằng/lớn hơn storage được gắn `ram_capacity_requires_review` và đưa giá trị chuẩn hóa về unknown. Đây là heuristic bảo thủ cần người kiểm tra, không phải khẳng định giới hạn phần cứng phổ quát hay đã tìm được RAM đúng.

Thẻ sản phẩm trong giao diện hiển thị ghi chú khi RAM cần kiểm tra, để không trình bày giá trị nghi vấn như thông số đã được xác nhận.

Không sửa dataset/features/18 model đã đóng băng ở đợt trước; các thay đổi facts là lớp phục vụ và audit. Muốn sửa dữ liệu train phải tạo phiên bản mới và chạy lại thí nghiệm.

Sơ đồ tự tạo, chỉnh sửa được: [SVG](handset_figures/handset_conversational_rag.svg), [draw.io](handset_figures/handset_conversational_rag.drawio). Code tạo sơ đồ: `scripts/generate_handset_rag_figure.py`.

## 2. Kết quả audit thông số

Trên 1.002 ứng viên điện thoại:

| Fact có giá trị | Trước | Sau chuẩn hóa/extraction và quarantine |
|---|---:|---:|
| Storage | 811 | 833 |
| RAM | 368 | 269 |
| Battery capacity | 81 | 102 |
| Có processor claim kèm nguồn | 0 | 205 |

RAM giảm vì **118 giá trị nghi vấn bị ngừng coi là dữ kiện xác minh**, không vì đã tự sửa sang một số khác. Trước quarantine, chuẩn hóa đơn vị nhận được 387 giá trị RAM; 118 trong số đó cần kiểm tra. Giá trị thiếu/không chắc không được diễn giải là máy không có tính năng.

Artifact: `data_discovery/handset_fact_audit_v3/summary.json`, `facts.jsonl`; bảng cần người kiểm tra: [manual_handset_suspicious_ram.csv](../evaluation/manual_handset_suspicious_ram.csv). Các nhãn người vẫn trống. V1/v2 audit được giữ lịch sử, không dùng số tăng coverage của bản trước quarantine như trạng thái hiện hành.

## 3. Bộ câu hỏi và qrels

`evaluation/handset_benchmark_v1` có 72 câu Việt–Anh:

- 64 câu truy hồi, từ 16 nhóm tiêu chí catalog, mỗi nhóm hai ngôn ngữ × hai cách diễn đạt.
- Tám nhóm dùng phát triển, tám nhóm dùng kiểm tra; các paraphrase cùng tiêu chí không vượt nhóm.
- Tám câu kiểm tra từ chối khi thiếu giá hoặc ngoài phạm vi, chia 4/4 cho hai cohort.

Đây là **câu hỏi do người phát triển soạn theo mẫu catalog**, không phải hội thoại thu thập từ người dùng hoặc supervision query–user–item để train joint. Cùng catalog đã được xem từ trước; không gọi đây là external benchmark chưa từng quan sát.

Qrels được tính độc lập từ trường metadata thô bởi `prepare_handset_benchmark.py`, không gọi planner/fact parser của ứng dụng: `relevant` khi trường có giá trị đáp ứng mọi tiêu chí; `irrelevant` khi có mâu thuẫn rõ; `unjudged` khi thiếu bằng chứng. Không dùng review, nhãn tương lai hoặc sản phẩm đích để viết lại câu hỏi. Nhãn này đo độ khớp tiêu chí metadata, **không phải relevance do người đánh giá hoặc chân lý ngoài đời**.

Hai encoder pinned được chạy tách process để giảm RAM, cache 144 chuỗi original/rewrite có hash benchmark/runtime/source. Thử BM25, dense text, CLIP, hybrid, hybrid+guard và rewrite+hybrid+guard; trọng số RRF giữ (1,1,0,5), constant 60, 80 ứng viên/kênh, không tối ưu theo test. Không gán tùy ý các câu hỏi cho user Amazon để tạo bằng chứng cá nhân hóa.

## 4. Công thức và cách tổng hợp

Với top-K $L_q$, tập metadata-relevant $R_q$, nhãn nhị phân $y_{q,j}$ và thứ hạng relevant đầu tiên $r_q$:

$$
P_q@K=\frac{|L_q\cap R_q|}{K},\quad
R_q@K=\frac{|L_q\cap R_q|}{|R_q|},\quad
MRR_q@K=\frac{\mathbf1[r_q\le K]}{r_q}.
\tag{20}
$$

$$
NDCG_q@K=\frac{\sum_{j=1}^K y_{q,j}/\log_2(j+1)}
{\sum_{j=1}^{\min(K,|R_q|)}1/\log_2(j+1)},\quad
Coverage@K=\frac{|\bigcup_q L_q|}{|\mathcal I|}.
\tag{21}
$$

Các câu paraphrase/ngôn ngữ được trung bình trong nhóm tiêu chí trước, rồi trung bình các nhóm. Không coi 32 câu là 32 người độc lập và không đưa khoảng tin cậy người dùng từ bộ này. `unjudged` tính 0 trong P/R/NDCG thông thường, đồng thời báo cáo tỷ lệ unjudged để tránh nhầm thiếu metadata thành đã chứng minh không liên quan.

## 5. Kết quả nhóm kiểm tra

Tám nhóm tiêu chí, 32 câu truy hồi; bốn câu từ chối được tính riêng:

| Cách truy hồi | P@10 | Recall@10 | NDCG@10 | MRR@10 |
|---|---:|---:|---:|---:|
| BM25 | 0,4281 | 0,1526 | 0,4375 | 0,6112 |
| Dense text | 0,3125 | 0,0920 | 0,3487 | 0,6279 |
| CLIP | 0,3875 | 0,1008 | 0,4188 | 0,6066 |
| Hybrid | 0,5688 | 0,1762 | 0,6000 | 0,8409 |
| Hybrid + guard | 0,9031 | 0,3171 | 0,9209 | 1,0000 |
| Rewrite + hybrid + guard | 0,9281 | 0,3338 | 0,9317 | 0,9635 |

Guard từ chối đúng 4/4 câu ngoài phạm vi/thiếu giá của cohort kiểm tra và 4/4 của cohort phát triển. Ở rewrite+guard, khoảng 6,91% kết quả top-10 thuộc unjudged do thiếu metadata đối chiếu. Không có kết quả known-irrelevant trong top-10 ở phép đối chiếu này; điều đó **không chứng minh không có lỗi thực tế** vì nhãn lẫn catalog đều cần kiểm tra.

Coverage@10 của rewrite+guard khoảng 0,1188. NDCG@10 tách ngôn ngữ: tiếng Việt 0,9247, tiếng Anh 0,9387; mẫu quá nhỏ và theo template để kết luận khả năng tiếng Việt tổng quát. Recall@10 thấp hơn precision vì nhiều tiêu chí có hàng chục/hàng trăm sản phẩm relevant, chỉ lấy 10 sản phẩm.

Artifact hiện hành: [test v2](../evaluation/results_handset_rag_test_v2/report.md), [development v2](../evaluation/results_handset_rag_dev_v2/report.md). V1 được chạy trước mẫu sinh câu trả lời; sau khi phát hiện RAM nghi vấn trên câu development đã thêm quarantine và kiểm tra hồi quy v2. Điểm retrieval v1/v2 không thay đổi. **V2 dùng lại test đã xem, không coi là phép kiểm tra độc lập mới.** Không thay trọng số retrieval hay qrels sau khi xem điểm test.

## 6. Hội thoại nhiều lượt và kiểm thử

`results_handset_dialogues_v2/functional_cases.json`: 20/20 kiểm tra chức năng qua, gồm giữ/thay điều kiện, nhu cầu mềm, phủ định hãng, reset, giá chưa xác minh và tham chiếu sản phẩm từ kết quả thật. Không gọi đây là 20 hội thoại người dùng hoặc bằng chứng lợi ích tương tác.

106/106 tests toàn dự án qua, gồm chuẩn hóa đơn vị, tránh nhãn từ review, phân biệt unjudged, macro-average theo nhóm, RAM nghi vấn và chuẩn hóa trích dẫn. Đây là tính đúng phần mềm, không phải độ chính xác thực tế của tất cả dữ liệu/câu trả lời.

## 7. Sinh câu trả lời: lỗi API và lỗi nguồn phát hiện được

Ba câu development cố định được yêu cầu sinh/chấm, không chạy chọn câu có điểm tốt. Tổng **6 lượt API đã thử**: 4 lượt trong đợt đầu và 2 lượt chấm lại duy nhất câu đã sinh. Kết quả:

- Sinh được **1/3 câu**; hai lần sinh còn lại lỗi TLS/SSL kết nối.
- Lần chấm đầu và hai lần chấm lại lỗi dịch vụ **503 UNAVAILABLE**; **0 câu chấm thành công**.
- Faithfulness, tỷ lệ claim không được context hỗ trợ và answer relevance **chưa xác định**, không gán 0 hallucination hoặc 100% chất lượng. Không gọi thêm API sau khi hết giới hạn.

Artifact gốc giữ tại `results_handset_answers_v1`; lần chấm lại tại `results_handset_answer_rejudge_v1`. Chấm lại dùng nguyên câu trả lời và context đã lưu, không sinh lại/chọn theo điểm. API key không xuất trong artifact; lỗi URL đã được che key.

Câu trả lời iPhone đã sinh nhắc lại metadata “RAM 128GB” của `B01LYT97PP`, đồng thời dùng `[1]`, `[2]`, `[3]` thay mã ASIN. Đây là ví dụ tại sao **faithful với nguồn chưa chắc là đúng ngoài đời**. Không tự sửa RAM iPhone sang một số suy đoán; bản phục vụ hiện tại đánh dấu giá trị đó unknown/cần kiểm tra.

Đã thêm hướng dẫn không xác nhận trường null/nghi vấn và bộ chuẩn hóa citation số → đúng ID context có thứ tự. Chỉ đổi cách biểu diễn citation, không chứng minh claim được nguồn hỗ trợ. Câu trả lời raw được giữ; bản preview tại `handset_human_review_v1` không phải câu đã sinh lại sau sửa. **Chưa có đánh giá sinh thật sau sửa prompt/quarantine** do giới hạn API và lỗi dịch vụ.

Script `evaluate_handset_answers.py` hiện mặc định dùng contexts v2, lưu raw answer/citation audit/source snapshot và tối đa sáu lượt cho một đợt tương lai. Phiên bản script dùng ở v1 được lưu cùng artifact có hash khớp. Không tự chạy thêm trong đợt này.

## 8. Nhãn người và công việc tiếp theo

- [retrieval_labels.csv](../evaluation/handset_human_review_v1/retrieval_labels.csv): 137 cặp query–product, gộp top-5 của BM25 và rewrite+guard cho một biến thể mỗi ngôn ngữ. Không hiện tên phương án hay nhãn tự động trong sheet để giảm gợi ý trước cho người chấm.
- [answer_labels.csv](../evaluation/handset_human_review_v1/answer_labels.csv): ba request, giữ câu sinh được và các lỗi. Các cột nhãn người vẫn trống.
- [manual_handset_suspicious_ram.csv](../evaluation/manual_handset_suspicious_ram.csv): 118 trường hợp RAM nghi vấn, chưa có số RAM thay thế được xác nhận.

Không coi worksheet là đã đánh giá người thật. Muốn kết luận chất lượng cần người kiểm tra một phần catalog/relevance/claim; nếu sửa nhãn/thông số train phải dựng version mới. Cần API sinh/chấm hoạt động ổn định để tiếp tục phần generation. Cần thêm hội thoại gắn user–history–target cho joint training; bộ 72 câu tiêu chí không thay thế được nguồn đó.

Những phần này chưa cần GPU lớn. Nút thắt hiện tại là dữ liệu có kiểm chứng, nhãn người và độ ổn định dịch vụ sinh câu trả lời.
