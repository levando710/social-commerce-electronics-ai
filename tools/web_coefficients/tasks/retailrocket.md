# Nhiệm vụ cho Codex: tải và chuẩn bị dữ liệu RetailRocket

Bạn làm việc trong repo D:\DATN. Đọc trước:
- config/experiments/web_coefficients_v1.json, mục "recommendation" -> "retailrocket" (protocol đã khóa; KHÔNG sửa).
- webapp/ai-service/recommend/recommender.py và recommend/interest.py để hiểu dữ liệu mà ContentRecommender cần (post dict có categorySlug, brand, specs, price; lịch sử là danh sách (post_id, kind) theo thời gian, kind thuộc VIEW/LIKE/SAVE/MESSAGE; vector theo kênh "text"/"image" dạng bytes float32 little-endian).

Việc cần làm:
1. Tải bộ "retailrocket/ecommerce-dataset" bằng Kaggle CLI: D:\DATN\.venvs\kaggle\Scripts\kaggle.exe (token đã có ở ~/.kaggle). Giải nén vào rag/data/external/retailrocket/raw/. Ghi sha256 từng file vào rag/data/external/retailrocket/manifest.json.
2. Viết tools/web_coefficients/retailrocket/prepare.py làm đúng protocol:
   - ánh xạ view->VIEW, addtocart->SAVE, transaction->MESSAGE;
   - nội dung bài: thuộc tính item tại giá trị mới nhất (bỏ "available"; categoryid giữ làm categorySlug, cha của category theo category_tree.csv ghi thêm vào post["parentCategory"]); các thuộc tính còn lại thành token "tên=giá_trị" (giá trị số có tiền tố 'n' giữ nguyên chuỗi), TF-IDF (sklearn, min_df=2) rồi TruncatedSVD 128 chiều (random_state=20261211), chuẩn hóa độ dài 1, lưu float32;
   - chia theo thời gian: 14 ngày cuối là test, 14 ngày trước đó là validation; lịch sử = mọi sự kiện trước cửa sổ; đích = item đầu tiên người dùng thêm giỏ hoặc mua trong cửa sổ mà chưa có trong lịch sử; người dùng có >= 3 sự kiện lịch sử; tối đa 3.000 người mỗi phần, seed 20261211;
   - ứng viên = item có >= 1 sự kiện trong 30 ngày trước cửa sổ và có thuộc tính (mỗi phần một danh sách ứng viên riêng).
3. Lưu ra rag/data/external/retailrocket/prepared/: items.jsonl (item_id, categorySlug, parentCategory), vectors.npy + vector_ids.json, validation.jsonl và test.jsonl (mỗi dòng: user_id, history [[item_id, kind, timestamp], ...] theo thời gian, target item_id, window), candidates_validation.json, candidates_test.json, summary.json (số người, số item, số sự kiện mỗi loại, độ dài lịch sử trung bình/trung vị, tỉ lệ đích nằm trong ứng viên).
4. Kiểm tra: đích luôn nằm trong ứng viên (nếu không, bỏ người đó và đếm số bị bỏ trong summary); không có sự kiện nào của cửa sổ lọt vào lịch sử.

Ràng buộc:
- Python: D:\DATN\.venvs\notebook\Scripts\python.exe (có numpy, pandas, sklearn).
- Chỉ ghi vào tools/web_coefficients/retailrocket/ và rag/data/external/retailrocket/. KHÔNG sửa code web, config, KHÔNG commit, KHÔNG push.
- Không bịa số; nếu tải không được, dừng và báo rõ lỗi.
- Câu trả lời cuối: tóm tắt summary.json và đường dẫn file.
