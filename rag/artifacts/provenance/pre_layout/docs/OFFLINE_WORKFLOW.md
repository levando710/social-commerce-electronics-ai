# Làm việc khi không dùng Gemini

## Bổ sung bàn giao offline 29/10/2026

Chạy `rag/scripts/run_offline_checks.ps1` từ PowerShell để kiểm thử và đối chiếu artefact. Unittest có train mô hình đồ chơi trong thư mục tạm để kiểm tra resume/gradient; lệnh không huấn luyện lại thí nghiệm dữ liệu thật và không gọi API thật. Xem [đối chiếu yêu cầu](REQUIREMENTS_STATUS.md), [bản thảo báo cáo](THESIS_DRAFT.md), [độ trễ CPU](CPU_LATENCY.md).

Giao diện chấm nhãn: `rag/.venv/Scripts/python.exe -B rag/scripts/review_app.py`, mở `http://127.0.0.1:7861`. Chỉ ghi khi bấm Lưu, không tự chấm. Nhãn RAM cần nguồn đúng model/variant; `data_discovery/spec_review_proposals_v1` có 17 gợi ý đối chiếu nội bộ, không phải 17 thông số đã sửa đúng.

Chat điện thoại có mục mở **Ý kiến người dùng công khai**. Kho review riêng chứa 516 review của 181 điện thoại, chỉ nhận dòng khớp chính xác user hash–item–timestamp của train và loại cặp heldout. Không xuất user ID, không đưa review vào hard facts hoặc feature dùng train chính. Đây là ý kiến lịch sử chưa kiểm chứng, chủ yếu từ tương tác dương được chọn; không dùng để suy tỷ lệ hài lòng, tình trạng chiếc máy hiện tại hoặc lịch sử người đang chat. Có thể tìm từ khóa trong endpoint `/api/reviews?item_id=<id>&q=<keyword>`; tìm kiếm BM25 không tự dịch tiếng Việt sang tiếng Anh.

Pilot joint CPU: `evaluation/results_rule_joint_v1`, kiểm tra lại 9 checkpoint tại `results_rule_joint_analysis_v1`. 294/304 câu eval trùng văn bản train nên không dùng điểm query cao để tuyên bố hiệu quả hội thoại thực. Head pilot không được bật trong phục vụ.

Mặc định CLI chat hiện **không gọi API**, kể cả giao diện gửi `use_llm=true`. Chỉ khi chủ động chạy với `--enable-llm` mới có thể gọi sinh câu trả lời. Các script nghiên cứu gọi API riêng cũng không được tự chạy trong quy trình offline.

## Chạy thử ngay

Từ `D:\DATN`:

```powershell
.\rag\scripts\run_handset_offline.ps1
```

Mở `http://127.0.0.1:7860`. Bản mặc định dùng tìm kiếm từ khóa/quy tắc để nhẹ máy. Muốn dùng MiniLM/CLIP đã cache, vẫn không gọi API:

```powershell
.\rag\scripts\run_handset_offline.ps1 -Neural
```

Có thể hỏi `Samsung 128GB`, nối tiếp `còn 256GB`, `8GB RAM nữa`, `không chọn Samsung`, hoặc `bắt đầu lại Nokia`. Bấm xem/thích/lưu để tạo profile trình duyệt riêng. Không gán lịch sử Amazon cho người đang dùng.

Câu trả lời offline là **tổng hợp theo mẫu từ fields đã xác minh**, có mã sản phẩm; không phải LLM đang chạy local. Không xác nhận RAM nghi vấn, giá hiện tại, tình trạng một máy cụ thể hoặc mức chơi game khi chưa có bằng chứng. Khi không có ứng viên qua điều kiện, trả thông báo thiếu dữ liệu. Không coi câu mẫu này là kết quả thay thế cho nghiên cứu chất lượng sinh văn bản.

Đã chạy 72 case lưu sẵn qua formatter, kiểm tra mã citation đúng với context; tám case từ chối. Artifact: `evaluation/results_catalog_answers_v1`. Không có API call hoặc câu sinh bởi LLM trong phép kiểm tra này.

## Điền nhãn con người

Giữ nguyên file gốc/ID/câu hỏi/câu trả lời, điền cột nhãn và mã người chấm. Có thể sao chép sheet sang file mới rồi truyền đường dẫn khi tổng hợp.

### Độ liên quan của sản phẩm

Sheet: `evaluation/handset_human_review_v1/retrieval_labels.csv`, 137 cặp.

