# Thực nghiệm RecSys và đồ thị đa phương thức

Đây là kiểm chứng triển khai trên tập điện thoại nhỏ, không phải tái lập kết quả benchmark của các tác giả.

## Giao thức

- Chỉ train trên cạnh train đã đóng băng. Chọn checkpoint bằng validation, đánh giá test sau khi chọn.
- Full-catalog ranking; loại train/validation đã thấy khi đánh giá test; không lấy mẫu negative cho đánh giá.
- Negative sampling huấn luyện chỉ biết train positives, không nhìn nhãn validation/test.
- Text features chỉ từ metadata allowlist; không dùng review, rating hoặc mức phổ biến.
- Cấu hình: dim=32, layers=2, epochs=100, lr=0.001, seeds=[42, 43, 44].
- Chỉ 5 người validation và 58 người test. Không dùng kết quả này để khẳng định tính vượt trội hay tính mới.

## Kết quả test: mean ± sample std qua các seed

| Phương án | HR@5 | NDCG@5 | HR@10 | NDCG@10 | HR@20 |
|---|---:|---:|---:|---:|---:|
| Pop | 0.0172 | 0.0086 | 0.0517 | 0.0201 | 0.1034 |
| bm3 | 0.0115 ± 0.0100 | 0.0094 ± 0.0087 | 0.0172 ± 0.0172 | 0.0112 ± 0.0113 | 0.0287 ± 0.0359 |
| graph_multimodal | 0.0172 ± 0.0172 | 0.0111 ± 0.0133 | 0.0230 ± 0.0100 | 0.0130 ± 0.0112 | 0.0345 ± 0.0299 |
| graph_multimodal_gcl | 0.0287 ± 0.0263 | 0.0223 ± 0.0208 | 0.0460 ± 0.0263 | 0.0281 ± 0.0205 | 0.0632 ± 0.0263 |
| graph_text_only | 0.0172 ± 0.0172 | 0.0111 ± 0.0133 | 0.0230 ± 0.0100 | 0.0130 ± 0.0112 | 0.0402 ± 0.0398 |
| lightgcn | 0.0230 ± 0.0263 | 0.0176 ± 0.0217 | 0.0345 ± 0.0299 | 0.0211 ± 0.0229 | 0.0517 ± 0.0172 |
| vbpr | 0.0345 ± 0.0299 | 0.0231 ± 0.0231 | 0.0575 ± 0.0359 | 0.0308 ± 0.0231 | 0.0920 ± 0.0653 |

## Ablation mô tả

| So sánh | Δ HR@10 | Δ NDCG@10 |
|---|---:|---:|
| graph_multimodal − graph_text_only | +0.0000 | +0.0000 |
| graph_multimodal_gcl − graph_multimodal | +0.0230 | +0.0151 |

## Giới hạn

- Các baseline là local reimplementations với SBERT/CLIP và xử lý ảnh thiếu, không phải mã chạy benchmark nguyên bản.
- Đồ thị gồm user, item, metadata text, image và giá trị thông số; chưa mô hình hóa quan hệ xã hội hoặc cây phân cấp specs đầy đủ.
- GCL dùng hai graph views edge dropout và InfoNCE theo loại user/item. Chưa có Co-Guiding hoặc joint loss với RAG.
- Metadata/ảnh là catalog tĩnh transductive, chưa xác minh thời điểm xuất hiện cho từng tương tác.
- Mỗi user chỉ có một cạnh train trong split này; thay seed hoặc vài người test có thể làm kết quả thay đổi mạnh.
- Độ lệch chuẩn qua seed không phải khoảng tin cậy trên toàn bộ quần thể người dùng.
