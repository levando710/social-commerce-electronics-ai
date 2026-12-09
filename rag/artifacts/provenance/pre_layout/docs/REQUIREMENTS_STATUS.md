# Đối chiếu yêu cầu và bàn giao phần offline

**Chuẩn bị tiếp theo, chưa chạy API:** đã tạo `evaluation/prepared_rag_generation_expansion_v1` với 20 nhóm nguồn, 52 cặp/104 câu trả lời dự kiến, tối đa 208 request cả generation/judge. Preflight ảnh/cặp/hash qua; 5 test mới của bộ chuẩn bị qua. Đây là dữ liệu/prompt chuẩn bị, **chưa có executor, câu trả lời hoặc điểm chất lượng mới**, không cộng vào kết quả pilot hoặc tỷ lệ hoàn thành. Dự toán kịch bản khoảng 1,44 USD trước thuế, không phải giá đảm bảo/khóa chi phí. Xem [protocol và việc cần làm tiếp](../data_discovery/RAG_GENERATION_EXPANSION_PLAN_2026_11_08.md). Chưa đổi billing hoặc mua dịch vụ.

**Đợt mở rộng 08/11 đã hoàn tất:** tổng **81 checkpoint Electronics kiểm chứng, 147 tests qua**, Word/PDF24 trang với đầy đủ bảng/giới hạn. Pilot generation thật có 9 output/8 judge hợp lệ, dừng vì quota; robustness nhiều mức và anchored joint đã có kết quả. Xem [tiến độ mới nhất](../data_discovery/EXTENSION_PROGRESS_2026_11_08.md). Chấm một mẫu bởi người thật được đề xuất để kiểm lại lỗi judge; đề cương được cung cấp **không ghi bắt buộc phải có user study hoặc số người chấm cụ thể**. Không biến đề xuất tăng độ tin cậy này thành yêu cầu cô đã giao.

**Cập nhật 08/11/2026:** đã bổ sung thực nghiệm chính Electronics và bản thảo chương 1–2 đúng cấu trúc cô. Đọc [tiến độ và bằng chứng mới](../data_discovery/ELECTRONICS_PROGRESS_2026_11_08.md), [bản Markdown](CHUONG_1_2.md), [Word](CHUONG_1_2.docx), [lệnh tái lập](ELECTRONICS_REPRODUCTION.md). Không diễn giải việc triển khai thành đã chứng minh hiệu quả hoặc đã được cô nghiệm thu.

| Phần yêu cầu hiện tại | Bằng chứng ngày 08/11 | Giới hạn |
|---|---|---|
| Chương 1: bài toán, khảo sát, mục tiêu | Có bản thảo theo mục 1.1–1.5, nguồn paper và công thức | Cần rà theo mẫu trường và góp ý người hướng dẫn |
| Chương 2: mô hình bốn khối | Có mục 2.1–2.5, graph hierarchy, text/ảnh, RAG, Co-Guiding và joint objective | Có phần heuristic; không tuyên bố novelty/SOTA |
| 2.6.1–2.6.3 dữ liệu và baseline | Electronics 4.781 item/2.380 user, 18 run chính đã kiểm chứng; IR và VOGUE pilot | Catalog chọn lọc; query Electronics mô phỏng; VOGUE chỉ first-turn |
| 2.6.4 ablation | Text/MM/GCL, 8 arm Co-Guiding, 6 sparse và 9 joint hoàn tất, checkpoint đã kiểm chứng | Ảnh/GCL chưa cải thiện rõ trên full view; sparse NDCG có tín hiệu tích cực tại một mask; joint chưa tổng quát hóa |
| 2.6.5 case/error | Có case VOGUE, cold target, guard unknown/violation và kết quả âm | Chưa có người xác minh relevance/constraint độc lập |
| 2.6.6 chi phí | Có CPU latency phone và thời gian/RSS từng run Electronics | Job train đồng thời; chưa đo GPU, generation hoặc tải web |
| Generation có viện dẫn/ảnh | Có pilot mới 9/12 output, 8/12 judge hợp lệ, câu hỏi text/ảnh ghép cặp và coverage | Mẫu phát triển nhỏ, cùng provider; chưa có người xác nhận hoặc kết luận lợi ích ảnh ổn định |
| Mã, sơ đồ, công thức và cài đặt | Có snapshot/hash, test, sơ đồ SVG/draw.io, Word OMML | Chưa gửi/public mã; cần kiểm bố cục Word trước khi nộp |