| Giá trị `manual_relevance` | Ý nghĩa |
|---|---|
| `2` | Đáp ứng đầy đủ yêu cầu và có bằng chứng |
| `1` | Liên quan một phần, còn thiếu điều kiện/thông tin |
| `0` | Không đáp ứng hoặc khác yêu cầu |
| `uncertain` | Chưa thể quyết định từ bằng chứng |
| Để trống | Chưa chấm |

Các nhãn số phải có `reviewer`, có thể dùng mã như `R1`. Không tự điền 0 cho dòng chưa xem. Kiểm tra độc lập, không dựa vào nhãn tự động hay model nào đã trả sản phẩm đó. Các mẫu cùng nhóm/ngôn ngữ không đại diện nhiều người độc lập.

### Câu trả lời đã sinh

Sheet: `evaluation/handset_human_review_v1/answer_labels.csv`. Chỉ một request có câu trả lời sinh thật; hai request lỗi phải giữ chưa đánh giá. Chấm từng cột theo thang 0–2:

| Cột | 0 | 1 | 2 |
|---|---|---|---|
| `manual_faithfulness` | Nhiều nhận định không có trong context | Lẫn nhận định có/không được hỗ trợ | Nhận định thực tế có bằng chứng trong context |
| `manual_relevance` | Lạc yêu cầu | Đáp ứng một phần | Trả lời đúng trọng tâm |
| `manual_citation_correctness` | Thiếu/sai nguồn, không truy vết được | Nguồn chỉ một phần hoặc citation số còn cần ánh xạ | Mã nguồn đúng và gắn với nhận định tương ứng |

Faithfulness so với **context gốc** khác độ đúng ngoài đời. Nếu catalog sai như RAM 128GB, ghi vào notes dù câu trả lời có nhắc đúng nội dung nguồn. Không sửa `raw_answer` rồi chấm như câu đã sinh; công cụ đối chiếu với artifact gốc. Để trống/`uncertain` nếu chưa chấm được.

### Kiểm tra thông số nghi vấn

Sheet `evaluation/manual_handset_suspicious_ram.csv` có 118 item. `manual_correct_ram_gb` chỉ điền khi có nguồn kiểm chứng phù hợp với đúng model/variant; ghi nguồn vào notes. Không suy RAM từ ảnh hoặc đoán theo storage. Một flag tự động không có nghĩa đã xác nhận nguồn sai. Raw dataset/model cũ được giữ nguyên; sửa thông số train cần version mới.

## Tổng hợp nhãn mà không gọi API

```powershell
.\rag\.venv\Scripts\python.exe -B rag\scripts\evaluate_handset_manual.py --output rag\evaluation\manual_review_round_01
```

Nếu dùng file sao chép, thêm `--labels <csv>` và `--answers <csv>`. Đổi output cho mỗi lần tổng hợp để giữ lịch sử.

Công cụ kiểm tra nhãn/ID trùng hoặc ngoài pool, yêu cầu reviewer cho nhãn số, không chấm câu sinh lỗi và không chấp nhận sửa nội dung câu trả lời gốc. Chỉ so sánh các query mà **cả hai phương án có top-5 được chấm đầy đủ**. Báo cáo P@5 strict (grade2), P@5 tính cả partial (grade>=1) và NDCG graded. Ideal NDCG chỉ từ pool hai phương án, không phải toàn catalog; không báo full-catalog recall từ sheet này.

Hiện tất cả nhãn người vẫn trống: công cụ trả `awaiting_human_labels`, mọi metric chưa đủ nhãn là null, không phải 0 hay đạt. Artifact kiểm tra: `evaluation/results_handset_manual_progress_v5`. Nếu xóa các hàng lỗi khỏi worksheet, mẫu số request gốc vẫn được giữ và báo số hàng thiếu.

## Thực nghiệm CPU về dữ liệu RAM

Kế hoạch: `data_discovery/RAM_QUARANTINE_PLAN_2026_10_29.md`. Tạo feature view riêng bỏ RAM cấu trúc nghi vấn ở 117 item; một item còn lại chỉ có tín hiệu RAM trong title nên không thuộc phép biến đổi cấu trúc. Giữ nguyên toàn bộ interaction split, ảnh và text vector không đổi; không đoán RAM thật. Chạy graph multimodal/GCL cùng seeds/config, chọn checkpoint bằng validation, giữ kết quả cả khi kém hơn. Đây là ablation thăm dò sau khi đã xem raw benchmark, chưa phải kiểm chứng độc lập hay lý do tự đổi model production theo test.

Không chạy script generation/judge trong quy trình trên. Phần faithfulness/hallucination của LLM vẫn chưa có điểm hợp lệ do lỗi API ở đợt trước; không dùng template hoặc test phần mềm để lấp chỗ trống đó.
