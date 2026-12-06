# Đánh giá thực nghiệm phần web (đo ngày 05/12/2026)

Tài liệu này ghi các phép đo **chạy trên chính hệ thống web** (kho demo 125 bài: 53 điện thoại, 48 laptop, 24 tai nghe). Kết quả gốc nằm ở `webapp/docs/ket_qua/`. Các thí nghiệm nghiên cứu trên dữ liệu Amazon (C1, C2) nằm ở phần báo cáo riêng và được tóm tắt trong `docs/hinh/README.md`.

**Lưu ý chung:** kho demo là dữ liệu giả lập, người dùng trong các thí nghiệm mô phỏng là người dùng giả lập. Kết quả cho thấy cơ chế hoạt động, không phải chất lượng với người dùng thật.

## 1. Kiểm thử hệ thống từ đầu đến cuối

- **Cách đo:** `webapp/scripts/e2e_check.py` đăng nhập bằng tài khoản demo, gọi API của backend như trình duyệt, kiểm 10 kịch bản.
- **Kết quả:** 10/10 đạt (`ket_qua_he_thong.json`): tìm theo màu, theo RAM và giá; từ chối hàng sàn không bán; nhớ điều kiện giữa hai lượt; chào hỏi không tìm bài; trả lời câu hỏi hướng dẫn kèm nguồn; người khác mở hội thoại nhận 404; thả tim; bảng tin có bài gợi ý; gợi ý giá.
- **Thời gian (25 lần tìm `/ai/search` qua backend, hai lần đo cùng ngày):**

| Lần | Trung vị | p95 | Lớn nhất |
|---|---|---|---|
| 1 | 0,173 giây | 0,244 giây | 0,271 giây |
| 2 | 0,251 giây | 0,390 giây | 0,453 giây |

Gợi ý giá: trung vị 0,031 đến 0,047 giây. Chênh giữa hai lần do máy đang chạy việc khác; lần đo đầu tiên của nhóm ngày 04/12 là 0,094 giây (kho 93 bài). Lập chỉ mục lại 125 bài: 4 đến 31 giây (phụ thuộc mô hình đã nạp sẵn chưa).

- **Thời gian trợ lý chat đầy đủ** (18 yêu cầu, gồm gọi mô hình ngôn ngữ hai lần: hiểu câu và viết câu trả lời): trung vị 2,29 giây, p95 6,18 giây, lớn nhất 6,22 giây. 15 yêu cầu đi theo đường tìm hàng với mô hình ngôn ngữ, 3 yêu cầu là câu hướng dẫn. Phụ thuộc mạng và nhà cung cấp mô hình.
- **Kiểm thử đơn vị:** dịch vụ AI 157 bài đạt (`python -m unittest discover -s tests` trong `webapp/ai-service`); máy chủ nghiệp vụ Java 244 bài đạt, 0 lỗi (`./mvnw -o test`, 2 phút 21 giây, đo ngày 06/12/2026).

## 2. Danh mục mẫu máy: phủ bao nhiêu

- **Cách đo:** `webapp/scripts/measure_catalog_coverage.py` (chạy trong container AI) đếm bài khớp một mẫu trong danh mục và số bài có giá trị thông số trước và sau khi dùng danh mục.
- **Danh mục:** 189 mẫu (107 điện thoại, 38 laptop, 44 tai nghe).

| Ngành | Bài khớp | Tỷ lệ |
|---|---|---|
| Điện thoại | 25 / 53 | 47% |
| Laptop | 17 / 48 | 35% |
| Tai nghe | 0 / 24 | 0% |
| Tất cả | 42 / 125 | 34% |

| Thông số | Số bài có giá trị trước | Sau |
|---|---|---|
| Loại màn hình | 0 | 30 |
| Tần số quét | 0 | 30 |
| Dung lượng pin điện thoại | 5 | 25 |
| Công suất sạc | 0 | 18 |
| Camera chính | 0 | 23 |
| Dung lượng pin laptop (Wh) | 0 | 11 |
| Cân nặng laptop | 0 | 7 |

**Hạn chế:** tai nghe trong kho demo là mẫu chưa có trong danh mục; nguồn danh mục là Wikipedia và trang cửa hàng, chưa đối chiếu hết với trang hãng.

## 3. Hệ gợi ý: mô phỏng người dùng giả lập

- **Mục tiêu:** kiểm hai cơ chế của hệ gợi ý trên web: giảm dần trọng số hành vi cũ (`history_half_life` = 20) và đa dạng hóa MMR (`diversity` = 0,7).
- **Cách đo:** `webapp/scripts/simulate_recommendation.py` (chạy trong container AI trên bản sao kho, không đụng kho thật). Mỗi "khẩu vị" là một ngành cộng một dải giá (chia ba) trong ngành; có 6 khẩu vị, mỗi khẩu vị 16 đến 18 bài.
- **Hai kịch bản**, mỗi kịch bản 5 hạt ngẫu nhiên × 60 người = 300 người:
  - *Ổn định:* 9 hành vi cùng một khẩu vị (xem, thích, lưu) và 1 hành vi nhiễu; cần tìm 4 bài khác của khẩu vị đó.
  - *Đổi sở thích:* 12 hành vi của khẩu vị A (khác ngành), rồi 5 hành vi của khẩu vị B; cần tìm 4 bài khác của B.
