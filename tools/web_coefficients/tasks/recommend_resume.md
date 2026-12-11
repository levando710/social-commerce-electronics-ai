TIẾP TỤC LẦN 2: lần chạy trước dừng vì Codex hết credit (đã có lại). Validation RetailRocket đã xong trong rag/artifacts/evaluation/web_coefficients_v1/recommend/ (tuning.json, equivalence.json); dùng lại, không chạy lại nếu kết quả còn hợp lệ. Chuỗi tìm kiếm đang chạy lại và sẽ tạo rag/data/external/web_coefficients_v1/english_vectors.npz; hãy chờ file này (kiểm tra mỗi 5 phút, tối đa 6 giờ) rồi làm tiếp phần Amazon và test như yêu cầu dưới đây.

# Nhiệm vụ cho Codex: thực nghiệm hệ số gợi ý bài (phần "recommendation" của protocol)

Repo D:\DATN. Protocol đã khóa: config/experiments/web_coefficients_v1.json (đọc mục "recommendation", "statistics", "adoption", "fidelity"; KHÔNG sửa).
Code web dùng nguyên: webapp/ai-service/recommend/{recommender.py (ContentRecommender), interest.py (Interest, DOUBLINGS_APART)}, settings.py (RecommendationConfig), store.py (newest_first, recommendation_data, recent_searches).

Dữ liệu đã chuẩn bị sẵn:
- Amazon: rag/data/external/benchmarks/product_groups_v1/{train,validation,test}.jsonl; post web của 8.856 item và vector tiếng Anh do phần search tạo: xem tools/web_coefficients/search/ và rag/data/external/web_coefficients_v1/ (english_vectors.npz). Nếu file vector chưa có thì chờ (kiểm lại mỗi 5 phút, tối đa 6 giờ) chứ không tự mã hóa bằng model khác.
- RetailRocket: rag/data/external/retailrocket/prepared/ (xem summary.json). Một agent khác đang chuẩn bị; nếu summary.json chưa có thì làm phần Amazon trước và chờ (kiểm lại mỗi 5 phút, tối đa 6 giờ).

Script đặt trong tools/web_coefficients/recommend/; đầu ra trong rag/artifacts/evaluation/web_coefficients_v1/recommend/.

Các bước:
1. Viết một Store giả (adapter) trả đúng dữ liệu mà ContentRecommender đọc (recommendation_data, recent_searches trả rỗng), để chạy code web thật.
2. Viết bản chạy nhanh (vector hóa) của ContentRecommender (gồm decay, profile, Interest.category/alike với doublings_apart là tham số, MMR, mỗi sản phẩm một bài) rồi KIỂM: với ít nhất 50 người dùng mỗi tập dữ liệu và vài bộ hệ số, top 10 phải trùng hệt code web. Ghi equivalence.json; không trùng thì sửa đến khi trùng. Riêng doublings_apart: hằng số module, khi kiểm thì gán tạm interest.DOUBLINGS_APART trong tiến trình kiểm, không sửa file.
3. Tìm theo tọa độ trên validation đúng protocol (bắt đầu từ bộ web hiện tại, thứ tự như "grids", hai vòng; Amazon chỉ chỉnh text_weight, category_weight, spec_weight, diversity, doublings_apart; RetailRocket chỉ chỉnh save_weight, message_weight, history_half_life, history_limit; view_weight giữ 1; luật like_weight như protocol). Chọn NDCG@10 cao nhất, hòa thì HR@10, rồi giá trị gần giá trị hiện tại. Lưu mọi điểm vào tuning.json.
4. Test đúng một lần: bộ gộp được chọn so với bộ hiện tại trên test Amazon và test RetailRocket. NDCG@10, HR@10, độ đa dạng top 10; bootstrap cặp 10.000 lần, hoán vị dấu 100.000 lần, seed 20261211. Lưu test.json (gồm giá trị từng người dùng).
5. Tóm tắt tiếng Việt đơn giản: rag/artifacts/evaluation/web_coefficients_v1/recommend/summary.md (bộ chọn, bảng validation, test, hệ số không kiểm được và lý do, hạn chế, thời gian chạy).

Python: D:\DATN\.venvs\notebook\Scripts\python.exe. Ràng buộc: KHÔNG sửa code web, config, protocol; KHÔNG commit/push. Không bịa số. Câu trả lời cuối: tóm tắt ngắn + đường dẫn file.
