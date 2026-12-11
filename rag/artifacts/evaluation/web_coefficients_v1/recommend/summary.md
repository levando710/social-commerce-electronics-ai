# Thực nghiệm hệ số gợi ý bài

## Bộ hệ số gộp được chọn

| Hệ số | Hiện tại | Chọn |
|---|---:|---:|
| `text_weight` | 0.5 | 0.75 |
| `view_weight` | 1.0 | 1.0 |
| `save_weight` | 3.0 | 1 |
| `like_weight` | 2.0 | 1.0 |
| `history_limit` | 50 | 50 |
| `message_weight` | 4.0 | 4 |
| `category_weight` | 0.3 | 0 |
| `spec_weight` | 0.4 | 0.2 |
| `search_weight` | 0.3 | 0.3 |
| `search_limit` | 5 | 5 |
| `history_half_life` | 20.0 | 10 |
| `diversity` | 0.7 | 0.5 |
| `doublings_apart` | 2 | 2 |

Lưới chọn `save_weight` bằng `view_weight`. Quy tắc trung điểm cho `like_weight`
cùng giá trị. Cả ba hệ số bằng 1, vi phạm thứ tự nghiêm ngặt `VIEW < LIKE < SAVE`.

## Validation

### RetailRocket (169 người dùng)

| Vòng | Hệ số | Giá trị chọn | NDCG@10 | HR@10 | Đa dạng |
|---:|---|---:|---:|---:|---:|
| — | Bộ hiện tại | — | 0.010742 | 0.017751 | 0.042970 |
| 1 | `save_weight` | 1 | 0.012715 | 0.023669 | 0.043774 |
| 1 | `message_weight` | 4 | 0.012715 | 0.023669 | 0.043774 |
| 1 | `history_half_life` | 10 | 0.015673 | 0.023669 | 0.044898 |
| 1 | `history_limit` | 50 | 0.015673 | 0.023669 | 0.044898 |
| 2 | `save_weight` | 1 | 0.015673 | 0.023669 | 0.044898 |
| 2 | `message_weight` | 4 | 0.015673 | 0.023669 | 0.044898 |
| 2 | `history_half_life` | 10 | 0.015673 | 0.023669 | 0.044898 |
| 2 | `history_limit` | 50 | 0.015673 | 0.023669 | 0.044898 |

### Amazon (985 người dùng)

| Vòng | Hệ số | Giá trị chọn | NDCG@10 | HR@10 | Đa dạng |
|---:|---|---:|---:|---:|---:|
| — | Bộ hiện tại | — | 0.020014 | 0.031472 | 0.191412 |
| 1 | `text_weight` | 0.75 | 0.022876 | 0.036548 | 0.205427 |
| 1 | `category_weight` | 0 | 0.023475 | 0.038579 | 0.209208 |
| 1 | `spec_weight` | 0.2 | 0.025225 | 0.040609 | 0.195175 |
| 1 | `doublings_apart` | 2 | 0.025225 | 0.040609 | 0.195175 |
| 1 | `diversity` | 0.5 | 0.025792 | 0.043655 | 0.200372 |
| 2 | `text_weight` | 0.75 | 0.025792 | 0.043655 | 0.200372 |
| 2 | `category_weight` | 0 | 0.025792 | 0.043655 | 0.200372 |
| 2 | `spec_weight` | 0.2 | 0.025792 | 0.043655 | 0.200372 |
| 2 | `doublings_apart` | 2 | 0.025792 | 0.043655 | 0.200372 |
| 2 | `diversity` | 0.5 | 0.025792 | 0.043655 | 0.200372 |

`tuning.json` lưu điểm cho từng giá trị trong lưới. Khi NDCG@10 và HR@10 bằng nhau, ưu tiên giá trị gần mặc định web hơn. Nếu khoảng cách cũng bằng nhau, giữ giá trị xuất hiện trước trong lưới.

## Test