- **Chỉ số:** Hit@10 (có ít nhất một bài đúng trong 10 bài gợi ý), Recall@10, độ đa dạng trong danh sách (ILD@10 = 1 trừ độ giống trung bình giữa các cặp), số hãng khác nhau trong 10 bài. Khoảng tin cậy 95% bằng bootstrap; so sánh cặp trên cùng người dùng.

| Phương pháp | Hit@10 ổn định | Hit@10 đổi sở thích |
|---|---|---|
| Ngẫu nhiên | 0,297 | 0,353 |
| Phổ biến | 0,303 | 0,307 |
| Không giảm dần, không đa dạng | 0,943 | 0,400 |
| Giảm dần | 0,940 | 0,467 |
| Đa dạng hóa | 0,947 | 0,393 |
| **Bản trên web (giảm dần + đa dạng)** | 0,943 | **0,470** |

- **Giảm dần theo thời gian:** khi sở thích đổi, Hit@10 tăng +0,067 (khoảng tin cậy 95% [+0,037; +0,097]), có ý nghĩa. Khi sở thích ổn định thì không đổi (−0,003, [−0,010; 0]), nghĩa là không làm hại.
- **Đa dạng hóa:** độ đa dạng tăng rất ít (ILD +0,006 ổn định, +0,003 đổi sở thích; số hãng +0,16 và +0,06) và **không làm giảm** Hit@10. Tác dụng nhỏ vì danh sách đã mỗi mẫu máy một bài.
- **So với phổ biến:** bản trên web hơn +0,64 (ổn định) và +0,163 (đổi sở thích) Hit@10, cả hai có ý nghĩa.

**Hạn chế quan trọng:** "khẩu vị" được định nghĩa bằng ngành và dải giá, trùng với hai đặc trưng mà bộ gợi ý có dùng (loại hàng, giá), nên kết quả ổn định 0,94 **thiên về có lợi** cho bộ gợi ý. Con số đáng tin hơn là *chênh lệch giữa các cấu hình* (giảm dần có hay không) vì mọi cấu hình cùng chịu thiên lệch này. Thí nghiệm này không thay cho đo với người dùng thật. Trên dữ liệu Amazon (nghiên cứu riêng), hồ sơ nội dung chưa hơn phương pháp phổ biến, vì dữ liệu rất thưa.

## 4. Hiểu câu hỏi bằng mô hình ngôn ngữ

20 câu hỏi do mô hình viết, mỗi câu 15 ô kiểm (300 ô): luật viết tay đúng 288/300, mô hình ngôn ngữ đọc trước đúng 297/300. Bộ câu hỏi và kết quả ở `.cache/llm_understanding/` (không nằm trong kho). **Không độc lập** với mô hình đã viết câu hỏi; chưa có bộ câu hỏi người thật gán nhãn.

## 5. Chạy lại

```
# kiểm thử hệ thống (cần Docker và frontend đang chạy, tài khoản demo)
python -X utf8 webapp/scripts/e2e_check.py
# mô phỏng gợi ý và độ phủ danh mục (chạy trong container AI)
MSYS_NO_PATHCONV=1 docker exec -i backend-ai-service-1 python - < webapp/scripts/simulate_recommendation.py
docker exec -i backend-ai-service-1 python - < webapp/scripts/measure_catalog_coverage.py
# vẽ lại biểu đồ
python -X utf8 docs/hinh/ve_hinh_thuc_nghiem.py
```

## 6. Kiểm tra câu trả lời của trợ lý (đo ngày 05/12/2026)

- **Mục tiêu:** trong phần sinh của RAG, bao nhiêu câu trả lời do mô hình viết vượt qua bước kiểm tra (chỉ nhắc bài đang hiển thị, không có đường dẫn) và bao nhiêu phải quay về câu mẫu.
- **Cách đo:** `webapp/scripts/measure_answer_validation.py` gửi 40 câu hỏi qua backend như trình duyệt (36 câu tìm hàng gồm điện thoại, laptop, tai nghe; một số câu cố ý khó hoặc ngoài phạm vi; 2 câu hướng dẫn; 1 lời chào), mỗi câu một phiên mới. Kết quả gốc: `kiem_tra_cau_tra_loi.json`.
- **Kết quả:**

| Chỉ số | Giá trị |
|---|---|
| Câu trả lời HTTP 200 | 40/40 |
| Câu có kết quả tìm được | 33 |
| Trong đó câu trả lời do mô hình viết và qua kiểm tra | **33/33** (không cảnh báo, không đường dẫn) |
| Quay về câu mẫu khi có kết quả | **0** |
| Câu mẫu vì không tìm được bài (hàng ngoài phạm vi: ốp lưng, bàn phím cơ, xe máy) | 3 (đúng thiết kế) |
| Câu hướng dẫn trả lời từ tài liệu | 3 |
| Lời chào | 1 |
| Số câu được mô hình ngôn ngữ đọc hiểu | 36 |

- **Hạn chế:** bước kiểm tra chỉ chặn bài không hiển thị và đường dẫn; **không** đo câu chữ có đúng nghĩa với thông số hay không (cần chấm tay hoặc mô hình chấm thứ hai, chưa làm). Bộ 40 câu do nhóm viết, không độc lập. Thời gian mỗi câu trong tệp (trung vị 5,07 giây) gồm cả thời gian chờ giới hạn 10 câu mỗi phút, nên số đáng tin về độ trễ là phép đo ở mục 1 (trung vị 2,29 giây).