Phần bên dưới giữ nguyên **bàn giao lịch sử phạm vi điện thoại đến 07/11**. Ưu tiên trạng thái mới ở trên khi tiếp tục dự án.

Cập nhật 29/10/2026. Phạm vi triển khai hiện tại: điện thoại, theo chỉ đạo của sinh viên. Cần cô xác nhận nếu đề cương ban đầu yêu cầu nhiều ngành hàng. Đây là bảng minh chứng, không quy đổi các đầu việc có trọng số khác nhau thành một tỷ lệ hoàn thành giả chính xác.

| Yêu cầu | Đã có và vị trí | Mức bằng chứng / việc còn thiếu |
|---|---|---|
| Mô hình hóa đầu vào, xử lý, đầu ra | `THESIS_DRAFT.md`; `CONNECTED_MULTIMODAL_METHOD.md`; `CONVERSATIONAL_JOINT_METHOD.md` | Có công thức và thiết kế; cần duyệt học thuật, định dạng theo trường |
| Khảo sát IR, RAG, RecSys | `RELATED_WORK_2026_10_28.md` | Bản khảo sát có nguồn; chưa phải tổng quan đầy đủ hoặc chứng minh SOTA |
| Sơ đồ tự vẽ, chỉnh sửa được | `handset_figures/*.svg`, `*.drawio` | Có hình graph phân cấp và RAG hội thoại, không phải ảnh chụp công thức |
| Văn bản SBERT, ảnh encoder sâu | `.cache/handset_features_v1` | 1.002 sản phẩm, 927 ảnh CLIP; 75 ảnh thiếu được mask |
| Hierarchy thông số | `spec_hierarchy.json`, mô hình TypedGraphGCL | Có 2.360 giá trị, 25 thuộc tính, 7 nhóm; dữ liệu gốc vẫn có lỗi |
| Hiểu câu hỏi, hội thoại, tìm kiếm kết hợp, rerank | `handset_dialogue.py`, `handset_serving.py`, `co_guiding.py` | Có kiểm thử và benchmark quy tắc; chưa chứng minh hiểu mọi cách nói tự nhiên |
| Lịch sử/sở thích dùng để gợi ý và truy hồi | `interaction_store.py`, `conversation_state.py`, `co_guiding.py` | Lưu tương tác SQLite và sở thích phiên; người mới dùng baseline nội dung, chưa có nghiên cứu người dùng |
| Ý kiến trải nghiệm công khai | `handset_reviews.py`, mục review trong chat | 516 review train của 181 máy; không dùng thay thông số, không đại diện sentiment toàn bộ người dùng |
| Đồ thị dị thể và GCL | `recsys_models.py`, `results_handsets_multimodal_v1` | Đã train CPU, 3 seed; GCL chưa vượt BM3 trên tập này |
| Co-Guiding hai chiều và joint loss | Co-Guiding khi phục vụ; `results_rule_joint_v1`, `results_rule_joint_analysis_v1` | Cơ chế và 9 lượt train CPU đã kiểm tra; dữ liệu hội thoại sinh bằng quy tắc, chưa chứng minh lợi ích thực tế |
| Amazon, chia tập và tái lập | `handsets_only_v2`, manifest và snapshot nguồn | 10.405 user, 11.403 train, 152 val, 152 test; kiểm tra hash và rò rỉ cặp |
| Baseline BM25, visual tags, CLIP, hybrid | `results_handset_rag_test_v2`, `results_handset_visual_tags_v1` | Đã chạy; nhãn tự động từ metadata, không phải nhãn người |
| Pop, LightGCN, VBPR, BM3 | `results_handsets_lightgcn_v1`, `results_handsets_multimodal_v1` | Có nhiều seed; là các triển khai nội bộ, không mặc nhận tái lập nguyên bản mọi chi tiết paper |
| P/R/NDCG/MRR/Coverage và HR/NDCG | Các thư mục kết quả trên, `results_handsets_analysis_v1` | Có số đo tự động, khoảng tin cậy có điều kiện theo seed hiện có |
| Ablation và lỗi | Text/MM/GCL, guard/rewrite, quarantine RAM, failure strata, rule joint | Có kết quả âm; một số kiểm tra bổ sung sau khi đã xem test nên chỉ là thăm dò |
| Latency và chi phí | `results_handset_latency_v2`, `CPU_LATENCY.md` | CPU, không API; chưa benchmark tải đồng thời hoặc độ trễ LLM |
| Sinh câu trả lời có dẫn nguồn | `catalog_answer.py`, `gemini_client.py` | Offline có tóm tắt theo mẫu; LLM đã có đường tích hợp nhưng đánh giá sinh bị lỗi API |
| Faithfulness, relevance, hallucination của LLM | Bộ evaluator, worksheet và `review_app.py` | **Chưa có điểm hợp lệ**; không thay bằng điểm câu trả lời theo mẫu |
| Con người kiểm tra dữ liệu và chất lượng | UI cục bộ, 137 cặp retrieval, 118 RAM nghi vấn, 1.002 loại sản phẩm | **Chưa chấm**. 17 dòng RAM có gợi ý đối chiếu nội bộ, không tự sửa thành sự thật |
| Trải nghiệm thực, ảnh tình trạng máy, quan hệ xã hội | Chưa có dữ liệu phù hợp để kết luận | Catalog không chứng minh trầy xước/pin chai; cạnh suy ra không phải quan hệ bạn bè thực |
| Báo cáo và phụ lục cài đặt | `THESIS_DRAFT.md`, `OFFLINE_WORKFLOW.md`, script chạy/kiểm tra | Có bản thảo sửa được; chưa phải luận văn đã duyệt, đủ nhãn người và sẵn sàng nộp |

