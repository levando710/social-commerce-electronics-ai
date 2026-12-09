# Độ trễ CPU và phạm vi chi phí

Nguồn: `evaluation/results_handset_latency_v2/{search,text,clip}.json`, kèm snapshot chương trình cho từng pha. Encoder dùng trọng số đã cache với `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`. Không chạy huấn luyện đồng thời trong phép đo v2; đây vẫn là máy phát triển, chưa có môi trường benchmark chuyên dụng.

| Thành phần | Số mẫu đo | Trung vị ms | p95 ms |
|---|---:|---:|---:|
| BM25 + cosine text/ảnh + fusion, vector câu hỏi đã có | 48 | 3,746 | 5,073 |
| Mã hóa câu hỏi MiniLM, không cache vector | 16 | 22,587 | 30,821 |
| Mã hóa câu hỏi nhánh CLIP, không cache vector | 16 | 29,806 | 57,966 |

Một lượt warmup được bỏ trước khi tính. Tìm kiếm: 16 câu test, 3 lượt đo sau warmup. Mã hóa: 16 câu, một lượt đo mỗi câu. CPU 2 luồng, catalog 1.002 sản phẩm. CLIP trong bảng là mã hóa câu hỏi vào không gian ảnh, không phải encode lại toàn bộ ảnh catalog mỗi request.

Tải model được báo riêng: MiniLM 9,97 giây, CLIP 7,99 giây; không cộng vào thời gian ổn định mỗi câu hỏi. Không cộng p95 các pha rồi gọi đó là p95 toàn hệ thống. Các pha được đo riêng nên tổng các trung vị cũng không phải số đo end-to-end.

Chưa gồm planner, kiểm tra thông số, web transport, SQLite, rerank đầy đủ, tải ảnh giao diện hoặc LLM. Không suy throughput nhiều người dùng từ các phép đo tuần tự. V1 được chạy khi có job train nên giữ để truy vết, dùng v2 cho bảng này.

Ở phép đo này, số request API bằng 0, không có khoản chi API phát sinh. Chưa đo điện năng hoặc chi phí khấu hao phần cứng, không gọi tổng chi phí là bằng 0. Với tìm kiếm hiện tại, cosine trực tiếp có chi phí xấp xỉ O(Nd), sắp thứ tự O(N log N); catalog lớn hơn cần đánh giá chỉ mục ANN riêng.
