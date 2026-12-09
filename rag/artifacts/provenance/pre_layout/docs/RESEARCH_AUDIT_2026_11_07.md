# Rà soát nghiên cứu theo đề cương và chỉ đạo mới của cô

Ngày đối chiếu: **07/11/2026**. Hợp đồng: `D:/DATN/De_cuong_Mang_xa_hoi_thuong_mai_do_dien_tu.md` và tin nhắn cô yêu cầu ưu tiên mô hình, chương 1–2 trước ứng dụng. Bằng chứng máy đọc: `evaluation/research_audit_2026_11_07/inventory.json`. Không đổi split, feature, model hoặc kết quả cũ; không gọi Gemini trong đợt rà soát.

## 1. Kết luận cần dùng để quyết định tối nay

Chúng ta có pipeline và kết quả chạy thật, nhưng **chưa có thí nghiệm chính hoàn chỉnh trên Amazon Electronics và chưa có bản chương 1–2 đúng cấu trúc cô giao**. GPU không phải nút thắt duy nhất. Train lại tập điện thoại cũ trên GPU chưa bổ sung bằng chứng cho hai thiếu hụt này.

Máy dự kiến RAM16GB/RTX3050 có thể dùng để kiểm tra và chạy cấu hình vừa phải, nhưng chưa biết VRAM/driver/quyền cài đặt. Chưa thể cam kết kích thước dữ liệu, batch hay thời gian hoàn tất. Đã chuẩn bị script kiểm tra 6 mô hình bằng một bước optimizer, giữ nguyên cấu hình deterministic của runner. Chưa kiểm tra CUDA thật; CPU pass không được diễn giải thành GPU pass.

**Khuyến nghị hiện tại:** chưa cần thuê một đêm chỉ để train lại các run cũ. Nếu ra quán net, trước tiên kiểm tra môi trường bằng gói chẩn đoán; chỉ bắt đầu thí nghiệm chính khi dữ liệu, đặc trưng, split, baseline và kế hoạch đánh giá đã sẵn sàng. Không dùng epoch chạy nhiều hoặc loss giảm làm tiêu chí duy nhất.

## 2. Những nhận định cũ cần sửa

1. “Đã hoàn tất toàn bộ offline” chỉ đúng với danh sách hạng mục trước đó. Với đề cương hiện tại, còn chuẩn bị dữ liệu Electronics, đánh giá ngoài miền, thiết kế thí nghiệm nhiễu/thưa và biên tập chương 1–2; các việc này không bắt buộc GPU/Gemini.
2. Không dùng mức 70–75% như tỷ lệ cô đã nghiệm thu. Chưa có trọng số/tiêu chí nghiệm thu cho từng mục; nhiều tính năng demo không bù được thiếu bằng chứng mô hình.
3. Đã dùng Amazon Reviews2023, nhưng archive tương tác lớn hiện có là **Cell_Phones_and_Accessories**, không phải **Electronics**. Hai category khác nhau. Không được ghi đổi tên trong báo cáo.
4. Đã có một tập con Electronics từ nguồn SWAP/UNIBA, không phải hoàn toàn chưa có Electronics. Tập này nhỏ, qua mô phỏng hội thoại, và chưa có thí nghiệm deep multimodal đầy đủ.
5. Không cần train toàn bộ Amazon mới đáp ứng yêu cầu: đề cương không bắt dùng đủ mọi dòng. Có thể lấy tập con Electronics, công bố rõ quy tắc chọn, lọc, chia và giới hạn. Độ phù hợp dữ liệu quan trọng hơn số dòng lớn.
6. Cô cho dùng public dataset, không bắt tự thu lịch sử web để bắt đầu thực nghiệm. VOGUE có hội thoại người thật đã tải; cần xây protocol và chạy đánh giá, không phải chờ có người dùng web.
7. GPU không bắt buộc cho mọi thành phần: pretrained SBERT/CLIP đã trích trên CPU; model gợi ý nhỏ đã train. Gemini là một lựa chọn cho generator, không phải yêu cầu đích danh trong đề cương.

