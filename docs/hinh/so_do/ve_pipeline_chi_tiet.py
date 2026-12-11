# -*- coding: utf-8 -*-
"""Vẽ lại 5 sơ đồ pipeline chi tiết theo mẫu "Pipeline tổng thể" (làn ngang, thẻ có vạch màu, mũi tên gấp khúc).

Chạy:  python -X utf8 docs/hinh/so_do/ve_pipeline_chi_tiet.py
Ra: 1_lap_chi_muc, 2_tro_ly, 3_canh_bao, 4_goi_y_bai, 5_goi_y_gia (.svg và .png), đè lên bản cũ.
Bộ vẽ dùng chung nằm ở ve_engine.py.
"""
from ve_engine import *

# ===================================================================== 1. Lập chỉ mục
d = Diagram("1_lap_chi_muc", 1300, "Pipeline lập chỉ mục bài đăng",
            "TechSwap AI Service · từ lúc người bán đăng bài đến lúc trợ lý tìm thấy bài",
            [("Nét đứt = chỉ xảy ra khi cần", SLATE, True)])
d.lane("ĐĂNG BÀI", BLUE, [
    [("a1", "Người bán đăng hoặc sửa bài", "ví dụ “iPhone 13 128GB màu hồng” kèm 3 ảnh"),
     ("a2", "Lưu vào PostgreSQL", "bài hiện ngay trên sàn, không chờ AI"),
     ("a3", "Chạy nền: gửi sang dịch vụ AI", "sau khi lưu xong; hàng đợi 1.000 bài")]])
d.lane("LẬP CHỈ MỤC", TEAL, [
    [("b1", "Ghép đoạn chữ", "tiêu đề, hãng, mẫu, dòng thông số, mô tả, ngành"),
     ("b2", "MiniLM", "vector chữ: mỗi bài 1 vector 384 số"),
     ("b3", "Ảnh của bài", "tối đa 4 ảnh; bài không có ảnh thì không có vector ảnh"),
     ("b4", "CLIP", "vector ảnh: mỗi ảnh 1 vector 512 số")]])
d.lane("KHO", SLATE, [
    [("c1", "Kho nội bộ của dịch vụ AI (SQLite)", "bài và thông số · vector chữ · vector ảnh · phiên bản chỉ mục"),
     ("c2", "Bài ẩn, đã bán, nhóm kín, tác giả bị khóa", "bị xóa khỏi chỉ mục; quản trị viên có thể lập lại toàn bộ", True)]])
for a, b in (("a1", "a2"), ("a2", "a3")):
    d.link(a, b, BLUE)
d.link("a3", "b1", BLUE, label="gửi bài sang AI")
d.link("a3", "b3", BLUE)
d.link("b1", "b2", TEAL)
d.link("b3", "b4", TEAL)
d.link("b2", "c1", TEAL, label="lưu vector")
d.link("b4", "c1", TEAL)
d.link("c2", "c1", SLATE, dashed=True)
d.render()

# ===================================================================== 2. Trợ lý
d = Diagram("2_tro_ly", 1560, "Pipeline trợ lý mua sắm: câu hỏi → bài phù hợp → câu trả lời",
            "TechSwap AI Service · RAG nâng cao: một lượt tìm, một lượt viết câu trả lời",
            [("Nét đứt = dự phòng", SLATE, True)])
d.lane("HIỂU CÂU HỎI", BLUE, [
    [("a1", "Người mua gõ câu hỏi", "chữ, có thể kèm ảnh; ví dụ “điện thoại màn hình đẹp dưới 10 triệu”"),
     ("a2", "Mô hình ngôn ngữ đọc trước", "trả JSON: loại hàng, hãng, màu, giá, thông số, nhu cầu, ý định, cụm chữ tìm"),
     ("a3", "Mã kiểm lại từng trường", "hãng và màu phải có trong câu; số trong giới hạn; nhu cầu phải có trong danh sách")],
    [("a4", "Luật dự phòng", "khi mô hình lỗi, quá giờ hoặc hết hạn mức thì luật tách điều kiện thay thế", True),
     ("a5", "Định tuyến", "chào hỏi, câu hỏi hướng dẫn (đọc tài liệu) hay tìm hàng"),
     ("a6", "Nhu cầu thành điều kiện", "58 nhu cầu, ví dụ “pin trâu” thành pin từ 5.000 mAh; giữ đúng loại hàng")]])
