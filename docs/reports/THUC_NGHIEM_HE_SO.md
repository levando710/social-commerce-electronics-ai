# Thực nghiệm chọn hệ số cho web

Bộ trọng số cũ `1 / 0.5 / 1 / 1` theo thứ tự BM25, ảnh theo chữ, văn bản, ảnh chụp là lựa chọn thiết kế. Hằng `60` trong `60 + rank` có nguồn từ bài báo RRF. Bộ `+0.2 −0.1 −0.8` có nguồn từ thí nghiệm C1 trước đây. Lần này, test ủng hộ việc đổi cả bộ tìm kiếm và tăng trọng số ảnh chụp. Web giữ bộ gợi ý bài và bỏ cổng từ chối gợi ý giá. [Protocol](../../config/experiments/web_coefficients_v1.json) · [Nghiên cứu C1](ket_qua_truy_hoi_c1_c2.md) · [Bài báo RRF](https://cormack.uwaterloo.ca/cormack/cormacksigir09-rrf.pdf).

## 1. Dữ liệu và cách làm

| Phần | Dữ liệu | Cách đo |
|---|---|---|
| Tìm kiếm | 8.856 tin tiếng Anh và 3.000 tin tiếng Việt. Danh mục tiếng Việt giữ đủ 1.080 sản phẩm đích. Mỗi ngôn ngữ có 300 câu validation và 780 câu test. | Dùng bộ mã hóa và cách kiểm điều kiện của web. Lời đáp Codex cho prompt phân tích câu hỏi được kiểm qua hàm web. Chỉ số chính là NDCG@10 của sản phẩm đích. Đo thêm Recall@10, MRR và tỷ lệ thỏa điều kiện trong top 10. |
| Ảnh chụp | 278 câu validation và 735 câu test tiếng Việt có ảnh phụ. | Dùng câu hỏi, ảnh phụ đầu tiên của sản phẩm đích và ảnh chính của mỗi tin. So hai trọng số `photo` trên cùng bộ tìm kiếm đã chọn. |
| Gợi ý Amazon | 985 người dùng validation và 1.149 người dùng test. Danh mục có 8.856 sản phẩm thuộc ba loại hàng. | Mỗi đánh giá là một lượt `VIEW`. Dùng lịch sử train cho validation và thêm sự kiện validation khi test. Loại ứng viên đã thấy. Đo NDCG@10, HR@10 và độ đa dạng trong top 10. |
| Gợi ý RetailRocket | 169 người dùng validation và 202 người dùng test. Hai danh sách ứng viên trước khi bỏ bài đã thấy có 96.694 và 92.496 sản phẩm. | Chia hai cửa sổ theo thời gian, mỗi cửa sổ 14 ngày. Đích là sản phẩm mới với người dùng mà họ thêm vào giỏ hoặc mua đầu tiên trong cửa sổ. Dùng TF-IDF và SVD 128 chiều. `view → VIEW`, `addtocart → SAVE`, `transaction → MESSAGE`. |
| Gợi ý giá | Tin rao từ `price_listing_v1`. Tách theo nhóm gần trùng, tỷ lệ 70/15/15. | Chạy mô hình web khi tắt cổng. Gom nhóm theo loại hàng, tình trạng rõ dòng, rõ hãng và số thông số thiếu. Đo APE trung vị trên cùng các tin được trả giá. Mốc đoán là trung vị giá train của loại hàng. |

APE là sai số tuyệt đối chia cho giá rao thật. NDCG@10 thưởng cho việc đưa đích lên cao trong 10 vị trí đầu. Recall@10 và HR@10 đo tỷ lệ có đích trong 10 vị trí đầu của các tập tương ứng. MRR tính nghịch đảo thứ hạng đích. Độ đa dạng dùng 1 trừ cosine trung bình giữa các bài có vector trong top 10. [Tìm kiếm](../../rag/artifacts/evaluation/web_coefficients_v1/search/summary.md) · [Gợi ý](../../rag/artifacts/evaluation/web_coefficients_v1/recommend/summary.md) · [RetailRocket đã chuẩn bị](../../rag/data/external/retailrocket/prepared/summary.json) · [Log RetailRocket](../../tools/web_coefficients/logs/retailrocket.final.txt) · [Giá](../../rag/artifacts/evaluation/web_coefficients_v1/price/summary.md).

Bản tính nhanh tìm kiếm trùng top 10 và thứ tự BM25 của web trên 60 câu, qua 294 lượt đối chiếu. Bản tính nhanh gợi ý trùng top 10 ở 200/200 lượt người dùng–cấu hình Amazon và 150/150 lượt RetailRocket. Phần giá đối chiếu từng tin với hàm web gốc và kiểm tra dữ liệu với hồ sơ huấn luyện. [Đối chiếu tìm kiếm](../../rag/artifacts/evaluation/web_coefficients_v1/search/equivalence.json) · [Đối chiếu gợi ý](../../rag/artifacts/evaluation/web_coefficients_v1/recommend/equivalence.json) · [Đối chiếu giá](../../rag/artifacts/evaluation/web_coefficients_v1/price/results.json).

## 2. Lưới đã thử

| Bước | Giá trị thử |
|---|---|
| S1 · BM25 riêng | `k1` ∈ {0.6, 0.9, 1.2, 1.5, 2.0}. `b` ∈ {0.3, 0.5, 0.75, 0.9}. |
| S2 · Trộn kênh | BM25, văn bản và ảnh theo chữ cùng thử {0, 0.25, 0.5, 1, 2}. Bỏ bộ toàn 0 và chỉ giữ một đại diện cho mỗi nhóm tỷ lệ. `k0` ∈ {10, 30, 60, 100}. Độ sâu ∈ {50, 100, 200}. Tắt điểm C1 và vẫn lọc theo loại hàng. |
| S3 · C1 | `a` ∈ {0, 0.05, 0.1, 0.2, 0.4, 0.8}. `b` ∈ {0, 0.025, 0.05, 0.1, 0.2, 0.4}. `c` ∈ {0.1, 0.2, 0.4, 0.8, 1.6, 3.2}. Điều kiện `b < c`. |
| S4 · Ảnh chụp | `photo_weight` ∈ {0, 0.25, 0.5, 1, 2, 4}. Giữ lựa chọn S1–S3. |
| Gợi ý Amazon | `text_weight` ∈ {0, 0.25, 0.5, 0.75, 1}. `category_weight` ∈ {0, 0.1, 0.3, 0.6, 1}. `spec_weight` ∈ {0, 0.2, 0.4, 0.8}. `doublings_apart` ∈ {1, 2, 3, 4}. `diversity` ∈ {0.5, 0.7, 0.85, 1}. |
| Gợi ý RetailRocket | `save_weight` ∈ {1, 2, 3, 5, 8}. `message_weight` ∈ {1, 2, 4, 8, 16}. `history_half_life` ∈ {0, 5, 10, 20, 50}. `history_limit` ∈ {10, 20, 50, 100}. Cố định `view_weight = 1` và `text_weight = 1` cho tập này. |
| Cổng giá | Trả giá mọi tin. Hoặc chặn tin không rõ dòng. Hoặc chặn khi không rõ dòng và (không rõ hãng hoặc thiếu ít nhất `k` thông số chính), với `k` từ 1 đến số thông số chính của loại hàng. |

Tìm kiếm chọn lần lượt qua các bước theo NDCG@10, Recall@10 rồi độ gần bộ cũ. Gợi ý duyệt từng hệ số trong hai vòng. Hòa NDCG@10 thì xét HR@10, độ gần mặc định web rồi thứ tự trong lưới. [Lưới và quy tắc](../../config/experiments/web_coefficients_v1.json) · [Điểm từng cấu hình tìm kiếm](../../rag/artifacts/evaluation/web_coefficients_v1/search/tuning.json) · [Điểm từng cấu hình gợi ý](../../rag/artifacts/evaluation/web_coefficients_v1/recommend/tuning.json).

## 3. Kết quả validation

| Bước | Số cấu hình | Lựa chọn | NDCG@10 | Recall@10 | MRR | Tỷ lệ thỏa |
|---|---:|---|---:|---:|---:|---:|
| S1 | 20 | `k1=1.2, b=0.9` | 0.1177 | 0.2100 | 0.1013 | 0.7047 |
| S2 | 732 | `bm25=2, text=0.25, image=0, k0=100, depth=100` | 0.1307 | 0.2267 | 0.1132 | 0.7224 |
| S3 | 180 | `a=0.8, b=0.2, c=3.2` | 0.2085 | 0.3233 | 0.1877 | 0.8909 |
| S4 | 6 | `photo=4` | 0.3614 | 0.5504 | 0.3149 | 0.8894 |

Mỗi dòng là cấu hình thắng ở bước tương ứng. S4 dùng tập con có ảnh phụ. [Kết quả tìm kiếm](../../rag/artifacts/evaluation/web_coefficients_v1/search/summary.md).

| Tập gợi ý | Bộ | NDCG@10 | HR@10 | Đa dạng |
|---|---|---:|---:|---:|
| Amazon | Cũ | 0.020014 | 0.031472 | 0.191412 |
| Amazon | Chọn riêng trên Amazon | 0.025792 | 0.043655 | 0.200372 |
| RetailRocket | Cũ | 0.010742 | 0.017751 | 0.042970 |
| RetailRocket | Chọn riêng trên RetailRocket | 0.015673 | 0.023669 | 0.044898 |

Amazon chọn `text_weight=0.75`, `category_weight=0`, `spec_weight=0.2`, `doublings_apart=2` và `diversity=0.5`. RetailRocket chọn `save_weight=1`, `message_weight=4`, `history_half_life=10` và `history_limit=50`. Hai kết quả được ghép thành một bộ để test. Quy tắc lấy trung điểm cho `LIKE` cho ra `VIEW = LIKE = SAVE = 1`. Bộ thử vì vậy vi phạm thứ tự nghiêm ngặt `VIEW < LIKE < SAVE`. [Kết quả validation gợi ý](../../rag/artifacts/evaluation/web_coefficients_v1/recommend/summary.md).

| Loại hàng | Train | Validation | Test | Trung vị train (đ) | Tỷ lệ trả giá đã chọn | APE mô hình | APE đoán |
|---|---:|---:|---:|---:|---:|---:|---:|
| Tai nghe | 1.952 | 391 | 402 | 1.000.000 | 100.00% | 39.69% | 72.22% |
| Laptop | 6.559 | 1.435 | 1.393 | 9.500.000 | 100.00% | 11.08% | 49.97% |
| Điện thoại | 8.486 | 1.786 | 1.761 | 5.800.000 | 100.00% | 13.41% | 65.88% |

Validation chọn trả giá mọi tin ở cả ba loại hàng. Với laptop và điện thoại, mọi nhóm đều có sai số mô hình thấp hơn mốc đoán. Tai nghe có một nhóm gồm 4 tin rõ dòng, rõ hãng và thiếu 2 thông số. Nhóm này có APE mô hình 84.37% và APE đoán 40.35%. Các cổng trong lưới đều bỏ sót nhóm này. Theo quy tắc dự phòng, chọn cổng trả nhiều tin nhất trong số các cổng có APE trên tin được trả giá thấp hơn mốc đoán. [Bảng đầy đủ các cổng](../../rag/artifacts/evaluation/web_coefficients_v1/price/summary.md).

## 4. Kết quả test

### Tìm kiếm, ảnh và gợi ý

Chênh lệch là NDCG@10 của bộ chọn trừ bộ cũ. CI95 lấy từ bootstrap cặp 10.000 lần. Giá trị p thô là p hai phía từ 100.000 lần hoán vị dấu cặp. Đơn vị ghép cặp là câu hỏi hoặc người dùng. [Test tìm kiếm và ảnh](../../rag/artifacts/evaluation/web_coefficients_v1/search/test.json) · [Test gợi ý](../../rag/artifacts/evaluation/web_coefficients_v1/recommend/test.json).

| Phép so sánh | Số câu hoặc người | NDCG@10 cũ | NDCG@10 chọn | Chênh lệch | CI95 của chênh lệch | p thô | p Holm |
|---|---:|---:|---:|---:|---|---:|---:|
| Tìm kiếm tiếng Việt | 780 | 0.2031 | 0.2272 | +0.024096 | [+0.011625, +0.036538] | 0.000149999 | 0.000449996 |
| Ảnh tiếng Việt | 735 | 0.3129 | 0.3994 | +0.086518 | [+0.070965, +0.102327] | 0.000010000 | 0.000040000 |
| Gợi ý Amazon | 1.149 | 0.016132 | 0.022550 | +0.006419 | [+0.002930, +0.010142] | 0.000349997 | 0.000699993 |
| Gợi ý RetailRocket | 202 | 0.004614 | 0.003123 | −0.001490 | [−0.004471, 0.000000] | 1.000000000 | 1.000000000 |
| Tìm kiếm tiếng Anh · phép canh | 780 | 0.1319 | 0.1442 | +0.012362 | [+0.002719, +0.022165] | 0.014329857 | — |

Holm dùng bốn p thô theo thứ tự tăng dần: ảnh, tìm kiếm tiếng Việt, Amazon, RetailRocket. Nhân lần lượt với 4, 3, 2, 1 rồi lấy giá trị lớn nhất từ đầu đến vị trí đang xét và chặn trên ở 1. Tính từ p gốc trước khi làm tròn. Hai giá trị Holm của gợi ý khớp với trường `adoption.p_holm` đã lưu. Tiếng Anh là phép canh riêng. Cột “cũ” của phép ảnh dùng `photo=1` trên chính bộ tìm kiếm S1–S3 đã chọn. [Giá trị gốc](../../rag/artifacts/evaluation/web_coefficients_v1/recommend/test.json) · [Cấu hình từng phép tìm kiếm](../../rag/artifacts/evaluation/web_coefficients_v1/search/test.json).

| Chỉ số phụ trên test | Cũ → chọn |
|---|---|
| Tìm kiếm tiếng Việt | Recall@10 0.3218 → 0.3462. MRR 0.1818 → 0.2046. Tỷ lệ thỏa 0.8886 → 0.8965. |
| Tìm kiếm tiếng Anh | Recall@10 0.2051 → 0.2282. MRR 0.1206 → 0.1296. Tỷ lệ thỏa 0.9024 → 0.9142. |
| Ảnh tiếng Việt | Recall@10 0.4422 → 0.5810. MRR 0.2855 → 0.3538. Tỷ lệ thỏa 0.8966 → 0.8966. |
| Amazon | HR@10 0.031332 → 0.045257. Đa dạng 0.195951 → 0.203529. |
| RetailRocket | HR@10 0.009901 → 0.004950. Đa dạng 0.052637 → 0.054570. |

Nguồn chỉ số phụ. [Tìm kiếm và ảnh](../../rag/artifacts/evaluation/web_coefficients_v1/search/summary.md) · [Gợi ý](../../rag/artifacts/evaluation/web_coefficients_v1/recommend/summary.md).

### Kết quả test giá

| Loại hàng | Cổng | Tin được trả giá | APE mô hình [CI95] | APE đoán [CI95] |
|---|---|---:|---|---|
| Tai nghe | Chọn | 402/402 (100.00%) | 32.63% [28.33%, 36.27%] | 75.00% [71.43%, 81.46%] |
| Tai nghe | Cũ | 199/402 (49.50%) | 21.85% [18.40%, 28.24%] | 69.69% [66.67%, 71.43%] |
| Laptop | Chọn | 1.393/1.393 (100.00%) | 12.50% [11.75%, 13.45%] | 49.47% [46.93%, 51.28%] |
| Laptop | Cũ | 1.374/1.393 (98.64%) | 12.43% [11.73%, 13.43%] | 48.66% [46.91%, 51.28%] |
| Điện thoại | Chọn | 1.761/1.761 (100.00%) | 12.78% [12.00%, 14.13%] | 65.71% [64.42%, 66.86%] |
| Điện thoại | Cũ | 1.728/1.761 (98.13%) | 12.50% [11.72%, 13.47%] | 65.71% [64.31%, 66.67%] |
| Gộp | Chọn | 3.556/3.556 (100.00%) | 14.00% [13.28%, 14.50%] | 61.31% [60.00%, 63.17%] |
| Gộp | Cũ | 3.301/3.556 (92.83%) | 12.87% [12.24%, 13.59%] | 60.00% [58.42%, 61.33%] |

Test có hai nhóm mà mô hình thua mốc đoán. Mỗi nhóm chỉ có một tin thiếu hãng, dòng và một thông số chính. APE của laptop là 17.78% so với 5.56%. APE của điện thoại là 80.00% so với 16.00%. Điều kiện test xét APE trung vị trên các tin mà cổng đã chọn trả giá. Bảng giá dùng CI95 bootstrap theo dòng. Phép kiểm này nằm ngoài bốn phép Holm. [Kết quả giá theo nhóm](../../rag/artifacts/evaluation/web_coefficients_v1/price/summary.md).

## 5. Quyết định

| Phần | Quyết định theo protocol |
|---|---|
| Tìm kiếm | **Áp dụng cả bộ BM25, trộn kênh và C1.** p Holm dưới 0.05 và CI95 tiếng Việt nằm trên 0. Chênh lệch trên tiếng Anh dương nên qua phép canh. `k1=1.2` và độ sâu 100 được validation chọn lại. |
| Ảnh chụp | **Đổi trọng số từ 1 lên 4.** p Holm dưới 0.05 và CI95 nằm trên 0. |
| Gợi ý bài | **Giữ toàn bộ bộ hiện tại.** Protocol yêu cầu bộ gộp đạt trên cả hai tập. RetailRocket có p Holm bằng 1 và CI95 có đầu trên bằng 0. Riêng trên Amazon, bộ gộp tốt hơn có ý nghĩa về NDCG@10. Kết quả Amazon là nhận xét phụ cho quyết định chung. |
| Gợi ý giá | **Bỏ cổng từ chối theo độ đầy đủ thông tin.** Cổng trả mọi tin được chọn trên validation. Trên test, APE trung vị của nó thấp hơn mốc đoán theo loại hàng ở cả ba loại và khi gộp. Giữ báo cáo thông số thiếu và cảnh báo độ tin cậy. |

## 6. Hệ số web và nguồn

### Tìm kiếm

| Hệ số | Cũ | Mới | Nguồn |
|---|---:|---:|---|
| BM25 `k1` · `BM25_SATURATION` | 1.2 | 1.2 | BM25 từ tài liệu khoa học. Validation lần này chọn lại 1.2 cho tin đăng. |
| BM25 `b` · `BM25_LENGTH_NORMALIZATION` | 0.75 | 0.9 | Giá trị cũ nằm trong khoảng thực nghiệm thường gặp của BM25. Giá trị mới do S1 chọn. Nghiên cứu cũ cũng chọn 0.9, đi với `k1=1.5`. |
| BM25 `b` khi tìm đoạn tài liệu hướng dẫn | 0.75 | 0.75 | Giá trị kế thừa. Thực nghiệm lần này tính điểm trên tin đăng. |
| Hệ số làm trơn IDF BM25 | 0.5 | 0.5 | Dạng trọng số Robertson–Sparck Jones của BM25. Web dùng `log1p` để giữ IDF dương. |
| RRF `k0` | 60 | 100 | 60 từ bài báo RRF. S2 chọn 100 trên validation. |
| `channel_depth` | 100 | 100 | Độ sâu cũ cũng dùng trong `retrieval_study_v1`. S2 chọn lại 100. |
| `weights.bm25` | 1.0 | 2.0 | Cũ đặt tay. Mới do S2 chọn trong bộ trọng số. |
| `weights.text` | 1.0 | 0.25 | Cũ đặt tay. Mới do S2 chọn trong bộ trọng số. |
| `weights.image` · ảnh theo chữ | 0.5 | 0.0 | Cũ đặt tay. Mới do S2 chọn trong bộ trọng số. Web 1.12.0 dùng 0.25, xem mục 8. |
| `weights.photo` · ảnh chụp | 1.0 | 4.0 | Cũ đặt tay. S4 chọn 4 và phép test ảnh đạt. |
| C1 `a` · cộng điểm khi thỏa | 0.2 | 0.8 | Cũ từ validation của `retrieval_study_v1`. Mới do S3 chọn. |
| C1 `b` · trừ điểm khi chưa rõ | 0.1 | 0.2 | Cũ từ validation của `retrieval_study_v1`. Mới do S3 chọn. |
| C1 `c` · trừ điểm khi vi phạm | 0.8 | 3.2 | Cũ từ validation của `retrieval_study_v1`. Mới do S3 chọn. |

Robertson và Zaragoza (2009) tổng hợp các khoảng thường cho kết quả tốt, `1.2 < k1 < 2` và `0.5 < b < 0.8`. Bài báo nêu các giá trị phụ thuộc vào tài liệu và truy vấn. Cormack, Clarke và Büttcher (2009) dùng `k=60` sau thử nghiệm thăm dò. Web dùng RRF có trọng số và chuẩn hóa theo điểm tối đa. [BM25, mục 3.5](https://www.staff.city.ac.uk/~sbrp622/papers/foundations_bm25_review.pdf) · [RRF, mục 1](https://cormack.uwaterloo.ca/cormack/cormacksigir09-rrf.pdf).

Nghiên cứu cũ chọn C1 `0.2 / 0.1 / 0.8` và chọn bộ trộn cố định `2 / 0 / 0.25` theo thứ tự BM25, văn bản, ảnh theo chữ. C1 tăng tỷ lệ vị trí thỏa tất cả yêu cầu so với BM25 và bộ trộn chưa kiểm điều kiện. Các mức tăng được báo cáo là +0.124 và +0.117, đều có p Holm dưới 0.001. Bộ tìm kiếm mới được kiểm chung trên NDCG@10. [Lựa chọn cũ](../../rag/artifacts/evaluation/retrieval_study_v1/locked.json) · [Báo cáo C1 và C2](ket_qua_truy_hoi_c1_c2.md) · [Lựa chọn mới](../../rag/artifacts/evaluation/web_coefficients_v1/search/tuning.json).

### Gợi ý bài

| Hệ số | Cũ | Đề cử | Mới trên web | Nguồn và cách đọc |
|---|---:|---:|---:|---|
| `text_weight` | 0.5 | 0.75 | 0.5 | Cũ từ validation của `content_profile_cold` trong `group_study_v1`. Đề cử do Amazon chọn. |
| `view_weight` | 1.0 | 1.0 | 1.0 | Mốc thiết kế và giữ cố định trong lưới. |
| `like_weight` | 2.0 | 1.0 | 2.0 | Cũ đặt theo độ mạnh tương tác. Thiếu sự kiện tương ứng. Đề cử do quy tắc trung điểm. |
| `save_weight` | 3.0 | 1 | 3.0 | Cũ đặt tay. Đề cử từ RetailRocket. |
| `message_weight` | 4.0 | 4 | 4.0 | Cũ đặt tay. Validation RetailRocket chọn lại 4 với giao dịch làm đại diện. |
| `history_limit` | 50 | 50 | 50 | Giới hạn thiết kế. RetailRocket chọn lại 50. |
| `history_half_life` | 20.0 | 10 | 20.0 | Số sự kiện mới hơn làm trọng số giảm một nửa. Cũ đặt tay. Đề cử từ RetailRocket. |
| `category_weight` | 0.3 | 0 | 0.3 | Cũ đặt tay. Đề cử từ Amazon. |
| `spec_weight` | 0.4 | 0.2 | 0.4 | Cũ đặt tay. Đề cử từ Amazon. |
| `search_weight` | 0.3 | 0.3 | 0.3 | Lựa chọn thiết kế. Cả hai tập thiếu log tìm kiếm. |
| `search_limit` | 5 | 5 | 5 | Giữ tối đa 5 lượt tìm gần đây. Cả hai tập thiếu log tìm kiếm. |
| `diversity` | 0.7 | 0.5 | 0.7 | Dùng công thức MMR. 0.7 do web đặt tay. Amazon chọn đề cử 0.5. |
| `DOUBLINGS_APART` | 2 | 2 | 2 | Khoảng cách log₂ của RAM, lưu trữ và giá tại điểm độ gần bằng 0. Cũ đặt tay. Amazon chọn lại 2. |
| `TIERS_APART` | 3 | — | 3 | Khoảng cách bậc chip tại điểm độ gần bằng 0. Ngoài lưới. |
| Bậc chip | 1–5, có bậc 4.5 | — | 1–5, có bậc 4.5 | Luật tay theo mẫu chip. Chưa đối chiếu bằng benchmark phần cứng. |
| Ngưỡng lý do gợi ý | 0.5 theo lần tìm, 0.7 theo độ gần thông số | — | 0.5 và 0.7 | Lựa chọn thiết kế cho lời giải thích. Ngoài lưới. |
| Số ứng viên xét MMR | `max(4 × limit, 20)` | — | `max(4 × limit, 20)` | Giới hạn chi phí tính điểm. Ngoài lưới. |

Trọng số ảnh trong vector gợi ý là `1 − text_weight`, tức 0.5 ở cả hai phiên bản web. Trọng số phạt trùng trong MMR là `1 − diversity`, tức 0.3 ở cả hai phiên bản. Carbonell và Goldstein (1998) đưa ra công thức MMR và có ví dụ dùng `λ=0.7` để ưu tiên mức phù hợp trong tìm tài liệu. Giá trị phù hợp cho gợi ý bài cần bằng chứng trên dữ liệu gợi ý. [Nghiên cứu MMR](https://www.cs.cmu.edu/afs/cs/Web/People/jgc/publication/MMR_DiversityBased_Reranking_SIGIR_1998.pdf) · [Hồ sơ nghiên cứu gợi ý cũ](../../rag/artifacts/evaluation/group_study_v1/reference/reference.json) · [Bộ đề cử lần này](../../rag/artifacts/evaluation/web_coefficients_v1/recommend/tuning.json) · [Mã gợi ý](../../webapp/ai-service/recommend/recommender.py) · [Độ gần thông số](../../webapp/ai-service/recommend/interest.py).

### Bộ mã hóa và giá

| Tham số | Cũ | Mới | Nguồn |
|---|---|---|---|
| Encoder văn bản | `paraphrase-multilingual-MiniLM-L12-v2` · `e8f8c211226b894fcb81acc59f3b34ba3efd5f42` | Cùng mô hình và revision | MiniLM đa ngôn ngữ từng dùng trong nghiên cứu cũ. Lần này cố định encoder khi thử hệ số web. |
| Encoder ảnh tin và ảnh chụp | `clip-ViT-B-32` · `327ab6726d33c0e22f920c83f2ff9e4bd38ca37f` | Cùng mô hình và revision | CLIP từng dùng cho ảnh chính trong nghiên cứu cũ. Lần này dùng encoder web có sẵn. |
| Encoder truy vấn chữ vào ảnh | `clip-ViT-B-32-multilingual-v1` · `58edf8cada9e398793dca955574a48cbb7f18be2` | Cùng mô hình và revision | Lựa chọn thiết kế cho truy vấn đa ngôn ngữ. Lần này đo trọng số kênh. |
| Số ảnh mỗi tin, ngân sách lập chỉ mục và truy vấn | 4 ảnh, 8 giây và 4 giây | 4 ảnh, 8 giây và 4 giây | Thiết kế về chi phí. Thực nghiệm dùng một ảnh chính cho mỗi tin. |
| Chế độ và luồng CPU encoder | Mặc định `off`. Chế độ `local` dùng 2 luồng CPU, vector `float32` chuẩn hóa độ dài 1 | Cùng chế độ, số luồng và kiểu vector | Thiết kế triển khai. |
| Cổng giá | Không rõ dòng và (không rõ hãng hoặc `2 × số thiếu ≥ số thông số chính`) | Trả giá mọi tin thuộc loại hàng có mô hình | Cũ là luật thiết kế. Mới theo validation và test lần này. |
| `WANTED` · số thông số chính | Laptop 3, điện thoại 1, tai nghe 2 | Laptop 3, điện thoại 1, tai nghe 2 | Chọn theo biểu mẫu. Dùng để báo thông số thiếu. |
| Ngưỡng dữ liệu mô hình giá | Tình trạng 0–100%. Màn hình laptop 9–19 inch. RAM điện thoại tối đa 24 GB. Sức khỏe pin điện thoại 40–100% | Cùng các ngưỡng | Quy tắc trích đặc trưng kế thừa từ dữ liệu huấn luyện giá. |
| `FEW_SIMILAR` | 20 tin | 20 tin | Ngưỡng thiết kế báo ít tin tương tự khi biết dòng. Kết quả có bảng sai số hai phía của ngưỡng. |
| `ROUGH_ERROR` | 0.25 | 0.25 | Ngưỡng thiết kế để báo ước lượng thô nếu APE trung vị trong metadata vượt 25%. |
| Mô hình và tham số học cho giá | Tai nghe `title_mae_d8`, laptop `title_mae_d6`, điện thoại `baseline_median_similar` | Cùng ba mô hình | Mô hình từ nghiên cứu `price_listing_v1`. Cổng được thử trên dự báo cố định của ba mô hình. |
| Khoảng log quanh giá dự báo | Tai nghe [−0.546908, 0.536195], laptop [−0.149766, 0.145186], điện thoại [−0.220176, 0.163876] | Cùng ba khoảng | Độ lệch học được, lưu trong `range_log` của từng mô hình. Bảng hiển thị đến 6 chữ số thập phân. |
| Làm tròn giá và số báo cáo | Giá 3 chữ số có nghĩa. Độ phủ làm tròn 2 chữ số thập phân. APE làm tròn 3 chữ số thập phân | Cùng cách hiển thị | Thiết kế cho độ chính xác hiển thị. |

Nguồn cấu hình. [Encoder](../../webapp/ai-service/config/encoders.json) · [Encoder dùng trong thực nghiệm](../../rag/artifacts/evaluation/web_coefficients_v1/search/encoding.json) · [Cổng và cảnh báo giá](../../webapp/ai-service/listing/price.py) · [Metadata tai nghe](../../webapp/ai-service/price_model/headphones/meta.json) · [Metadata laptop](../../webapp/ai-service/price_model/laptop/meta.json) · [Metadata điện thoại](../../webapp/ai-service/price_model/phone/meta.json).

### Ngưỡng thiết kế và vận hành

| Tham số | Cũ | Mới | Nguồn |
|---|---|---|---|
| Bố cục bảng tin | 4 bài theo thời gian và 6 gợi ý mỗi 10 mục | 4 và 6 mỗi 10 mục | Thiết kế sản phẩm. |
| Lọc và lấy ứng viên bảng tin | Tối đa 30 ngày tuổi. Lấy tối đa 60 gợi ý, giữ tối đa 30 | 30 ngày, 60, 30 | Thiết kế sản phẩm. |
| Cache và thời gian chờ gợi ý bảng tin | Cache 60 giây, nghỉ 30 giây sau lỗi. Chờ kết nối 300 ms và đọc 800 ms | 60 giây, 30 giây, 300 ms, 800 ms | Thiết kế độ trễ. |
| Kết quả API và số bài được nhắc | Mặc định 10 kết quả, tối đa 100 qua API tìm kiếm hoặc gợi ý. Chat trả tối đa 10 kết quả và nhắc tối đa 3 bài | 10, 100, 10, 3 | Thiết kế giao diện và giới hạn API. |
| Truy vấn kiểu “khoảng” và quy đổi | ±15%. 1 TB thành 1.024 GB. Pin 0–100%. Mẫu RAM/dung lượng `8/128` dùng danh sách dung lượng trong mã | Cùng biên và cách quy đổi | Luật thiết kế và quy ước đơn vị của web. |
| Tóm tắt thông số | Tối đa 6 thông số phụ | 6 | Giới hạn độ dài văn bản lập chỉ mục. |
| Hỏi tiếp trong phiên | Tối đa 6 từ cho câu ngắn, giữ 300 ký tự và 1.000 phiên | 6 từ, 300 ký tự, 1.000 phiên | Luật thiết kế hội thoại. |
| Đoạn tài liệu hướng dẫn | Đoạn tối đa 900 ký tự. Lấy tối đa 3 đoạn. Ngưỡng trùng từ là ít nhất 2 và ít nhất nửa số từ có nghĩa. Khi chỉ có 1 từ thì có thể khớp theo tiêu đề. Điểm BM25 nhân với `1 + tỷ lệ từ trùng tiêu đề` | Cùng ngưỡng và cách chấm | Lựa chọn thiết kế cho hỏi đáp tài liệu. |
| Tải và đọc ảnh | 1.5 giây, 5 MiB, 12 triệu pixel. Backend thu nhỏ ảnh chat xuống cạnh dài tối đa 400 px | Cùng giới hạn | Lựa chọn kích thước và độ trễ. |
| Phân tích câu hỏi bằng LLM | 6 giây, 500 ký tự đầu vào, `searchText` tối đa 120 ký tự và 12 từ theo prompt. Tối đa 12 điều kiện trước đó, 32 KiB phản hồi, 400 token đầu ra, nhiệt độ 0. Trần kiểm giá 1 tỷ, dung lượng 4.096 GB và màn hình 100 inch | Cùng giới hạn | Hợp đồng kiểm đầu ra và ngân sách thời gian. |
| Sinh câu trả lời bằng LLM | Ngân sách chat 15 giây. LLM mặc định 10 giây, trần 12 giây. Mặc định 500 token và 200 lượt/ngày. Câu hỏi 1.000 ký tự, chuỗi bằng chứng 256 ký tự, câu trả lời 3.000 ký tự, thân phản hồi 64 KiB | Cùng giới hạn | Thiết kế độ trễ, dung lượng và chi phí. |
| Chờ SQLite | 10 giây cho thao tác thông thường, 0.25 giây khi ghi hạn mức LLM | 10 giây và 0.25 giây | Thiết kế độ trễ. |
| Cảnh báo tin đăng | Pin [0, 100]% và máy mới từ 95%. Dung sai màn hình 0.1 inch. Điện thoại mặc định coi dung lượng không nhãn từ 64 GB là bộ nhớ. Điện thoại có biên RAM [0.125, 64] GB, lưu trữ [0.125, 4.096] GB, màn hình [1, 12] inch, giá sàn cảnh báo 100.000 đ. Laptop có biên RAM [0.5, 512] GB, lưu trữ [1, 32.768] GB, màn hình [5, 24] inch, giá sàn cảnh báo 300.000 đ | Cùng các ngưỡng | Luật phát hiện dữ liệu bất thường. Cảnh báo không cộng điểm. |
| Ngưỡng diễn giải nhu cầu | Theo từng bộ điều kiện trong `config/needs.json`, xem danh sách giá trị ngay dưới bảng | Cùng các ngưỡng | Luật thiết kế. Mỗi mục có ghi mức căn cứ của nguồn tham khảo trong config. Lần này chỉ thử hệ số xếp hạng trên kết quả phân tích câu hỏi. |
| Chào hỏi | Mẫu khớp toàn câu, không có hệ số chấm | Cùng luật | Luật thiết kế hội thoại. |

Các ngưỡng số của nhu cầu có cùng giá trị ở hai phiên bản. Chơi game dùng RAM 16 GB cho laptop, 8 GB cho điện thoại và chip bậc 4. Lập trình dùng RAM 16 GB, chip bậc 3, ổ 512 GB. Đồ họa dùng RAM 16 GB, chip bậc 4, ổ 512 GB và 100% sRGB. Văn phòng dùng RAM 8 GB và ổ 256 GB. Nhiều RAM dùng 12 GB cho điện thoại và 16 GB cho laptop. Nhiều lưu trữ dùng 256 GB và 512 GB. Màn hình mượt dùng 90 Hz và 120 Hz. Các ngưỡng còn lại gồm 1.000 nit, 100% sRGB, màn hình lớn từ 15 inch trên laptop và 6.5 inch trên điện thoại, điện thoại gọn tối đa 6.1 inch, laptop dễ mang tối đa 14 inch. Trọng lượng nhẹ tối đa 1.5 kg trên laptop và 175 g trên điện thoại. Pin lâu dùng 5.000 mAh, 56 Wh và 8 giờ cho điện thoại, laptop và tai nghe. Pin khỏe từ 85%. Sạc nhanh điện thoại từ 25 W. Camera chính và selfie từ 12 MP, zoom từ 2×, webcam từ 1080p. Tai nghe chơi game cần ít nhất 1 mic, gọi điện cần 2 mic. Chống nước dùng cấp 4 cho tai nghe thể thao và 7 cho điện thoại. Bluetooth từ 5.3. Mẫu mới từ năm 2022, hỗ trợ lâu từ 4 năm, điện thoại cho người lớn tuổi có màn từ 6.5 inch. [Cấu hình nhu cầu](../../webapp/ai-service/config/needs.json).

Nguồn các giới hạn. [Tích hợp web](../../webapp/docs/AI_INTEGRATION.md) · [Ràng buộc](../../webapp/ai-service/search/constraints.py) · [Ngưỡng cảnh báo](../../webapp/ai-service/config/warnings.json) · [Hỏi đáp tài liệu](../../webapp/ai-service/assistant/knowledge.py) · [Phân tích câu hỏi](../../webapp/ai-service/search/llm_understanding.py) · [Sinh câu trả lời](../../webapp/ai-service/assistant/llm.py).

## 7. Những gì đã sửa trong web

- Tăng `ranking.json` từ 1.10.0 lên 1.11.0 và ghi nguồn. Dùng BM25 `1.2 / 0.9` cho tin đăng. Bộ tìm tài liệu hướng dẫn vẫn dùng `b = 0.75`.
- Tắt kênh ảnh theo chữ khi trọng số bằng 0. Kênh đó trả hạng `null` và không cung cấp ảnh trích dẫn. Kênh `photo` vẫn có thể cung cấp ảnh khớp. Phần RRF bằng 0 nếu tổng trọng số của các kênh có mặt bằng 0. Điểm C1 vẫn được tính.
- Bỏ nhánh từ chối gợi ý giá vì thiếu dữ liệu. Giữ các trường báo cáo, trong đó có thông số thiếu, mức sai số, số tin tương tự và cảnh báo. Loại hàng thiếu mô hình vẫn trả `available: false`.
- Cập nhật tài liệu tích hợp và kiểm thử. Kiểm thử bao phủ kênh trọng số 0, phép chuẩn hóa RRF và gợi ý giá khi thiếu hãng, dòng và thông số.

Toàn bộ 162 bài kiểm thử `ai-service` đạt với `python -m unittest discover -s tests`. Môi trường notebook thiếu `pytest`. Lần chạy dùng thư viện CatBoost từ môi trường pricing. Kiểm tra thêm ba mô hình giá thật với tin thiếu thông tin cho thấy cả ba đều trả giá và cảnh báo.

## 8. Điều chỉnh sau thực nghiệm: giữ kênh ảnh theo chữ

Protocol chọn `weights.image = 0`. Với mức 0, câu hỏi chỉ có chữ không xét ảnh tin đăng và không có ảnh trích dẫn. Trong khi đó, màu, vết trầy hay kiểu dáng thường chỉ thấy trong ảnh khi người bán không ghi ra. Web 1.12.0 vì vậy đặt `weights.image = 0.25`, giữ nguyên mọi hệ số khác. Đây là lựa chọn thiết kế, không phải kết quả của protocol, và không thuộc họ Holm.

Phân tích bổ sung dùng lại câu hỏi, vector và chỉ số của thực nghiệm, sau khi test đã chạy. Bảng so mức 0.25 với bộ đã chọn (mức 0). CI95 bootstrap cặp, p hoán vị dấu hai phía, chưa hiệu chỉnh.

| Tập | Số câu | NDCG@10 mức 0 | NDCG@10 mức 0.25 | Chênh lệch [CI95] | p | Recall@10 |
|---|---:|---:|---:|---|---:|---|
| Validation tiếng Việt | 300 | 0.2085 | 0.2124 | +0.0038 [−0.0087, +0.0170] | 0.56 | 0.3233 → 0.3433 |
| Test tiếng Việt | 780 | 0.2272 | 0.2217 | −0.0055 [−0.0121, +0.0013] | 0.12 | 0.3462 → 0.3474 |
| Test tiếng Anh | 780 | 0.1442 | 0.1462 | +0.0019 [−0.0033, +0.0076] | 0.50 | 0.2282 → 0.2282 |
| Test ảnh tiếng Việt | 735 | 0.3994 | 0.3981 | −0.0013 [−0.0059, +0.0032] | 0.57 | 0.5810 → 0.5823 |

Không phép so nào có khác biệt có ý nghĩa, và CI95 đều chứa 0. Trên test tiếng Việt, mức 0.25 có thể kém mức 0 tối đa khoảng 0.012 NDCG@10. Với câu hỏi về màu và ngoại hình trên test tiếng Việt, NDCG@10 gần như không đổi (0.2051 → 0.2004 và 0.1278 → 0.1294). Dữ liệu thử có ô màu ở 77% tin nên chưa đo được trường hợp người bán không ghi màu. [Kết quả](../../rag/artifacts/evaluation/web_coefficients_v1_posthoc_image/summary.md) · [Script](../../tools/web_coefficients/search/posthoc_image_weight.py).

### Khi tin đăng không ghi màu

Phân tích bổ sung thứ hai xóa ô màu và mọi từ chỉ màu trong tiêu đề, mô tả của mọi tin. Trước khi xóa có 2.607/3.000 tin tiếng Việt và 7.860/8.856 tin tiếng Anh mang màu, sau khi xóa còn 0. Vector chữ của tin được mã hóa lại; ảnh, câu hỏi và các hệ số khác giữ nguyên. Với câu hỏi có yêu cầu màu, mỗi bài trong top 10 được chấm theo màu của tin gốc. Tỷ lệ đúng màu là bài đúng màu chia cho bài đúng màu cộng bài sai màu; bài gốc không ghi màu không được chấm. CI95 bootstrap cặp, p hoán vị dấu hai phía, chưa hiệu chỉnh.

| Tập | Số câu hỏi màu | Còn màu, mức 0 | Xóa màu, mức 0 | Mức 0.25 | Chênh lệch 0.25 [CI95] | Mức 0.5 | Chênh lệch 0.5 [CI95] |
|---|---:|---:|---:|---:|---|---:|---|
| Validation tiếng Việt | 88 | 0.999 | 0.371 | 0.387 | +0.016 [+0.001, +0.031], p 0.039 | 0.396 | +0.025 [+0.000, +0.050], p 0.047 |
| Test tiếng Việt | 232 | 0.986 | 0.321 | 0.349 | +0.028 [+0.018, +0.039], p < 0.001 | 0.371 | +0.050 [+0.036, +0.065], p < 0.001 |
| Test tiếng Anh | 136 | 0.989 | 0.361 | 0.385 | +0.023 [+0.012, +0.036], p < 0.001 | 0.399 | +0.038 [+0.022, +0.055], p < 0.001 |
| Test ảnh tiếng Việt | 226 | 0.991 | 0.443 | 0.456 | +0.013 [+0.006, +0.020], p < 0.001 | 0.462 | +0.019 [+0.009, +0.029], p < 0.001 |

Trên test tiếng Việt, số bài đúng màu trung bình trong top 10 là 9.36 khi tin còn màu, 2.56 khi xóa màu ở mức 0, 2.78 ở mức 0.25 và 2.95 ở mức 0.5. NDCG@10 theo sản phẩm đích không khác mức 0 có ý nghĩa trên tất cả và trên câu hỏi màu (test tiếng Việt, câu hỏi màu: 0.0627 → 0.0620 ở mức 0.25). Riêng câu hỏi ngoại hình trên test tiếng Việt, mức 0.5 tăng NDCG@10 từ 0.0199 lên 0.0336 (p 0.014, chưa hiệu chỉnh).

Kết luận: khi người bán không ghi màu, kênh ảnh theo chữ đưa thêm bài đúng màu lên top 10 một cách có ý nghĩa, nhưng mức tăng nhỏ so với khi có ô màu. Trọng số lớn hơn cho tác dụng lớn hơn, nhưng mức 0.5 chưa được kiểm trên toàn bộ chỉ số chính. Dữ liệu Amazon chỉ có ảnh sản phẩm mới, mỗi tin một ảnh, nên chưa đo được vết trầy, vỡ màn hay lợi ích của 4 ảnh. [Kết quả NDCG](../../rag/artifacts/evaluation/web_coefficients_v1_posthoc_no_colour/summary.md) · [Tỷ lệ đúng màu](../../rag/artifacts/evaluation/web_coefficients_v1_posthoc_no_colour/colour_match.md) · [Script xóa màu](../../tools/web_coefficients/search/posthoc_no_colour.py) · [Script chấm màu](../../tools/web_coefficients/search/posthoc_no_colour_match.py).

### Khi tin thiếu màu theo tỷ lệ thật của Chợ Tốt

Phép thử trên xóa màu ở mọi tin, khắc nghiệt hơn thực tế. Đếm trên dữ liệu Chợ Tốt đã cào cho mô hình giá (12.033 tin điện thoại, 9.387 laptop, 2.745 tai nghe), tỷ lệ tin không ghi màu ở đâu cả là: điện thoại 10,7% (form Chợ Tốt có ô chọn màu), laptop 73,6% và tai nghe 27,5% (form không có ô màu). Phép thử này xóa màu ở từng tin với đúng xác suất đó theo loại hàng. Tin nào bị xóa được cố định bằng hash của seed và mã tin.

Luật chọn được ghi trước khi chạy: chọn trên validation tiếng Việt theo NDCG@10 trong các mức 0; 0.25; 0.5; 1. Chỉ thay mức 0.25 đang dùng khi mức tốt nhất hơn 0.25 với CI95 cặp nằm trên 0. Tập test chạy một lần sau khi đã chọn.

| Tập | Số câu | NDCG@10 mức 0 | 0.25 | 0.5 | 1 | 0.5 − 0.25 [CI95] | 1 − 0.25 [CI95] |
|---|---:|---:|---:|---:|---:|---|---|
| Validation tiếng Việt | 300 | 0.2048 | 0.2046 | 0.2070 | 0.2023 | +0.0024 [−0.0037, +0.0095], p 0.487 | −0.0023 [−0.0153, +0.0108], p 0.733 |
| Test tiếng Việt | 780 | 0.2094 | 0.2050 | 0.2015 | 0.1939 | −0.0035 [−0.0091, +0.0021], p 0.221 | −0.0111 [−0.0191, −0.0034], p 0.005 |
| Test tiếng Anh | 780 | 0.1350 | 0.1351 | 0.1351 | 0.1341 | +0.0001 [−0.0037, +0.0040], p 0.966 | −0.0009 [−0.0070, +0.0054], p 0.773 |
| Test ảnh tiếng Việt | 735 | 0.3656 | 0.3651 | 0.3629 | 0.3590 | −0.0022 [−0.0063, +0.0017], p 0.272 | −0.0062 [−0.0122, −0.0002], p 0.041 |

Trên validation, mức 0.5 cao nhất nhưng không hơn 0.25 có ý nghĩa, nên theo luật **giữ 0.25**. Trên test, 0.25 không khác mức 0 có ý nghĩa ở tập nào (tiếng Việt −0.0044 [−0.0109, +0.0022], p 0.191). Mức 1 kém 0.25 có ý nghĩa trên test tiếng Việt và test ảnh. Tỷ lệ bài đúng màu trong top 10 của câu hỏi màu ở mức 0.25 là 0.928 trên test tiếng Việt (mức 0: 0.927), vì phần lớn tin vẫn còn màu.

Kết luận: với tỷ lệ thiếu màu thực tế, 0.25 không làm kém kết quả chung so với 0 và không thua mức nào trên validation. Mức 1 thì quá lớn. Hệ số giữ 0.25. [Kết quả](../../rag/artifacts/evaluation/web_coefficients_v1_posthoc_colour_realistic/summary.md) · [Script](../../tools/web_coefficients/search/posthoc_colour_realistic.py).

## 9. Hạn chế

- Tin đăng và câu hỏi tiếng Việt là bản dịch tổng hợp. Claude dịch tay 3 tin vì Codex dịch lệch số. Giá Amazon giữ đơn vị gốc, trong khi web so ngân sách theo VND. [Ba tin sửa tay](../../tools/web_coefficients/search/manual_listings.json) · [Báo cáo tìm kiếm](../../rag/artifacts/evaluation/web_coefficients_v1/search/summary.md).
- Ảnh người mua được mô phỏng bằng ảnh phụ của chính sản phẩm. Mỗi tin trong thực nghiệm chỉ có một ảnh chính trong chỉ mục. Web có thể giữ nhiều ảnh hơn. Các chỉ số chính chỉ có một đích cho mỗi câu hỏi hoặc người dùng. [Báo cáo tìm kiếm](../../rag/artifacts/evaluation/web_coefficients_v1/search/summary.md).
- Thí nghiệm dùng đầu ra Codex cho prompt đọc câu hỏi. Cách triển khai web có thể dùng nhà cung cấp khác hoặc bộ phân tích luật. Danh mục tiếng Anh và tiếng Việt khác kích thước. Nhãn nhóm và thông số nguồn cũng có sai lệch. [Protocol](../../config/experiments/web_coefficients_v1.json) · [Báo cáo tìm kiếm](../../rag/artifacts/evaluation/web_coefficients_v1/search/summary.md).
- RetailRocket chỉ có 202 người dùng test. Bước lọc loại 25 người validation và 39 người test vì đích nằm ngoài tập ứng viên. Tập này có vector chữ và thiếu ảnh. Tương tác lặp được giữ, còn web gộp theo tương tác mạnh nhất của mỗi bài. [Log RetailRocket](../../tools/web_coefficients/logs/retailrocket.final.txt) · [Báo cáo gợi ý](../../rag/artifacts/evaluation/web_coefficients_v1/recommend/summary.md).
- Cả hai tập gợi ý thiếu log tìm kiếm để đo `search_weight` và `search_limit`. RetailRocket thiếu `LIKE`. Amazon chỉ đại diện lượt xem qua đánh giá. [Báo cáo gợi ý](../../rag/artifacts/evaluation/web_coefficients_v1/recommend/summary.md).
- Giá được đối chiếu với giá rao. Nhóm rất ít tin có CI95 kém ổn định. Hồ sơ xuất mô hình giá đã xem kết quả test trước khi chọn mô hình web, còn cổng được chọn trên validation. [Báo cáo giá](../../rag/artifacts/evaluation/web_coefficients_v1/price/summary.md).
