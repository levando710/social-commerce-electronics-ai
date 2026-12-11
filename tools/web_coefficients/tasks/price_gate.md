# Nhiệm vụ cho Codex: thực nghiệm ngưỡng chặn gợi ý giá (price gate)

Bạn làm việc trong repo D:\DATN (đồ án). Đọc kỹ trước khi làm:
- config/experiments/web_coefficients_v1.json, mục "price_gate" (protocol đã khóa; KHÔNG sửa file này).
- webapp/ai-service/listing/price.py (PriceEstimator.estimate, WANTED, FEW_SIMILAR, ROUGH_ERROR) và module features mà nó import (lf).
- pricing/ (dữ liệu, cách chia train/validation/test của price_listing_v1, pricing/artifacts/price_listing_v1/config.json), webapp/ai-service/price_model/*/meta.json.

Việc cần làm:
1. Tìm các dòng validation và test mà mô hình giá web (webapp/ai-service/price_model) KHÔNG được huấn luyện trên đó. Nếu repo không tách rõ, đọc code huấn luyện để tái tạo đúng cách chia; ghi rõ bạn đã làm thế nào. Không được đoán.
2. Viết script tools/web_coefficients/price_gate/run_price_gate.py: với mỗi dòng, dựng post giống form web (categorySlug, title, description, brand, model, condition, specs) và chạy đúng đường đi của PriceEstimator.estimate nhưng TẮT cổng chặn (gọi lại phần dự đoán của chính code web, ví dụ bằng cách gọi build_row + model như estimate làm; không chép lại công thức theo cách khác). Ghi: known_line, brand known, số thông số chính thiếu, giá dự đoán, giá thật.
3. Tính APE = |dự đoán - thật| / thật. Mốc so sánh "đoán mò": trung vị giá của các dòng train cùng loại hàng.
4. Nhóm theo (known_line, brand_known, missing) cho từng loại hàng; median APE của mô hình và của đoán mò, kèm khoảng bootstrap 95% (10.000 lần lấy mẫu, seed 20261211).
5. Chọn quy tắc trên validation đúng như protocol (các ứng viên: không chặn; chặn khi không rõ dòng máy; chặn khi không rõ dòng máy và (không rõ hãng hoặc thiếu >= k) với k = 1..số thông số chính). Rồi báo kết quả quy tắc đã chọn và quy tắc hiện tại (2*missing >= len(WANTED)) trên test: tỉ lệ được trả giá, median APE các dòng được trả giá, so với đoán mò.
6. Chỉ báo cáo (không chọn): sai số theo số tin tương tự (FEW_SIMILAR=20) và theo loại hàng (ROUGH_ERROR=0.25).
7. Ghi kết quả máy đọc được vào rag/artifacts/evaluation/web_coefficients_v1/price/results.json và một bản tóm tắt tiếng Việt đơn giản vào rag/artifacts/evaluation/web_coefficients_v1/price/summary.md (bảng số, quy tắc chọn, so với quy tắc hiện tại, hạn chế).

Ràng buộc:
- Python: D:\DATN\.venvs\pricing\Scripts\python.exe (có catboost, pandas). Nếu thiếu gói nhỏ thuần Python thì cài vào venv đó.
- KHÔNG sửa bất kỳ file nào ngoài tools/web_coefficients/price_gate/ và rag/artifacts/evaluation/web_coefficients_v1/price/. KHÔNG sửa code web, KHÔNG sửa config, KHÔNG commit, KHÔNG push.
- Không bịa số. Nếu không làm được bước nào, ghi rõ lý do trong summary.md.
- Câu trả lời cuối cùng: tóm tắt ngắn kết quả và đường dẫn các file.