d.lane("TÌM · 4 KÊNH", TEAL, [
    [("b1", "BM25", "khớp từ khóa, có cả dòng thông số; trọng số 1"),
     ("b2", "Vector chữ", "MiniLM hiểu nghĩa; trọng số 1"),
     ("b3", "Vector ảnh", "CLIP đổi câu chữ để tìm ảnh; trọng số 0,5"),
     ("b4", "Ảnh người mua gửi", "CLIP; chỉ có khi người mua gửi ảnh; trọng số 1", True)]])
d.lane("GỘP, KIỂM", BROWN, [
    [("c1", "Gộp thứ hạng (RRF)", "cộng điểm theo hạng của từng kênh, kênh quan trọng hơn nhân nặng hơn"),
     ("c2", "Chấm điều kiện (C1)", "thưởng khi thỏa, phạt nhẹ khi chưa rõ, phạt nặng khi vi phạm; loại hàng giữ cứng"),
     ("c3", "Danh mục mẫu máy", "189 mẫu; bài thiếu thông số thì lấy từ mẫu, có đánh dấu nguồn")]])
d.lane("TRẢ LỜI", DARK, [
    [("d1", "10 bài kèm bằng chứng", "nhãn từng điều kiện: thỏa, chưa rõ, vi phạm; cảnh báo thông số"),
     ("d2", "Mô hình ngôn ngữ viết câu trả lời", "chỉ nhận các bài đã chọn"),
     ("d3", "Kiểm câu trả lời", "chỉ nhắc bài đang hiện, không đường dẫn; không đạt thì dùng câu mẫu"),
     ("d4", "Khung chat", "thẻ bài và câu trả lời")]])
d.link("a1", "a2", BLUE)
d.link("a2", "a3", BLUE)
d.link("a4", "a5", SLATE, dashed=True)
d.link("a3", "a5", BLUE)
d.link("a5", "a6", BLUE)
for t in ("b1", "b2", "b3", "b4"):
    d.link("a6", t, TEAL)
for t in ("b1", "b2", "b3", "b4"):
    d.link(t, "c1", TEAL)
d.link("c1", "c2", BROWN)
d.link("c3", "c2", SLATE)
d.link("c2", "d1", BROWN)
d.link("d1", "d2", DARK)
d.link("d2", "d3", DARK)
d.link("d3", "d4", DARK)
d.render()

# ===================================================================== 3. Cảnh báo
d = Diagram("3_canh_bao", 1300, "Pipeline cảnh báo thông số nghi vấn",
            "Luật viết tay, không phải mô hình AI · không đổi thứ hạng, không ẩn bài")
d.lane("ĐẦU VÀO", BLUE, [
    [("a1", "Một bài trong kết quả của trợ lý", "hoặc tin đang soạn trong form đăng bài"),
     ("a2", "Đọc số ghi trong tiêu đề và tên mẫu máy", "tiêu đề ghi nhiều lựa chọn thì bỏ qua phần đối chiếu này")]])
d.lane("KIỂM TRA", BROWN, [
    [("b1", "Ngoài khoảng thường gặp?", "RAM, bộ nhớ, màn hình, pin"),
     ("b2", "Khác ô đã nhập?", "tiêu đề ghi 128GB nhưng ô bộ nhớ ghi 64GB"),
     ("b3", "Giá lạ?", "quá thấp, hoặc khác giá ghi trong tiêu đề; máy “mới” mà pin dưới 95%")]])
d.lane("ĐẦU RA", DARK, [
    [("c1", "Hiện dòng “cần kiểm tra lại” trên thẻ bài", "chỉ nhắc người xem; người bán vẫn đăng được, bài vẫn hiện")]])
d.link("a1", "a2", BLUE)
for t in ("b1", "b2", "b3"):
    d.link("a2", t, BROWN)
    d.link(t, "c1", DARK)
d.render()