## 3. Dữ liệu thực sự đang có

| Nguồn/tập | Kích thước kiểm tra được | Đã làm gì | Giới hạn và vai trò tiếp theo |
|---|---|---|---|
| Amazon2023 5-core **Cell Phones and Accessories**, archive chính thức | 2.752.785 dòng, 380.999 user, 111.480 item, 48.365.502 byte nén | Tải và hash đúng; dùng xây tập con | Rating/ID/time, không tự có text/pixel; không phải Electronics; không phải toàn bộ archive đã train |
| `handsets_only_v2` | 1.002 item, 10.405 user, 11.403 train, 152 val, 152 test | Feature text/CLIP/hierarchy và training hoàn chỉnh cấu hình nhỏ | 927 ảnh, nhãn loại máy tự động; tập áp dụng điện thoại, chưa thay thí nghiệm Electronics |
| `connected_phones_v1` | 4.435 item, 1.546 user, 6.259 train, 1.228 val, 1.229 test | 4.435 ảnh CLIP, 18 run baseline/graph và 9 run query-joint | Có phụ kiện; hội thoại mô phỏng, không gán tên phone-only |
| `electronics_v1` từ SWAP/UNIBA | 4.781 item, 380 user đủ điều kiện; 2.032 train, 38 val, 38 test | Đã đóng băng split, query và nhãn, có kiểm tra schema và lexical baseline | Chưa có feature store SBERT/CLIP cho split này, chưa có suite GNN/GCL/joint; train2-core rỗng, không đủ bằng chứng CF mạnh |
| SWAP/UNIBA Electronics gốc đã tải | 456 user, 912 hội thoại mô phỏng, 4.781 item | 14 file của nguồn hai miền kiểm hash đúng | Đây là dữ liệu có liên hệ Amazon2023, không phải archive Electronics đầy đủ hay chat người thật |
| VOGUE | 60 hội thoại người–người, 899 lượt, 20 participant profile, 36 item trong hội thoại, 76 ảnh tổng | 179 file hash đúng; có nhãn chọn/rating được công bố | Thời trang; 40 item khảo sát profile khác 36 item hội thoại. Chưa có pipeline/evaluation của mô hình trên VOGUE; không đủ lớn làm tập CF chính |

