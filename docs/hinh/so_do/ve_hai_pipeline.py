# -*- coding: utf-8 -*-
"""Hai pipeline AI theo luồng tương tác: từ thao tác của người dùng đến các thành phần AI rồi đến kết quả hiển thị.

  6a_pipeline_chatbox : xem ve_chatbox_theo_luong.py
  6b_pipeline_goi_y   : gợi ý bài cho người mua và gợi ý giá cho người bán

Quy ước tên: tiêu đề thẻ là tên kỹ thuật của thành phần (như trong mã dịch vụ AI); nhãn trên mũi tên và dòng "→" là
kiểu dữ liệu mà thành phần trả về. Không ghi tên tệp, đường dẫn API hay chi tiết tuần tự.

Chạy:  python -X utf8 docs/hinh/so_do/ve_hai_pipeline.py     (cần Chrome hoặc Edge để chụp PNG)
Bộ vẽ dùng chung nằm ở ve_engine.py.
"""
from ve_engine import *

# 6a (chatbox) được vẽ riêng bằng ve_chatbox_theo_luong.py theo bố cục của nhóm

# ===================================================================== 6b. Gợi ý
d = Diagram("6b_pipeline_goi_y", 1900, "Pipeline gợi ý: gợi ý bài cho người mua và gợi ý giá cho người bán",
            "posts và post_vectors do pipeline lập chỉ mục ghi (xem pipeline chatbox) · gợi ý giá dùng mô hình đã xuất, không qua Store",
            store="Store (SQLite)")
d.lane("NGƯỜI MUA", BLUE, [
    [("t1", "Xem, thích, lưu, nhắn người bán", "event: VIEW, LIKE, SAVE, MESSAGE"),
     ("t2", "Tìm kiếm bằng trợ lý hoặc trang tìm", "constraints của 5 lần tìm gần nhất")]])
d.lane("HỒ SƠ SỞ THÍCH", PURPLE, [
    [("p1", "Event weighting", "VIEW 1, LIKE 2, SAVE 3, MESSAGE 4"),
     ("p2", "Time decay", "trọng số giảm một nửa sau 20 sự kiện mới hơn"),
     ("p3", "Interest profile", "vector sở thích từ content vector (MiniLM + CLIP), loại hàng, cấu hình, giá, tìm kiếm")]])
d.lane("CHẤM ĐIỂM", BROWN, [
    [("s1", "Candidate filter", "bỏ bài đã xem và bài của chính mình; chưa có lịch sử thì lấy bài mới nhất"),
     ("s2", "ContentRecommender", "điểm = độ giống hồ sơ + điểm phụ loại hàng, cấu hình, giá, tìm kiếm"),
     ("s3", "MMR diversity", "bài quá giống bài đã chọn bị đẩy xuống"),
     ("s4", "One per product", "mỗi mẫu máy một bài trước")]])
d.lane("HIỂN THỊ", DARK, [
    [("o1", "Khung “Gợi ý cho bạn”", "→ list[(post_id, score, reason)]; reason: similar, category, search, specs, newest")]])
d.lane("NGƯỜI BÁN", PINK, [
    [("b1", "Điền form đăng bài, bấm “Gợi ý giá”", "PricePayload: categorySlug, title, brand, model, condition, specs")]])
d.lane("ƯỚC LƯỢNG GIÁ", TEAL, [
    [("e1", "Feature extraction", "→ row: đặc trưng giống lúc huấn luyện"),
     ("e2", "Sufficiency check", "đủ thông tin để đoán không?"),
     ("e3", "Price model", "CatBoostRegressor (laptop, tai nghe) hoặc trung vị tin cùng dòng (điện thoại); nạp từ mô hình đã xuất")]])
d.lane("HIỂN THỊ", DARK, [
    [("o2", "Báo thiếu thông tin", "enough = false, missingSpecs: list[str]", True),
     ("o3", "Ô gợi ý giá trên form", "→ PriceEstimate: price, low, high, medianError, similarCount; chỉ để tham khảo")]])
d.link("t1", "p1", BLUE, label="event")
d.link("t2", "p3", BLUE)
d.link("p1", "p2", PURPLE)
d.link("p2", "p3", PURPLE)
d.link("p3", "s1", PURPLE, label="profile")
d.link("s1", "s2", BROWN)
d.link("s2", "s3", BROWN)
d.link("s3", "s4", BROWN)
d.link("s4", "o1", BROWN)
d.link("b1", "e1", PINK)
d.link("e1", "e2", TEAL)
d.link("e2", "e3", TEAL)
d.link("e2", "o2", TEAL, dashed=True, label="enough = false")
d.link("e3", "o3", TEAL)
d.db("t1", "ghi events", "write", -22)
d.db("t2", "ghi searches", "write", 24)
d.db("p1", "đọc events, searches", "read")
d.db("s1", "đọc posts, post_vectors", "read")
d.render()