| Tập | Bộ hệ số | NDCG@10 | HR@10 | Đa dạng |
|---|---|---:|---:|---:|
| Amazon (1,149) | Hiện tại | 0.016132 | 0.031332 | 0.195951 |
| Amazon (1,149) | Gộp | 0.022550 | 0.045257 | 0.203529 |
| RetailRocket (202) | Hiện tại | 0.004614 | 0.009901 | 0.052637 |
| RetailRocket (202) | Gộp | 0.003123 | 0.004950 | 0.054570 |

| Tập | Chỉ số | Gộp − hiện tại | Khoảng 95% | p thô | p Holm |
|---|---|---:|---|---:|---:|
| Amazon | NDCG@10 | 0.006419 | [0.002930, 0.010142] | 0.000350 | 0.000700 |
| Amazon | HR@10 | 0.013925 | [0.006092, 0.022628] | 0.001480 | — |
| Amazon | Đa dạng | 0.007577 | [0.005396, 0.009800] | 0.000010 | — |
| RetailRocket | NDCG@10 | -0.001490 | [-0.004471, 0.000000] | 1.000000 | 1.000000 |
| RetailRocket | HR@10 | -0.004950 | [-0.014851, 0.000000] | 1.000000 | — |
| RetailRocket | Đa dạng | 0.001933 | [-0.009903, 0.013372] | 0.751372 | — |

Khoảng 95% dùng bootstrap cặp 10,000 lần. Giá trị p hai phía dùng hoán vị dấu cặp 100,000 lần, seed `20261211`.
NDCG@10 là chỉ số dùng để xét áp dụng. HR@10 và độ đa dạng là chỉ số phụ.

Bước chuẩn bị RetailRocket loại 25 người dùng validation và 39 người dùng test do đích nằm ngoài tập ứng viên.

Kết luận theo protocol là giữ bộ hiện tại.

## Phạm vi kiểm tra và hạn chế

- `search_weight` và `search_limit` giữ nguyên vì cả hai tập thiếu lịch sử tìm kiếm.
- `view_weight` cố định ở 1. `like_weight` không có sự kiện tương ứng. Mọi điều chỉnh `like_weight` chỉ đến từ quy tắc trung điểm trong protocol.
- Amazon coi mọi lượt đánh giá trong benchmark là `VIEW` và chỉ giữ ba nhóm hàng. Giá gốc và dữ liệu sản phẩm rời rạc giới hạn phép đo độ giống thông số.
- `doublings_apart` áp dụng cho RAM, dung lượng và giá. Khoảng cách bậc chip `TIERS_APART` giữ ở 3 theo mã web, ngoài lưới của protocol.
- RetailRocket dùng mọi sự kiện trước cửa sổ, kể cả sự kiện lặp trên cùng item. Store của web gộp theo tương tác mạnh nhất của mỗi bài. Bộ dữ liệu dùng thuộc tính mới nhất và vector TF-IDF/SVD chỉ có kênh text, với `text_weight=1` ở cả hai bộ.
- Mỗi người dùng có một đích. Đa dạng là 1 trừ trung bình cosine giữa các bài có vector trong top 10 của chính bộ hệ số đó. Người dùng cần ít nhất hai bài có vector. Đổi `text_weight` trên Amazon cũng đổi biểu diễn dùng để đo cosine.
- Hòa điểm xếp hạng giữ thứ tự `newest_first` của web. Các post tĩnh thiếu thời gian cập nhật dùng ID làm khóa phụ.

## Thời gian chạy

- RetailRocket đối chiếu top 10 trùng 150/150 lượt người dùng–bộ hệ số trong 495.0 giây.
- Amazon đối chiếu top 10 trùng 200/200 lượt người dùng–bộ hệ số trong 169.5 giây.
- Validation RetailRocket mất 25.7 giây.
- Validation Amazon mất 64.6 giây.
- Test Amazon và tính thống kê mất 7.2 giây.
- Test RetailRocket và tính thống kê mất 4.1 giây.
- Tổng thời gian tiến trình lần này, tính cả chờ dữ liệu, 7454.4 giây.