Nguồn gốc Amazon chính thức: [release](https://amazon-reviews-2023.github.io/), [5-core và category](https://amazon-reviews-2023.github.io/data_processing/5core.html). Nguồn phụ: [SWAP/UNIBA](https://huggingface.co/datasets/swap-uniba/ecommerce-user-sim), [VOGUE tác giả](https://github.com/D3Mlab/vogue). Trang cô dẫn trỏ tới [kho khảo sát gốc](https://github.com/llm-lab-org/Multimodal-RAG-Survey); cần chọn benchmark bổ sung đúng nhiệm vụ, không tải mọi dataset được liệt kê.

Chưa thấy `Electronics.csv.gz` chính thức ở kho archive hiện tại. Điện thoại/metadata hiện có lấy từ một phần category Cell Phones và catalog nguồn phụ. Chưa có tập train Electronics đủ giao cắt tương tác–metadata–ảnh được đóng băng như thí nghiệm chính.

## 4. Đối chiếu từng mục cô giao

“Có mã” nghĩa là có triển khai và kiểm tra chức năng, chưa tự động tương đương bằng chứng nghiên cứu đạt yêu cầu.

| Mục | Minh chứng hiện có | Cần bổ sung để gửi đúng yêu cầu |
|---|---|---|
| 1.1 Bối cảnh, hard specs/soft experiences | `THESIS_DRAFT.md`, kho review tách riêng | Viết đúng bối cảnh mạng xã hội thương mại đồ điện tử, phân biệt catalog và trải nghiệm thực |
| 1.2 Input–Process–Output và toán học | `CONNECTED_MULTIMODAL_METHOD.md`, công thức trong draft | Thống nhất ký hiệu và diễn giải toàn bài, không chỉ một biểu thức tổng quát |
| 1.3.1 Multimodal IR | `RELATED_WORK_2026_10_28.md` | Khảo sát có kiến trúc, kỹ thuật, công trình mới, giới hạn; bản hiện tại chưa là tổng quan hoàn chỉnh |
| 1.3.2 Multimodal RAG | Cùng tài liệu khảo sát, RAG method | Đọc/đối chiếu paper, cập nhật theo ngày nộp, không lặp claim phổ quát chưa kiểm chứng |
| 1.3.3 Multimodal RecSys | Mô tả baseline và graph | Giải thích khác biệt phiên bản code nội bộ và phương pháp tác giả, bổ sung so sánh nghiên cứu |
| 1.4 Thách thức | Dữ liệu thưa, lỗi metadata, kết quả âm đã ghi | Diễn đạt có nguồn; không khẳng định mọi CRS bỏ qua ảnh hoặc LangChain là một kiến trúc duy nhất |
| 1.5 Mục tiêu, phạm vi, đóng góp | Đã có thiết kế GNN/GCL/RAG | Phân biệt miền thực nghiệm và sản phẩm cuối; đóng góp là giả thuyết cần chứng minh, không khẳng định mới/SOTA sẵn |
| 2.1 Kiến trúc tổng quát tự vẽ | SVG/drawio graph và RAG trong `docs/handset_figures` | Hợp nhất/đối chiếu hình tổng quan đủ bốn khối; mô tả hai chiều và ranh giới train/inference |
| 2.2.1 Văn bản, thông số, Amazon2023 | Parser RAM/storage/battery/CPU, MiniLM | Chuẩn bị Electronics; tình trạng máy và soft experiences chưa có bộ nhãn/đánh giá phù hợp |
| 2.2.2 CLIP/ViT | CLIP pixel thật, encoder pin revision | Có code/feature phone/connected; thiếu feature Electronics. Không cần train lại CLIP từ đầu |
| 2.2.3 Hierarchy + visual | TypedGraphGCL, specs hierarchy | Có trên các tập hiện có; đo trên protocol chính, kiểm soát thiếu/lỗi thông số |
| 2.3.1 Hiểu truy vấn | `handset_dialogue.py`, planner/rule rewrite, test hội thoại | Chủ yếu VI/EN theo mẫu và domain phone; kiểm tra trên câu công bố độc lập |
| 2.3.2 BM25 specs/review + dense | BM25/text/CLIP/hybrid; 516 review train riêng | Review chưa thành nhánh được đánh giá trong full hybrid; chưa có benchmark Electronics/VOGUE hoàn chỉnh |
| 2.3.3 Rerank theo facts | Unknown/violation/satisfied, flag RAM | Có thí nghiệm qrels tự động; cần nhãn/ground truth phù hợp để tránh đánh giá vòng tròn |
| 2.3.4 Trả lời có visual evidence | Gemini hỗ trợ gửi ảnh, citation audit, fallback theo mẫu | Chưa có điểm chất lượng LLM hợp lệ hoặc benchmark visual grounding; tóm tắt template không thay phép đo này |
| 2.4.1 Đồ thị user–item–content | `recsys_models.py`, train-only edges | Có trên phone/connected; cần nguồn Electronics liên kết đủ và mô tả schema |
| 2.4.2 Message passing đa phương thức/GCL | Text/MM/GCL, 3 seed | Có chạy; chưa chứng minh khử nhiễu/thưa bằng thí nghiệm kiểm soát, không gọi cạnh mô phỏng là social graph thật |
| 2.5.1 RAG→RecSys | `co_guiding.py`, ablation 4 modes connected | Có prototype và benchmark mô phỏng; cần đánh giá trên dataset/protocol chính |
| 2.5.2 RecSys→RAG | Preference feed dẫn hướng retrieval | Chưa có lợi ích ổn định được chứng minh, giữ kết quả âm |
| 2.5.3 Joint loss | CE + JS và query projection, 9+9 run | Joint nguồn công bố chưa tổng quát; rule pilot dễ vì lặp câu. Cần sửa phương pháp/giám sát, không chỉ tăng epoch |
| 2.6.1 Dữ liệu | Bảng nguồn ở trên | Đóng băng tập Electronics phù hợp + một benchmark bổ sung; thống kê và provenance rõ |
| 2.6.2.1 Môi trường | Run plan, packages, CPU timing | Môi trường GPU phải ghi riêng; chưa test GPU thật |
| 2.6.2.2 Chia tập và siêu tham số | Temporal/user grouping, hash, seeds, validation selection | Protocol chính mới cần chốt trước xem test; không resume CPU sang CUDA như cùng run |
| 2.6.2.3 Độ đo | IR P/R/NDCG/MRR/Coverage; Rec HR/NDCG | RAG faithfulness/relevance/hallucination chưa có kết quả đủ điều kiện |
| 2.6.2.4 Baseline | Pop/LightGCN/VBPR/BM3; BM25/tags/CLIP/hybrid | Đã chạy trên tập nhỏ, phiên bản nội bộ. Cần cùng split mới và công bố khác biệt với paper |
| 2.6.3.1 Truy hồi | `results_handset_rag_test_v2`, `results_connected_ir_v1` | Nhãn phone tự động, connected simulated single target; chưa đủ nhận là đạt trên mọi nguồn |
| 2.6.3.2 Gợi ý | 18 run phone chính và 18 run connected v2 | Có kết quả thật; Electronics chưa có đủ suite |
| 2.6.3.3 Co-Guiding | `results_connected_coupling_v2` | Kết quả thăm dò, không có bằng chứng cải thiện hai chiều đầy đủ |
| 2.6.4.1 Vision vs text | Graph text vs MM, dense text vs CLIP | Có; cần dùng cùng protocol chính và uncertainty |
| 2.6.4.2 Understanding/rerank | Guard/rewrite variants | Có, một số là hậu kiểm trên test đã xem; cần ghi disclosure |
| 2.6.4.3 Decoupled vs joint | Connected joint + rule phone pilot | Có; chưa chứng minh joint thắng; không che kết quả âm |
| 2.6.5.1 Case study, ảnh thực tế | Functional cases và catalog images | Chưa có benchmark xử lý ảnh tình trạng máy từ bài đăng; không suy vỡ màn/pin chai từ ảnh catalog |
| 2.6.5.2 Failure cases | Cold/low degree, metadata RAM, lỗi API, query overfit | Có dữ liệu để viết, cần đưa vào chương 2 theo mục cô giao |
| 2.6.6 Latency/complexity | `CPU_LATENCY.md`, 3 pha CPU | Chưa end-to-end/generator/concurrency/GPU cost; báo phần đã đo |
| Phụ lục/code/hình sửa được | Script launcher, bundle, MD/SVG/drawio | Chưa có đường dẫn repository chia sẻ được xác nhận; không tự công khai dữ liệu/key. Biên tập bản gửi cô đúng cấu trúc |

## 5. Kết quả mô hình nói lên điều gì

- Tập điện thoại: BM3 HR@10 khoảng0,2544, graph+GCL khoảng0,1579. Có triển khai GCL không đồng nghĩa đã vượt baseline.
- Connected v2: 18 run có snapshot/hash đúng; không sử dụng v1 đã invalidated vì lỗi ảnh hưởng feature chung. 9 run joint từ câu mô phỏng công bố có query test HR@10 bằng0 ở cả ba biến thể. Cần xử lý tổng quát hóa, không báo là mô hình đã ổn.
- Rule phone joint: query HR@10 khoảng0,8728 ở nhánh joint, nhưng 294/304 câu validation+test trùng văn bản train. Đây là kiểm tra cơ chế theo quy tắc, không bằng chứng hội thoại tự nhiên tốt.
- RAG phone: có điểm truy hồi cao sau guard, nhưng qrels dựa metadata/tiêu chí cấu trúc; không thay nhãn đánh giá hội thoại/visual grounding.
- Generation diagnostic cũ: 3 request, 1 câu sinh, 0 câu được chấm hợp lệ. Chưa có faithfulness/relevance/hallucination hợp lệ; không gọi API lại trong lần rà soát này.

## 6. Việc cần làm theo thứ tự

1. **Đóng băng thiết kế thí nghiệm chính.** Chọn tập con Amazon2023 Electronics có metadata/ảnh/tương tác ghép đúng ID; chọn benchmark bổ sung hợp nhiệm vụ từ nguồn cô nêu. Không bắt train toàn bộ 15,5 triệu dòng chỉ vì đó là archive sẵn có.
2. **Chuẩn bị đặc trưng và kiểm tra dữ liệu.** Thống kê độ thưa/ảnh thiếu, loại duplicate/leakage, chia train–validation–test và kiểm tra tính đủ mạnh của baseline. Có thể chuẩn bị trên CPU; GPU giúp encode khi lượng ảnh lớn.
3. **Chạy thử ngắn rồi mới train hàng loạt.** Kiểm CUDA, một seed/config trên validation; chốt ngân sách và siêu tham số trước test. Train baseline + graph/text/MM/GCL; thêm thử nghiệm GCL dưới mức nhiễu/thưa được định nghĩa rõ nếu muốn giữ tuyên bố khử nhiễu/thưa.
4. **Giải quyết Co-Guiding/joint và đánh giá RAG.** Dùng query quan sát được, mục tiêu giữ riêng; đối chiếu decoupled, hai hướng, joint. Sử dụng nhãn công bố hoặc nhãn người phù hợp; generator có thể là API hoạt động hoặc model cục bộ phù hợp, không bắt buộc Gemini.
5. **Biên tập đúng chương 1–2 song song.** Chương1 mục1.1–1.5; chương2 mục2.1–2.6 chứa cả phương pháp và thực nghiệm. Chuyển nội dung hữu ích từ bản5chương, giữ số liệu thiếu là chưa có, gửi tiến độ có thật cho cô thay vì chờ mọi tính năng web xong.

Không coi web login/click/dwell là điều kiện tiên quyết cho các thí nghiệm public dataset. Không bắt buộc chấm tay cả1.002 item trước mọi nghiên cứu; ưu tiên protocol có gold công bố, và review thủ công có mục tiêu cho chất lượng nhãn/thông số.

## 7. Kiểm tra đã chạy trong đợt này

- Unittest toàn bộ: **124/124 pass**,32,650giây; không Gemini/GPU.
- Doctor phone + inventory: hash artefact của **60 run được chọn** khớp (33 phone/quarantine/rule +18 connected v2 +9 conversational). Đây là kiểm hash, không train lại hoặc tái dựng số cả60checkpoint trong đợt này.
- Split/chronology/features: phone, connected, Electronics đều qua kiểm tra phù hợp; Electronics không có feature store nên chưa được ghi multimodal-ready.
- Download nguồn phụ:14file SWAP/UNIBA và179file VOGUE hash đúng; archive Cell Phones48,4MB hash đúng.
- Script chẩn đoán mới:6model, một optimizer step/model trên CPU dữ liệu thật pass; không ghi checkpoint. Gọi chế độ CUDA trên máy hiện tại trả exit1 với lý do CUDA unavailable, không âm thầm chạy CPU.

Hướng dẫn/gói kiểm máy: [GPU_TONIGHT_2026_11_07.md](GPU_TONIGHT_2026_11_07.md). Trạng thái này thay thế các nhận định tổng quát trước đó về “offline xong hết” và phần trăm hoàn thành; kết quả lịch sử vẫn được giữ nguyên để truy vết.