## Những bước đã có lệnh chạy

Từ `D:\DATN`:

```powershell
# Chat điện thoại, mặc định nhẹ máy và không API
.\rag\scripts\run_handset_offline.ps1
# Tìm kiếm neural với encoder đã tải, vẫn không Gemini
.\rag\scripts\run_handset_offline.ps1 -Neural
# Kiểm thử (có model đồ chơi) và đối chiếu, không chạy lại thí nghiệm thật/API
.\rag\scripts\run_offline_checks.ps1
# Giao diện chấm: mở http://127.0.0.1:7861
.\rag\.venv\Scripts\python.exe -B rag\scripts\review_app.py
```

Không chạy hai chế độ chat cùng cổng. Giao diện chấm dùng cổng riêng; chỉ ghi nhãn khi bấm Lưu. Giữ bản sao ban đầu và nhật ký thay đổi, phát hiện sửa file ngoài giao diện. Không tự điền nhãn người bằng model hoặc quy tắc.

## Ranh giới hoàn thành

Các hạng mục kỹ thuật offline trong bảng đã có mã, dữ liệu/artefact và hướng dẫn chạy. Phần nghiên cứu còn lại phụ thuộc nhãn người, hội thoại/thực nghiệm thực tế, đánh giá sinh LLM và xác nhận phạm vi của cô. GPU chưa phải điều kiện bắt buộc để chạy các cấu hình CPU đã kiểm chứng; máy mạnh hơn phục vụ mở rộng dữ liệu/thử nghiệm. Không dùng điểm proxy để tuyên bố đã đáp ứng toàn bộ đề cương.