# ===================================================================== 4. Gợi ý bài
d = Diagram("4_goi_y_bai", 1300, "Pipeline gợi ý bài theo sở thích lâu dài",
            "TechSwap AI Service · recommend/ · không cần người dùng gõ câu hỏi")
d.lane("TÍN HIỆU", BLUE, [
    [("a1", "Hành vi của người dùng", "xem, thích, lưu, nhắn người bán, và 5 lần tìm gần nhất"),
     ("a2", "Gán trọng số", "xem 1 · thích 2 · lưu 3 · nhắn 4; hành vi càng mạnh càng nặng"),
     ("a3", "Giảm dần theo thời gian", "cứ 20 sự kiện mới hơn thì trọng số cũ giảm một nửa")]])
d.lane("HỒ SƠ", PURPLE, [
    [("b1", "Hồ sơ sở thích", "tổng có trọng số vector chữ và ảnh của các bài đã quan tâm"),
     ("b2", "Chấm điểm bài chưa xem", "độ giống hồ sơ, cộng điểm nhỏ khi cùng loại hàng, gần cấu hình và giá, khớp lần tìm; bỏ bài đã xem và bài của chính mình")]])
d.lane("HIỂN THỊ", DARK, [
    [("c1", "Đa dạng hóa", "bài quá giống bài đã chọn bị đẩy xuống"),
     ("c2", "Mỗi mẫu máy một bài trước", "kèm lý do gợi ý"),
     ("c3", "Khung “Gợi ý cho bạn”", "mỗi 10 bài: 4 theo thời gian, 6 gợi ý; chưa có lịch sử thì hiện bài mới nhất")]])
d.link("a1", "a2", BLUE)
d.link("a2", "a3", BLUE)
d.link("a3", "b1", BLUE)
d.link("b1", "b2", PURPLE)
d.link("b2", "c1", PURPLE)
d.link("c1", "c2", DARK)
d.link("c2", "c3", DARK)
d.render()

# ===================================================================== 5. Gợi ý giá
d = Diagram("5_goi_y_gia", 1300, "Pipeline gợi ý giá rao bán",
            "TechSwap AI Service · listing/ · làm trước ở ngoài web, phục vụ khi người bán bấm “Gợi ý giá”")
d.lane("LÀM TRƯỚC", BROWN, [
    [("a1", "Tin rao thu thập được", "giá rao, không phải giá bán được"),
     ("a2", "Lọc rác, xóa chữ ghi giá, tách đặc trưng", "hãng, dòng máy, CPU, RAM, ổ cứng, tình trạng; phải xóa giá trong chữ để mô hình không “chép đáp án”")],
    [("a3", "Chia 70 / 15 / 15", "chọn cách tốt nhất trên tập validation; tập test chỉ đọc một lần"),
     ("a4", "Xuất mô hình từng ngành", "laptop, tai nghe: CatBoost; điện thoại: trung vị các máy tương tự")]])
d.lane("PHỤC VỤ TRÊN WEB", PINK, [
    [("b1", "Người bán điền form, bấm “Gợi ý giá”", "laptop: hãng, CPU, RAM, ổ cứng, tình trạng"),
     ("b2", "Tách đặc trưng giống hệt lúc huấn luyện", ""),
     ("b3", "Đủ thông tin để đoán không?", "không nhận ra dòng máy hoặc thiếu phần lớn thông số thì không đưa số, chỉ báo cần điền gì", True)],
    [("b4", "CatBoost", "laptop và tai nghe"),
     ("b5", "Trung vị máy tương tự", "điện thoại")],
    [("b6", "Giá, khoảng giá, sai số đã đo, số tin cùng dòng", "chỉ để tham khảo; người bán tự quyết giá")]])
d.link("a1", "a2", BROWN)
d.link("a2", "a3", BROWN)
d.link("a3", "a4", BROWN)
d.link("a4", "b1", SLATE, dashed=True, label="mô hình đã xuất dùng khi phục vụ")
d.link("b1", "b2", PINK)
d.link("b2", "b3", PINK)
d.link("b3", "b4", PINK)
d.link("b3", "b5", PINK)
d.link("b4", "b6", PINK)
d.link("b5", "b6", PINK)
d.render()
