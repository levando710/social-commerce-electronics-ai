# Kịch bản thuyết trình toàn bộ đồ án (bản 4, đầy đủ)

Đề tài: **Nghiên cứu xây dựng nền tảng mạng xã hội thương mại cho đồ điện tử dựa trên công nghệ Multimodal RAG và hệ gợi ý.**
Người nói: Lê Văn Đô, một mình nói toàn bộ. Kịch bản bao phủ **cả ba chương của quyển báo cáo** (bài toán; mô hình đề xuất và thực nghiệm; hệ thống web) cùng bảo mật, tích hợp, Kaggle, demo và kết quả đo của hệ thống.

Cách dùng: mỗi slide có **[A]** (bản 45 phút, đủ mọi nội dung), **[B]** (bản 25 phút) và **[C]** (bản 12 phút) cho biết slide nằm trong bản nào. Mỗi slide có **Nội dung slide**, **Hình** (đường dẫn trong kho GitHub, xem `docs/hinh/README.md`), **Lời nói** và **Số liệu**. Đồ thị gợi ý **đã bỏ khỏi web** theo thống nhất với cô; phần nghiên cứu đồ thị ở chương 2 được nói ngắn như phần nghiên cứu đã thử.

## 0. Cô yêu cầu gì và kịch bản đáp ứng ở đâu

| Yêu cầu của cô | Slide |
|---|---|
| Phân tích tên đề tài; từ tên suy ra xử lý gì, công nghệ đóng vai trò gì | 2, 3 |
| Vì sao kết hợp Multimodal RAG và hệ gợi ý, bản chất kỹ thuật | 4 |
| Cơ sở dữ liệu nội bộ nhiều dạng (vector, ...) | 31 |
| Gợi ý tăng trải nghiệm theo sở thích lâu dài | 4, 37 |
| Từ tổng quan đến chi tiết; một pipeline từ chuẩn bị offline đến hết luồng | 9, 10, 30 |
| Chức năng AI cụ thể (chương 2), tên module chính xác | 3, 11 đến 14, 32 đến 38 |
| Multimodal cần nhiều mô hình, gộp vào một pipeline | 32 |
| Một notebook Kaggle, từng bước input và output, giải thích code, tích hợp web | 33, 42 |
| RAG (nâng cao, một lượt tìm một lượt sinh) | 2, 4, 12 |
| Dữ liệu web giả lập được | 43 |
| Thực nghiệm có thông số hiệu quả | 16 đến 27, 44 đến 49 |
| Chức năng, cấu trúc, bảo mật, các cơ chế liên quan | 28, 29, 39, 40, 41 |
| Chương 1 (bài toán, câu hỏi nghiên cứu), chương 2 (mô hình), chương 3 (hệ thống) | 5 đến 8; 9 đến 27; 28 đến 49 |

## 1. Đường dây chính

> "Từ tên đề tài, em suy ra ba việc phải làm: **hiểu cả chữ lẫn ảnh** của đồ điện tử (Multimodal), **tìm rồi mới trả lời để không bịa** (RAG), và **chủ động đưa bài hợp sở thích lâu dài** (hệ gợi ý). Ba việc dùng chung một biểu diễn vector và một kho dữ liệu, nên em ghép thành **một pipeline** từ chuẩn bị offline đến câu trả lời. Với mỗi đề xuất em nói rõ cái gì đạt, cái gì không đạt, cái gì chưa đo."

## 2. Danh sách slide và thời gian

| # | Slide | A | B | C | Phút A | Phút B | Phút C |
|---|---|---|---|---|---|---|---|
| | **PHẦN I. MỞ ĐẦU** | | | | | | |
| 1 | Mở đầu | ✓ | ✓ | ✓ | 0:30 | 0:15 | 0:15 |
| 2 | Phân tích tên đề tài | ✓ | ✓ | ✓ | 1:15 | 0:45 | 0:45 |
| 3 | Từ tên đề tài suy ra xử lý và công nghệ | ✓ | ✓ | ✓ | 0:45 | 0:30 | 0:30 |
| 4 | Vì sao ghép Multimodal RAG và hệ gợi ý | ✓ | ✓ | ✓ | 1:15 | 0:45 | 0:45 |
| | **PHẦN II. CHƯƠNG 1: BÀI TOÁN** | | | | | | |
| 5 | Bối cảnh và nhu cầu | ✓ | | | 0:30 | | |
| 6 | Phát biểu bài toán | ✓ | ✓ | | 0:45 | 0:30 | |
| 7 | Hướng tiếp cận liên quan và năm thách thức | ✓ | | | 0:45 | | |
| 8 | Mục tiêu, câu hỏi nghiên cứu, giả thuyết, phạm vi | ✓ | ✓ | ✓ | 1:00 | 0:45 | 0:30 |
| | **PHẦN III. CHƯƠNG 2: MÔ HÌNH VÀ THỰC NGHIỆM** | | | | | | |
| 9 | Kiến trúc tổng quát: offline và phục vụ | ✓ | ✓ | | 0:45 | 0:30 | |
| 10 | Chuẩn bị offline: từng bước, input, output | ✓ | ✓ | | 0:45 | 0:30 | |
| 11 | Biểu diễn tri thức: chữ, ảnh, thông số | ✓ | ✓ | | 0:45 | 0:30 | |
| 12 | Truy hồi lai và hợp nhất thứ hạng | ✓ | ✓ | ✓ | 0:45 | 0:30 | 0:30 |
| 13 | Hiểu truy vấn, kiểm ràng buộc, C1 | ✓ | ✓ | ✓ | 1:15 | 0:45 | 0:45 |
| 14 | Sinh câu trả lời có viện dẫn | ✓ | ✓ | | 0:30 | 0:30 | |
| 15 | Hệ gợi ý nghiên cứu và Co-Guiding (đã thử, không đưa lên web) (dự phòng, không còn trên slide) | | | | | | |
| 16 | Dữ liệu, thiết lập, độ đo, baseline | ✓ | ✓ | | 1:15 | 0:30 | |
| 17 | Kết quả truy hồi trên Electronics và VOGUE | ✓ | | | 0:45 | | |
| 18 | C1: chấm ràng buộc mềm | ✓ | ✓ | ✓ | 1:15 | 0:45 | 0:45 |
| 19 | C2, từng kênh, tiếng Việt | ✓ | ✓ | | 0:45 | 0:30 | |
| 20 | Kết quả gợi ý và C3 (dự phòng, không còn trên slide) | | | | | | |
| 21 | C5, làm thưa, độ thưa của dữ liệu (dự phòng, không còn trên slide) | | | | | | |
| 22 | Co-Guiding và triệt tiêu (dự phòng, không còn trên slide) | | | | | | |
| 23 | Hiểu truy vấn và xếp hạng lại trên điện thoại (dự phòng, không còn trên slide) | | | | | | |
| 24 | Độ trễ và chi phí trong nghiên cứu (dự phòng, không còn trên slide) | | | | | | |
| 25 | Ví dụ xuyên suốt với số thật | ✓ | ✓ | ✓ | 1:15 | 0:45 | 0:45 |
| 26 | Mã giả và lựa chọn tham số | ✓ | | | 0:45 | | |
| 27 | Tổng hợp: đề xuất nào lên web, đề xuất nào bỏ | ✓ | ✓ | ✓ | 0:45 | 0:45 | 0:45 |
| | **PHẦN IV. CHƯƠNG 3: HỆ THỐNG WEB** | | | | | | |
| 28 | Yêu cầu, chức năng, ca sử dụng | ✓ | ✓ | | 0:45 | 0:30 | |
| 29 | Kiến trúc, công nghệ, cấu trúc dự án | ✓ | ✓ | ✓ | 1:00 | 0:45 | 0:30 |
| 30 | Pipeline duy nhất của hệ thống | ✓ | ✓ | ✓ | 0:45 | 0:45 | 0:45 |
| 31 | Cơ sở dữ liệu | ✓ | ✓ | | 0:45 | 0:30 | |
| 32 | Nhiều mô hình, đầu ra khác nhau, gộp ở đâu | ✓ | ✓ | | 0:45 | 0:30 | |
| 33 | Tích hợp web và dịch vụ AI: luồng dữ liệu | ✓ | ✓ | | 1:15 | 0:45 | |
| 34 | Lập chỉ mục và tìm kiếm trong web (module) | ✓ | | | 0:45 | | |
| 35 | 58 nhu cầu và danh mục 189 mẫu máy | ✓ | ✓ | ✓ | 0:45 | 0:30 | 0:30 |
| 36 | Trợ lý: mô hình đọc trước, phiên, kiểm tra | ✓ | ✓ | | 0:45 | 0:30 | |
| 37 | Hệ gợi ý trên web | ✓ | ✓ | ✓ | 0:45 | 0:30 | 0:30 |
| 38 | Định giá và cảnh báo | ✓ | ✓ | | 0:45 | 0:30 | |
| 39 | Quản trị | ✓ | | | 0:30 | | |
| 40 | Bảo mật và các cơ chế liên quan | ✓ | ✓ | | 1:15 | 0:45 | |
| 41 | Triển khai và kiểm thử | ✓ | ✓ | | 0:45 | 0:30 | |
| 42 | Notebook Kaggle và giải thích code | ✓ | ✓ | | 1:15 | 0:45 | |
| 43 | Demo trực tiếp (dữ liệu giả lập) | ✓ | ✓ | ✓ | 1:45 | 1:30 | 1:30 |
| | **PHẦN V. ĐÁNH GIÁ HỆ THỐNG** | | | | | | |
| 44 | Hiệu năng và kiểm thử hệ thống | ✓ | ✓ | | 0:45 | 0:30 | |
| 45 | Độ phủ danh mục mẫu máy | ✓ | ✓ | | 0:45 | 0:30 | |
| 46 | Gợi ý: mô phỏng người dùng giả lập | ✓ | ✓ | ✓ | 1:15 | 0:45 | 0:45 |
| 47 | Kiểm tra câu trả lời của trợ lý | ✓ | ✓ | | 0:45 | 0:30 | |
| 48 | Hiểu câu hỏi: luật và mô hình ngôn ngữ | ✓ | | | 0:30 | | |
| 49 | Định giá: sai số | ✓ | ✓ | ✓ | 0:45 | 0:30 | 0:30 |
| | **PHẦN VI. KẾT** | | | | | | |
| 50 | Hạn chế | ✓ | ✓ | ✓ | 0:45 | 0:30 | 0:30 |
| 51 | Kết luận | ✓ | ✓ | ✓ | 0:30 | 0:30 | 0:15 |
| 52 | Hướng phát triển, tái lập, mã nguồn | ✓ | | | 0:30 | | |
| | **Cộng (xấp xỉ)** | | | | **≈ 44** | **≈ 24** | **≈ 12** |

**Lưu ý thời gian:** thời gian từng slide đã chia theo tỷ lệ để cộng lại xấp xỉ 45, 25 và 12 phút (làm tròn 15 giây). Slide có nhiều bảng số (16 đến 27, 44 đến 49) thực tế cần nói nhanh, chỉ đọc kết luận và chỉ vào số chính. Nếu cô cho thời gian khác, chọn bản gần nhất rồi bỏ slide theo thứ tự: 7, 15, 21 đến 24, 26, 31, 34, 39, 48. Hỏi cô thời gian thật trước khi tập.

---

# PHẦN I. MỞ ĐẦU

### Slide 1. Mở đầu [A B C]
**Nội dung slide:** tên đề tài, tên em, "báo cáo trước giảng viên hướng dẫn", một câu: "Một sàn mua bán đồ điện tử cũ có AI giúp tìm, gợi ý và định giá."
**Lời nói:** *"Em xin báo cáo đồ án theo thứ tự cô yêu cầu: phân tích tên đề tài, từ đó suy ra cần xử lý gì, rồi trình bày bài toán, mô hình và thực nghiệm ở chương hai, hệ thống web ở chương ba, và cuối cùng là kết quả đo và hạn chế."*

### Slide 2. Phân tích tên đề tài [A B C]
**Nội dung slide:** bảng cụm từ và nghĩa.

| Cụm từ | Nghĩa trong đề tài này |
|---|---|
| Nghiên cứu xây dựng | Vừa nghiên cứu phương pháp (có thực nghiệm đo), vừa dựng hệ thống chạy được. |
| Nền tảng mạng xã hội thương mại | **Mạng xã hội:** tài khoản, hồ sơ, theo dõi, nhóm, bình luận, nhắn tin, đánh giá. **Thương mại:** đăng bán, danh mục, lưu bài, đánh dấu đã bán, định giá. |
| Đồ điện tử | Ba nhóm: điện thoại, laptop, tai nghe. Mỗi bài có **chữ**, **bảng thông số** (RAM, pin, chip) và **ảnh**. |
| Multimodal | Xử lý nhiều loại dữ liệu cùng lúc: chữ, ảnh (và thông số dạng bảng). |
| RAG | Tìm tài liệu liên quan **trước**, đưa cho mô hình ngôn ngữ làm căn cứ, **rồi** sinh câu trả lời. Dùng **RAG nâng cao** (hiểu câu hỏi bằng mô hình ngôn ngữ, tìm bằng nhiều kênh, xếp hạng lại theo điều kiện, kiểm câu trả lời) nhưng chỉ **một lượt tìm, một lượt sinh**, không vòng lặp tự quyết (không phải agentic RAG). |
| Hệ gợi ý | Chủ động đưa bài hợp **sở thích lâu dài**, không cần người dùng gõ câu hỏi. |

**Lời nói:** *"Em tách tên đề tài thành sáu cụm. Hai cụm cuối quan trọng nhất: RAG trả lời khi người dùng hỏi, tức là kéo thông tin về; hệ gợi ý chủ động đưa thông tin tới theo sở thích lâu dài. Hai thứ bổ sung nhau nên đề tài ghép chúng."*

### Slide 3. Từ tên đề tài suy ra xử lý và công nghệ [A B C]

| Yêu cầu suy ra | Công nghệ | Vai trò | Module chính |
|---|---|---|---|
| Hiểu chữ theo nghĩa | MiniLM đa ngữ (vector 384) | Chữ thành vector để so độ giống | `search/encoders.py`, `search/embeddings.py` |
| Hiểu ảnh | CLIP ViT-B/32 (vector 512) | Ảnh thành vector; tìm ảnh bằng chữ | `search/encoders.py`, `search/image_files.py` |
| Tìm chính xác theo từ khóa | BM25 | Bắt tên máy, mã máy | `search/retrieval.py` |
| Gộp nhiều bảng xếp hạng | RRF | Hợp nhất các kênh | `search/ranking.py` |
| Kiểm yêu cầu người mua | Luật + mô hình ngôn ngữ, bảng nhu cầu, danh mục mẫu máy | Câu nói thành điều kiện, kiểm từng bài | `search/llm_understanding.py`, `search/constraints.py`, `search/needs.py`, `search/catalog.py` |
| Sinh câu trả lời không bịa | Mô hình ngôn ngữ (DeepSeek) | Viết từ kết quả đã chọn; mã kiểm lại | `assistant/llm.py`, `assistant/answers.py` |
| Gợi ý theo sở thích lâu dài | Hồ sơ sở thích từ vector các bài đã tương tác | Xếp bài chưa xem theo độ giống hồ sơ | `recommend/interest.py`, `recommend/recommender.py` |
| Hỗ trợ người bán | CatBoost, luật | Gợi ý giá, cảnh báo tin | `listing/price.py`, `listing/listing_warnings.py` |

**Lời nói:** *"Mỗi yêu cầu suy ra từ tên đề tài có một công nghệ và một module cụ thể. Em đặt tên khối trùng tên file để cô mở được đúng file."*

### Slide 4. Vì sao ghép Multimodal RAG và hệ gợi ý [A B C]

| | Multimodal RAG (tìm kiếm và trợ lý) | Hệ gợi ý |
|---|---|---|
| Kiểu | **Kéo** (pull): người dùng hỏi | **Đẩy** (push): hệ thống chủ động |
| Tín hiệu | Câu hỏi hiện tại (nhu cầu ngắn hạn) | Hành vi tích lũy (sở thích dài hạn) |
| Cơ chế | Vector chữ + ảnh + BM25 → RRF → kiểm điều kiện → sinh câu | Hồ sơ vector, trọng số giảm dần → xếp theo độ giống → đa dạng hóa |
| Điểm mạnh | Đúng ý lúc này, có bằng chứng | Khám phá bài chưa nghĩ tới |
| Điểm yếu | Phải biết hỏi gì | Không biết nhu cầu tức thời |

**Dùng chung:** bộ mã hóa MiniLM và CLIP, kho vector `post_vectors`, bảng `posts`, bảng `events`.
**Hình:** `docs/hinh/so_do/0_tong_quan.png`.
**Lời nói:** *"Về bản chất kỹ thuật, cả hai đều biến bài đăng thành vector và so độ giống. RAG lấy câu hỏi hiện tại để so; hệ gợi ý lấy hồ sơ sở thích, là tổng có trọng số của vector các bài đã tương tác. Ghép lại thì người đang cần gì thì hỏi, người chưa biết cần gì thì thấy bài hợp trên bảng tin. Hai nhánh dùng chung bộ mã hóa và kho vector nên không tốn thêm mô hình."*
**Thành thật:** bước hợp nhất danh sách của hai nhánh là hướng làm tiếp, chưa làm. Ở nghiên cứu (phần dự phòng, không còn trên slide) nhóm đã thử cơ chế Co-Guiding hai chiều giữa RAG và hệ gợi ý; kết quả chưa có bằng chứng tối ưu đồng thời.

---

# PHẦN II. CHƯƠNG 1: BÀI TOÁN

### Slide 5. Bối cảnh và nhu cầu [A]
**Nội dung slide:** hai lớp thông tin của đồ điện tử.
- **Thông số cứng (hard specs):** RAM, bộ nhớ, CPU, pin, kết nối; có cấu trúc, nhưng có thể nhập sai hoặc thiếu đơn vị.
- **Trải nghiệm (soft experiences):** đánh giá, mô tả sử dụng, nhận xét; chủ quan, không thay cho thông số.
- Ví dụ: "điện thoại chơi game" kéo theo điều kiện về bộ nhớ, hãng, pin; mức phù hợp phụ thuộc nhu cầu hiện tại.

**Hình:** `docs/hinh/bao_cao/chuong1/phat_bieu_bai_toan.png`.
**Lời nói:** *"Chọn đồ điện tử liên quan cùng lúc đến phần cứng, mục đích dùng và trải nghiệm. Chỉ so khớp từ khóa khó biểu diễn các quan hệ này. Hai lớp thông tin bổ sung nhau nhưng không thay thế nhau, nên hệ thống phải dùng cả hai và phân biệt mức tin cậy."*

### Slide 6. Phát biểu bài toán [A B]
**Nội dung slide:** bài toán tư vấn hội thoại đa phương thức (Conversational Multimodal Recommendation).
- **Đầu vào mỗi lượt:** người dùng u, câu hỏi q_t, lịch sử hội thoại H_t, các tương tác đã có I_u, và dữ liệu mọi sản phẩm (chữ, ảnh, thông số, nội dung trải nghiệm).
- **Quá trình:** hiểu câu hỏi, truy hồi, kiểm ràng buộc, gợi ý, sinh câu trả lời.
- **Đầu ra:** danh sách sản phẩm R_t, tập bằng chứng E_t, câu trả lời có viện dẫn A_t.
- **Ba mục tiêu đo riêng:** tìm lại mục tiêu liên quan; nâng thứ hạng gợi ý; bảo đảm nhận định có bằng chứng hỗ trợ. Cải thiện thứ hạng không bảo đảm câu trả lời trung thực, nên đo riêng.
- **Tham số học được:** embedding định danh, embedding thông số, phép chiếu đặc trưng, lớp ánh xạ truy vấn. Bộ mã hóa chữ, ảnh và mô hình ngôn ngữ **không huấn luyện lại**.

**Hình:** `docs/hinh/bao_cao/chuong1/phat_bieu_bai_toan.png`.
**Lời nói:** *"Mỗi lượt, đầu vào gồm người dùng, câu hỏi, lịch sử và dữ liệu sản phẩm; đầu ra gồm danh sách sản phẩm, bằng chứng và câu trả lời có trích dẫn. Em đo ba mục tiêu riêng vì thứ hạng tốt chưa chắc câu trả lời đúng. Em không huấn luyện lại bộ mã hóa và mô hình ngôn ngữ, nên khi đánh giá tác động của từng thành phần không bị lẫn với thay đổi của nền biểu diễn."*

### Slide 7. Hướng tiếp cận liên quan và năm thách thức [A]
**Nội dung slide:**
- **Truy hồi đa phương thức:** BM25 (từ vựng, có điều chỉnh độ dài), Sentence-BERT (embedding câu để so cosine).
- **RAG đa phương thức:** RAG kết hợp bộ sinh với bộ nhớ ngoài truy hồi được; khung tổng quan tách truy hồi, tổ chức ngữ cảnh, sinh và đánh giá; VisRAG, M3DocRAG chuyển toàn bộ tài liệu sang biểu diễn thị giác.
- **Gợi ý đa phương thức:** LightGCN (lan truyền đồ thị đơn giản), VBPR (thêm đặc trưng ảnh), SGL và các hướng học tương phản trên đồ thị, BM3.
- **Năm thách thức:**
  1. Khoảng cách giữa tương đồng ngữ nghĩa và thỏa điều kiện (hai máy mô tả giống nhau có thể khác bộ nhớ).
  2. Mức tin cậy khác nhau giữa các nguồn (thông số cứng, mô tả, ảnh).
  3. Xung đột giữa ý định tức thời và sở thích dài hạn.
  4. Độ thưa và giới hạn của tín hiệu giám sát.
  5. Rủi ro đánh giá vòng tròn và rò rỉ dữ liệu.

**Lời nói:** *"Có ba hướng liên quan: truy hồi, RAG và gợi ý đa phương thức. Từ đó em thấy năm thách thức. Hai thách thức em xử lý bằng thiết kế: một là kiểm điều kiện cho ba trạng thái thay vì tin vector, hai là dùng giao thức đánh giá ghi trước để tránh đánh giá vòng tròn."*

### Slide 8. Mục tiêu, câu hỏi nghiên cứu, giả thuyết, phạm vi [A B C]
**Nội dung slide:** bảng.

| Câu hỏi | Giả thuyết | Độ đo chính |
|---|---|---|
| **RQ1 (truy hồi):** làm sao để kết quả thỏa điều kiện mà không giảm khả năng tìm đúng? | **H1 (C1):** chấm ràng buộc mềm cho tỷ lệ vị trí top-10 thỏa mọi yêu cầu cao hơn BM25 và truy hồi lai không kiểm, Recall@10 không thấp hơn quá 0,03. | tỷ lệ vị trí thỏa |
| | **H2 (C2):** trọng số hợp nhất theo đặc trưng câu hỏi cho NDCG@10 cao hơn baseline mạnh nhất. | NDCG@10 |
| **RQ2 (gợi ý):** chữ và ảnh giúp gì cho sản phẩm chưa có tương tác, khác nhau thế nào giữa ngành? | **H3 (C3):** thử mô hình đồ thị đưa nội dung vào vector; **kết quả không đạt**, web dùng hồ sơ nội dung (trên slide nói bằng lời thường, không nêu độ đo). | HR@10 trên sản phẩm mới |
| | **H4 (C5):** cổng trọng số phương thức theo ngành hơn đồ thị đa phương thức và đồ thị chỉ chữ. | NDCG@10 theo ngành |
| **RQ3 (hệ thống):** tích hợp thế nào để người dùng kiểm chứng được câu trả lời, giữ quyền xem bài, thời gian chấp nhận được? | Trả lời bằng thiết kế, kiểm thử chức năng và đo hiệu năng | |

**Phạm vi:** chữ và ảnh; điện thoại, laptop, tai nghe (gán theo đường dẫn danh mục Amazon); đã **bỏ máy tính bảng** so với đề cương, theo trao đổi với cô; dữ liệu Amazon Reviews 2023 cùng truy vấn mô phỏng do mô hình ngôn ngữ tạo; **không có dữ liệu người dùng thật**. **Không làm:** thanh toán, vận chuyển, đánh giá tình trạng máy từ ảnh, video, âm thanh.
**Lời nói:** *"Đồ án có ba câu hỏi nghiên cứu và bốn giả thuyết, mỗi giả thuyết có độ đo chính và baseline ghi trước. Kết quả từng giả thuyết em báo cáo ở slide 27."*

---

# PHẦN III. CHƯƠNG 2: MÔ HÌNH VÀ THỰC NGHIỆM

### Slide 9. Kiến trúc tổng quát: offline và phục vụ [A B]
**Nội dung slide:** hai giai đoạn.
- **Chuẩn bị trước (offline):** mã hóa chữ (384 chiều) và ảnh (512 chiều), lập chỉ mục, (nghiên cứu) dựng đồ thị từ tương tác huấn luyện rồi học embedding.
- **Một lượt phục vụ:** câu hỏi q_t cho ràng buộc C_t và nhu cầu mềm P_t → ba kênh truy hồi cho tập ứng viên → hợp nhất và kiểm ràng buộc → danh sách → bằng chứng → câu trả lời.
- **Tách huấn luyện và suy luận:** lúc huấn luyện chỉ cạnh và nhãn thuộc tập huấn luyện tác động đến gradient; lúc suy luận tham số giữ cố định, truy vấn và lịch sử chỉ đổi tập ứng viên và thứ hạng, không cập nhật trọng số sau mỗi lần chat.

**Hình:** `docs/hinh/bao_cao/chuong2/kien_truc_tong_the.png` (mô hình nghiên cứu, có nhánh đồ thị) và `docs/hinh/so_do/6_pipeline_tong_the.png` (bản chạy thật).
**Lời nói:** *"Kiến trúc có hai giai đoạn. Phần chuẩn bị chạy trước, phần phục vụ chạy mỗi lượt hỏi. Em tách huấn luyện và suy luận để truy được nguyên nhân thay đổi kết quả: cải thiện do tái xếp hạng theo truy vấn không bị lẫn với cải thiện do học. Chỉ mục vector có thể cập nhật khi danh mục đổi mà không huấn luyện lại bộ mã hóa."*

### Slide 10. Chuẩn bị offline: từng bước, input, output [A B]
**Nội dung slide:** bảng, theo đúng khối offline của sơ đồ pipeline.

| Bước | Input | Xử lý | Output | Ai làm ra |
|---|---|---|---|---|
| Dataset | Amazon Reviews 2023 (nghiên cứu); tin rao công khai (định giá); 125 bài giả lập (web) | Chọn ba nhóm hàng, lọc 4 sao trở lên, 5-core, chia theo thời gian | Tập huấn luyện, validation, test | nhóm (`rag/src/phone_assistant/data`, `pricing/src/phone_pricing/data`) |
| Build features | Chữ, ảnh sản phẩm | Mã hóa chữ (MiniLM, 384) và ảnh (CLIP, 512); với ảnh, tải về, kiểm giải mã | Tệp đặc trưng; 108.424 ảnh đã mã hóa trên Kaggle GPU | nhóm chạy bộ mã hóa **có sẵn** (`rag/src/phone_assistant/features`) |
| Encoders | Cấu hình `encoders.json` | Ghim tên và phiên bản 3 mô hình (MiniLM, CLIP, CLIP đa ngữ) | Mô hình mã hóa dùng chung offline và online | **không huấn luyện**, dùng có sẵn |
| Huấn luyện nghiên cứu | Đặc trưng, tương tác | Huấn luyện mô hình gợi ý (nghiên cứu), 3 seed, tinh chỉnh trên validation | Checkpoint, kết quả đánh giá | nhóm, trên Kaggle GPU T4; **không đưa lên web** |
| `price_model` | Tin rao đã làm sạch | Rút đặc trưng, xóa chữ ghi giá, 8 cấu hình CatBoost, chọn trên validation | Mô hình giá từng ngành (`webapp/ai-service/price_model/`) | nhóm huấn luyện, **đưa lên web** |

**Hình:** `docs/hinh/so_do/6_pipeline_tong_the.png` (tầng ① OFFLINE); `docs/hinh/so_do/5_goi_y_gia.png` (nhánh huấn luyện giá).
**Lời nói:** *"Phần offline có hai nhánh. Nhánh nghiên cứu đo C1 đến C5 trên dữ liệu Amazon; nhánh sản phẩm đưa hai thứ lên web: bộ mã hóa có sẵn với phiên bản ghim, và mô hình giá do nhóm huấn luyện. Hai điều cần nói rõ: bộ mã hóa không do nhóm huấn luyện, và mô hình gợi ý dựa trên đồ thị chỉ để nghiên cứu, không đưa lên web."*

### Slide 11. Biểu diễn tri thức: chữ, ảnh, thông số [A B]
**Nội dung slide:**
- **Chữ:** dùng tiêu đề, cửa hàng, đặc trưng, mô tả, danh mục và các trường thông số trong danh sách cho phép; bỏ trường đích và tín hiệu rò rỉ. Văn bản dài chia đoạn **80 từ, chồng lấn 16 từ**; vector mỗi đoạn chuẩn hóa, trung bình, chuẩn hóa lại → **vector 384 chiều** (MiniLM).
- **Ảnh:** ảnh thật, không phải mô tả ảnh do mô hình tạo; CLIP ViT-B/32 → **vector 512 chiều**; mặt nạ ảnh hợp lệ (bài không ảnh thì vector 0). Tìm ảnh dùng bộ mã hóa chữ của chính CLIP (bản đa ngữ), cùng không gian với ảnh.
- **Thông số:** tổ chức ba tầng (nhóm, thuộc tính, giá trị); trên web đưa thành **dòng thông số** đặt trước mô tả (`search/spec_text.py`) vì MiniLM chỉ đọc khoảng 128 từ đầu.

**Hình:** `docs/hinh/so_do/1_lap_chi_muc.png`.
**Lời nói:** *"Một bài đăng thành hai vector độc lập: 384 số cho chữ, 512 số cho ảnh. Em chia văn bản dài thành đoạn 80 từ chồng lấn để giảm mất nội dung do giới hạn độ dài của bộ mã hóa. Trên web em còn ghép thông số thành một dòng chữ đặt trước mô tả, nên thông số quan trọng không bị cắt."*

### Slide 12. Truy hồi lai và hợp nhất thứ hạng [A B C]
**Nội dung slide:**
- **Kênh từ khóa:** BM25 (k1 = 1,2; b = 0,75 trên web).
- **Kênh ngữ nghĩa và thị giác:** vector chữ (MiniLM), vector ảnh từ câu chữ (CLIP đa ngữ), ảnh người dùng gửi (CLIP).
- **Hợp nhất thứ hạng (RRF):** mỗi kênh cho điểm theo hạng (hạng càng cao điểm càng lớn), cộng điểm các kênh, kênh quan trọng hơn nhân nặng hơn (hệ số 60 theo bài báo gốc của RRF); trọng số web: BM25 1, chữ 1, ảnh từ chữ 0,5, ảnh gửi 1.
- Mô-đun: `search/retrieval.py` (BM25Retriever, VectorRetriever), `search/ranking.py`.

**Hình:** `docs/hinh/so_do/2_tro_ly.png`.
**Lời nói:** *"Đây là phần R trong RAG. Câu hỏi đi qua các kênh song song, mỗi kênh cho một bảng xếp hạng riêng. RRF không cần đưa điểm các kênh về cùng thang: bài đứng cao ở nhiều kênh thì điểm cao."*

### Slide 13. Hiểu truy vấn, kiểm ràng buộc, C1 [A B C]
**Nội dung slide:**
- **Hiểu truy vấn** (`search/llm_understanding.py`, `search/constraints.py`): chuyển câu hỏi thành ý định, ràng buộc cứng (hãng, dung lượng, loại), nhu cầu mềm (chơi game, chụp ảnh, pin lâu), tham chiếu sản phẩm và câu truy vấn viết lại. Trạng thái hội thoại cập nhật bằng phép hợp nhất có xử lý thay thế và đặt lại (đổi hãng thì bỏ điều kiện của hãng cũ; thay dung lượng thì thay giá trị cũ; tìm lại thì khởi tạo mới; "máy đầu tiên" giải trên danh sách lượt trước).
- **Ba trạng thái** mỗi cặp (ràng buộc, sản phẩm): SATISFIED, VIOLATED, UNKNOWN. Thiếu trường thì UNKNOWN, không coi là thỏa.
- **C1:** điểm cuối = điểm gộp kênh (đã đưa về 0 đến 1) + thưởng nhỏ cho mỗi điều kiện thỏa − phạt nhẹ khi chưa rõ − phạt nặng khi vi phạm (0,2; 0,1; 0,8, chọn trên tập validation).
- Trạng thái "thỏa" chỉ xác nhận nhất quán với nguồn dữ liệu đã dùng, **không** xác lập sự thật độc lập về thiết bị.

**Hình:** `docs/hinh/so_do/2_tro_ly.png`.
**Lời nói:** *"Phần A trong RAG là làm giàu ngữ cảnh. Mỗi điều kiện kiểm trên từng bài cho ba trạng thái. Điểm khác với lọc cứng: bài thiếu thông tin không bị loại mà bị xếp thấp hơn, vì thiếu thông tin chưa chắc là sai. Khi không đủ bằng chứng hệ thống nói rõ giới hạn thay vì bịa thông số."*

### Slide 14. Sinh câu trả lời có kiểm tra [A B]
**Nội dung slide:**
- **Đầu vào:** câu hỏi và các bài đã xếp hạng, kèm bằng chứng đối chiếu từng điều kiện.
- **Mô hình ngôn ngữ (DeepSeek)** viết câu trả lời dựa trên các bài này.
- **Mã kiểm lại:** chỉ được nhắc bài đang hiển thị, không có đường dẫn (`assistant/llm.py`, `assistant/answers.py`).
- Không qua kiểm tra hoặc nhà cung cấp lỗi thì dùng **câu mẫu** từ dữ kiện của bài, kèm cảnh báo.
- Đo 40 câu: 33/33 câu có kết quả qua kiểm tra; phép kiểm chưa đo câu chữ có đúng nghĩa với thông số.

**Lời nói:** *"Phần G trong RAG là sinh câu trả lời. Em chỉ cho mô hình nói về các bài đã tìm ra, rồi mã kiểm lại: không nhắc bài không hiển thị, không có đường dẫn. Nếu không đạt hoặc mô hình lỗi, hệ thống trả lời theo mẫu, nên người dùng luôn nhận được kết quả có bằng chứng."*

### Slide 15. Hệ gợi ý nghiên cứu và Co-Guiding (đã thử, không đưa lên web) [dự phòng]
> **Không còn trên slide** (đã gộp vào slide 27). Giữ nguyên bên dưới để trả lời nếu cô hỏi sâu.

**Nội dung slide:**
- **Đồ thị tương tác không đồng nhất:** nút gồm người dùng, sản phẩm, văn bản, ảnh, giá trị, thuộc tính, nhóm thông số; cạnh từ tương tác huấn luyện và cấu trúc danh mục; chỉ cạnh người dùng–sản phẩm huấn luyện mang giám sát.
- **Lan truyền kiểu LightGCN:** `H(l+1) = D^-1/2 A D^-1/2 H(l)`; biểu diễn cuối là trung bình các lớp; điểm gợi ý là tích vô hướng; huấn luyện bằng BPR; kèm học tương phản trên đồ thị (GCL).
- **Co-Guiding RAG ↔ RecSys:** chiều RAG → RecSys dùng ý định và bằng chứng lượt hiện tại để thưởng ứng viên (hệ số 0,03); chiều RecSys → RAG đưa tối đa 40 sản phẩm từ bảng gợi ý vào tập ứng viên với prior thứ hạng (η = 0,2). Học kết hợp bằng hàm mất mát đa nhiệm, có biến thể giữ nền ngữ nghĩa.
- **Baseline:** Popularity, LightGCN, VBPR, BM3.
- **Quyết định:** đã **bỏ khỏi web** vì sàn đồ cũ mỗi món bán một lần (khó học quan hệ mua chung) và đo trên dữ liệu cho thấy không hơn rõ ràng; web dùng hồ sơ nội dung (slide 37).

**Hình:** `docs/hinh/bao_cao/chuong2/kien_truc_tong_the.png`.
**Lời nói:** *"Phần này là nghiên cứu em đã làm trước khi thống nhất với cô để bỏ đồ thị. Em dựng đồ thị dị thể, lan truyền kiểu LightGCN, thử học tương phản và cơ chế hai chiều giữa RAG và gợi ý. Em nói để cô thấy phạm vi nghiên cứu đã làm, còn kết quả thì không đủ chứng minh để đưa lên web."*

### Slide 16. Dữ liệu, thiết lập, độ đo, baseline [A B]
**Nội dung slide:**
- **Dữ liệu:** Amazon Reviews 2023 (nguồn chính, tệp 5-core); catalog và truy vấn liên kết với ecommerce-user-sim (SWAP/UNIBA, hội thoại **mô phỏng**); VOGUE (hội thoại người–người thời trang) cho truy hồi ngoài miền; Amazon Baby_Products làm bộ gợi ý thứ hai (12.000 sản phẩm lấy mẫu, seed 20261110); MIND-small làm bộ gợi ý thứ ba chỉ có chữ (bản gốc đã đóng truy cập nên dùng bản sao Hugging Face, không phân phối lại).
- **Ba nhóm hàng** gán theo đường dẫn danh mục Amazon, không nhận diện theo tiêu đề.

| Nhóm | Sản phẩm trong danh mục | Có đánh giá 4 sao trở lên | Lượt tích cực | Người dùng |
|---|---|---|---|---|
| Điện thoại | 7.609 | 1.177 | 18.987 | 15.585 |
| Laptop | 32.945 | 5.739 | 90.526 | 79.997 |
| Tai nghe | 56.048 | 16.475 | 632.779 | 440.833 |

- **Chia dữ liệu:** loại trùng trước khi chia; leave-last-out theo người dùng (hai tương tác cuối cho validation và test); 380 người dùng nguồn hội thoại bị loại khỏi tương tác bổ sung để không rò rỉ. Metadata và ảnh là danh mục tĩnh (transductive).
- **Huấn luyện:** 3 seed (42, 43, 44), 100 epoch, chiều 16 (mục 2.6); mục 2.7 tinh chỉnh trên lưới, dừng sớm tối đa 200 epoch.
- **Độ đo:** Precision, Recall, MRR, NDCG@10, HR@10, độ bao phủ danh mục.
- **Quy tắc thực nghiệm (mục 2.7):** giao thức, độ đo chính, baseline, lưới tham số và tiêu chí thành công ghi thành tệp **trước khi chạy**; tham số chọn trên validation, test chấm một lần; so ghép cặp, bootstrap 95% (10.000 lần), kiểm định hoán vị (100.000 lần), hiệu chỉnh Holm; một đề xuất không đạt vẫn được báo cáo.
- **Người chấm là mô hình ngôn ngữ**: ghi rõ nhãn nào do mô hình chấm; cần hai người chấm đối chiếu 100 câu và mô hình chấm thứ hai (chưa làm xong).

**Lời nói:** *"Điểm quan trọng nhất về phương pháp là giao thức ghi trước: em ghi giả thuyết, baseline, độ đo và tiêu chí thành công trước khi chạy, test chỉ chấm một lần, nên em không thể chỉnh để làm đẹp số. Dữ liệu là dữ liệu công khai và hội thoại mô phỏng, không phải người dùng thật."*

### Slide 17. Kết quả truy hồi trên Electronics và VOGUE [A]
**Nội dung slide:**
- **Electronics** (76 truy vấn, 38 người dùng test):

| Phương pháp | P@10 | R@10 | NDCG@10 | MRR@10 | Coverage@10 |
|---|---|---|---|---|---|
| BM25 | 0,0276 | 0,2763 | 0,2401 | 0,2289 | 0,0697 |
| Dense text (MiniLM) | 0,0276 | 0,2763 | 0,1776 | 0,1474 | 0,0841 |
| Dense CLIP | 0,0132 | 0,1316 | 0,0675 | 0,0483 | 0,1025 |
| Hybrid | 0,0355 | 0,3553 | 0,2659 | 0,2367 | 0,0899 |

  Hybrid hơn BM25 về số quan sát nhưng NDCG@10 chênh +0,0257, khoảng 95% [−0,0325; 0,0928] **chứa 0**; cohort chỉ 38 người, nên **chưa xác nhận ưu thế**.
- **VOGUE (ngoài miền):** Recall@10: BM25 0,3667; dense text 0,4333; CLIP 0,4528; hybrid 0,4556. Độ đo khác nhau cho thứ hạng khác nhau (hybrid tốt nhất về Recall, CLIP về NDCG@10).
- Visual tags thô (màu, độ sáng) **không đổi** kết quả so với BM25.
- Precision chỉ đo việc tìm lại **một** mục tiêu, không phải tỷ lệ mọi sản phẩm phù hợp.

**Lời nói:** *"Kết quả truy hồi lai cho thấy hướng tăng nhưng không có ý nghĩa thống kê vì chỉ 38 người dùng test. Em không nói hybrid hơn BM25, em nói là chưa xác nhận."*

### Slide 18. C1: chấm ràng buộc mềm [A B C]
**Nội dung slide:**
- **Dữ liệu:** 8.856 sản phẩm Amazon (980 điện thoại, 2.587 laptop, 5.289 tai nghe); 780 câu hỏi test do mô hình ngôn ngữ viết (4 loại bằng nhau: thông số, ngoại hình, thương hiệu, nhu cầu); chỉ số chính đo trên 200 câu.
- **Thiết lập:** giao thức `config/experiments/retrieval_study_v1.json`; a = 0,2; b = 0,1; c = 0,8 chọn trên validation.

| Hệ | Thỏa mọi yêu cầu | Vi phạm | Bỏ trống | Recall@10 | NDCG@10 |
|---|---|---|---|---|---|
| BM25 | 0,403 | 0,492 | 0,000 | 0,177 | 0,112 |
| Hybrid không kiểm | 0,410 | 0,481 | 0,000 | 0,187 | 0,112 |
| Lọc cứng, bỏ bài vi phạm | 0,483 | 0,345 | 0,037 | 0,218 | 0,136 |
| Lọc cứng, bỏ cả bài chưa rõ | **0,530** | 0,290 | 0,086 | **0,236** | **0,154** |
| **C1** | 0,526 | 0,356 | 0,000 | 0,235 | 0,153 |

- **Kiểm định:** C1 − BM25 = +0,124 ([0,098; 0,151], p < 0,001); C1 − hybrid = +0,117 ([0,091; 0,144], p < 0,001); C1 − lọc cứng bỏ cả bài chưa rõ = −0,004 ([−0,013; 0,004], p = 0,41). Cổng an toàn Recall +0,047, đạt.
- **Theo ngành:** C1 0,384 (điện thoại), 0,609 (laptop), 0,588 (tai nghe). **Theo loại câu:** thông số 0,571; ngoại hình 0,584; thương hiệu 0,590; nhu cầu 0,360 (lợi ít nhất).
- **Bỏ từng thành phần (NDCG@10):** đầy đủ 0,153; bỏ a 0,148; bỏ b 0,151; bỏ c 0,146; không kiểm 0,112. Thay bộ tách ràng buộc bằng yêu cầu đúng của bộ sinh truy vấn được 0,156, nên bộ tách **không phải điểm nghẽn chính**.
- **Kết luận được phép nói:** C1 **đạt** tiêu chí đặt trước. **Không** chứng minh hơn lọc cứng chặt, nhưng C1 luôn trả đủ 10 vị trí còn bộ lọc đó bỏ trống 8,6%.
- **Hạn chế:** câu hỏi tổng hợp tiếng Anh; một mô hình ngôn ngữ chấm (cùng mô hình đã tạo truy vấn); chưa có nhãn người; ba hệ số nằm ở mép lưới.

**Hình:** `docs/hinh/c1_ty_le_thoa.png`, `docs/hinh/bao_cao/thuc_nghiem/c1_loai_cau.png`.
**Lời nói:** *"C1 đạt tiêu chí đặt trước: hơn BM25 và hybrid rõ rệt, không làm giảm Recall. C1 không hơn bộ lọc cứng chặt, và theo giao thức em không được nói C1 hơn baseline mạnh nhất. Giá trị của C1 là không bỏ trống vị trí nào."*

### Slide 19. C2, từng kênh, tiếng Việt [A B]
**Nội dung slide:**
- **Từng kênh đứng riêng (Recall@10, test):** BM25 0,177; BM25F 0,183; MiniLM 0,041; e5 0,083; CLIP ảnh 0,033.
- **C2 (hợp nhất thích ứng theo câu hỏi): không đạt.** Bộ chọn trọng số học được 0,108 NDCG@10 trên validation, thấp hơn trọng số cố định 0,123; theo giao thức C2 dùng luôn trọng số cố định nên trên test trùng baseline (chênh 0). Trọng số cố định tốt nhất: BM25 : văn bản : ảnh = 2 : 0 : 0,25.
- **Nhạy với k0 của RRF** (NDCG@10 validation): k0 = 10, 30, 60, 100 cho 0,119; 0,121; 0,123; 0,117; Recall@10 không đổi.
- **Tiếng Việt (780 câu viết lại, báo cáo phụ):**

| Hệ | Recall@10 Anh | Recall@10 Việt | NDCG@10 Anh | NDCG@10 Việt |
|---|---|---|---|---|
| BM25 | 0,177 | 0,096 | 0,112 | 0,053 |
| Hybrid không kiểm | 0,187 | 0,100 | 0,111 | 0,055 |
| C1 | 0,235 | 0,138 | 0,153 | 0,088 |

- **Cần nói thẳng:** web dùng trọng số 1 : 1 : 0,5 : 1 do nhóm đặt cho bài tiếng Việt, **khác** trọng số tốt nhất trên tập Amazon tiếng Anh; MiniLM đa ngữ chưa đo riêng trên bài đăng tiếng Việt.

**Hình:** `docs/hinh/c2_tung_kenh.png`, `docs/hinh/tieng_viet_so_voi_tieng_anh.png`.

### Slide 20. Kết quả gợi ý và C3 [dự phòng]
> **Không còn trên slide** (đã gộp vào slide 27). Giữ nguyên bên dưới để trả lời nếu cô hỏi sâu.

**Nội dung slide:**
- **Gợi ý trên Electronics** (3 seed, trung bình):

| Mô hình | HR@10 | NDCG@10 |
|---|---|---|
| Popularity | 0,0466 | 0,0205 |
| LightGCN | 0,0540 | 0,0235 |
| VBPR | 0,0355 | 0,0169 |
| BM3 | 0,0468 | 0,0198 |
| Đồ thị chỉ chữ | 0,0561 | 0,0246 |
| Đồ thị đa phương thức | 0,0538 | 0,0233 |
| Đồ thị đa phương thức + GCL | 0,0466 | 0,0248 |

  Thêm ảnh vào đồ thị: HR@10 −0,0023 ([−0,0057; 0,0011]); thêm GCL: −0,0072 ([−0,0159; 0,0008]); các khoảng chứa 0, **chưa xác nhận cải thiện ổn định**. VBPR kém LightGCN 0,0185.
- **Trên tập điện thoại (đã đánh giá trước đó):** HR@10 Popularity 0,184; LightGCN 0,116; VBPR 0,230; BM3 0,254; đồ thị chỉ chữ 0,118; đa phương thức 0,127; + GCL 0,158. Thứ hạng khác hẳn Electronics, cho thấy lợi ích phụ thuộc cấu trúc dữ liệu từng ngành, không chuyển từ ngành này sang ngành khác.
- **Ba nhóm hàng (11.916 người dùng, 108.438 sản phẩm, 200.596 tương tác huấn luyện, 5 seed, HR@10 %):** Phổ biến 0,55; hồ sơ nội dung 0,19; mô hình học tốt nhất 0,6 đến 0,7.
- **C3 (sản phẩm chưa có tương tác): không đạt theo tiêu chí.** HR@10 trên sản phẩm mới 0,27%; C3 − phổ biến = +0,27 ([0,17; 0,39], p < 0,001) nhưng C3 − hồ sơ nội dung (đã chỉnh) = +0,08 ([−0,09; 0,25], p = 1,00); NDCG@10 sản phẩm cũ giảm −4,9%, chưa chứng minh không kém hơn 5%.

**Hình:** `docs/hinh/bao_cao/thuc_nghiem/c3_hr.png`.
**Lời nói:** *"Kết quả gợi ý khiêm tốn. Trên Electronics, đồ thị chỉ chữ cao nhất về số quan sát nhưng khác biệt không có ý nghĩa. C3 hơn phương pháp phổ biến, vốn bằng 0 với sản phẩm mới theo cấu trúc, nhưng chưa hơn hồ sơ nội dung, nên theo tiêu chí ghi trước C3 không đạt."*

### Slide 21. C5, làm thưa, độ thưa của dữ liệu [dự phòng]
> **Không còn trên slide** (đã gộp vào slide 27). Giữ nguyên bên dưới để trả lời nếu cô hỏi sâu.

**Nội dung slide:**
- **C5 (cổng trọng số theo ngành): không đạt.** Không ngành nào hơn baseline có ý nghĩa; so với một cổng chung cũng không khác; ở laptop chỉ 1 người dùng cho kết quả khác nhau.
- **GCL có ích khi phản hồi thưa** (36 run: 3 mức giữ, 2 mask, 2 mô hình, 3 seed). GCL trừ đa phương thức, HR@10:

| Giữ tương tác mục tiêu | Chênh | Khoảng 95% |
|---|---|---|
| 25% | **+0,0061** | [+0,0025; +0,0100] |
| 50% | +0,0029 | [−0,0028; +0,0083] |
| 75% | −0,0078 | [−0,0157; −0,0007] |

  Nghĩa là GCL giúp khi dữ liệu thưa và còn có hại khi dữ liệu đủ.
- **Vì sao điểm thấp:** dữ liệu rất thưa (mỗi sản phẩm trung bình 2 lượt; 67.378 trong 99.900 sản phẩm chỉ có một lượt); nhóm test điện thoại 185 và laptop 126 người; mô hình học chỉ ngang phương pháp phổ biến; học thuộc (mất mát huấn luyện gần 0 mà validation vẫn thấp); mỗi lần chạy chỉ trúng khoảng 110 người trong top-10 nên chênh nhỏ có thể là nhiễu.
- **Gốc rễ:** lấy 4.000 người dùng mỗi ngành trên danh mục rất rộng làm mỗi sản phẩm còn trung bình 2 lượt; trong tệp gốc mỗi sản phẩm trung bình 30,4 lượt tích cực.

**Hình:** `docs/hinh/bao_cao/thuc_nghiem/c5_chenh_lech.png`, `docs/hinh/bao_cao/thuc_nghiem/do_thua.png`.
**Lời nói:** *"Lý do chính của kết quả không đạt là độ thưa của dữ liệu do cách lấy mẫu, không phải lỗi cài đặt. Phép làm thưa cho thấy lợi ích của học tương phản chỉ xuất hiện khi dữ liệu thưa. Em báo cáo kết quả âm cùng nguyên nhân thay vì chỉnh tham số trên tập test."*

### Slide 22. Co-Guiding và triệt tiêu [dự phòng]
> **Không còn trên slide** (đã gộp vào slide 27). Giữ nguyên bên dưới để trả lời nếu cô hỏi sâu.

**Nội dung slide:**
- **Lúc suy luận (không bật kiểm ràng buộc):** RAG → RecSys nâng HR@10 của danh sách gợi ý theo truy vấn từ 0 lên **0,289**; RecSys → RAG làm NDCG@10 truy hồi **giảm** từ 0,266 xuống 0,250. Bật kiểm ràng buộc làm Recall@10 giảm từ 0,355 xuống 0,276 (đánh đổi giữa kiểm soát và giữ đủ mục tiêu; trường hợp UNKNOWN và vi phạm báo riêng).
- **Lúc huấn luyện kết hợp:** ba cấu hình đầu **học thuộc** tập huấn luyện (HR@10 truy vấn test gần 0). Biến thể giữ nền ngữ nghĩa tránh được nhưng chưa vượt văn bản cố định (0,193 đến 0,254 so với 0,276). Chưa có bằng chứng tối ưu đồng thời truy hồi và gợi ý.
- **Rủi ro đánh giá vòng tròn:** một pilot theo luật có HR@10 xấp xỉ 0,8728 nhưng 294 trong 304 câu đánh giá trùng văn bản huấn luyện, nên **không dùng** để kết luận tổng quát hóa.

**Lời nói:** *"Cơ chế hai chiều có ích theo hướng RAG đến gợi ý nhưng làm giảm truy hồi theo hướng ngược lại, và khi huấn luyện chung thì mô hình học thuộc. Em nêu cả con số 0,87 của pilot và lý do không dùng nó, để cô thấy em phân biệt được điểm cao do đánh giá vòng tròn."*

### Slide 23. Hiểu truy vấn và xếp hạng lại trên điện thoại [dự phòng]
> **Không còn trên slide** (đã gộp vào slide 27). Giữ nguyên bên dưới để trả lời nếu cô hỏi sâu.

**Nội dung slide:**
- Trên bộ kiểm tra điện thoại, **P@10:** BM25 0,428; hybrid 0,569; viết lại truy vấn + kiểm ràng buộc (guard) 0,928.
- **Cảnh báo:** nhãn liên quan tự động và guard đều dựa vào cùng trường metadata, nên kết quả chủ yếu đo **tính nhất quán** của pipeline với nguồn có cấu trúc; một số chỉnh sửa làm sau khi xem test, nên là **kết quả phát triển và hồi quy**, không phải xác nhận độc lập khả năng hiểu ngôn ngữ.
- Kiểm tra trạng thái hội thoại: thay hãng, thay dung lượng, phủ định, đặt lại, tham chiếu danh sách; phạm vi là tính đúng chức năng, chưa đo mức hài lòng.

**Lời nói:** *"Con số 0,928 trông ấn tượng nhưng em không dùng nó làm bằng chứng, vì nhãn và bộ kiểm cùng nguồn."*

### Slide 24. Độ trễ và chi phí trong nghiên cứu [dự phòng]
> **Không còn trên slide** (đã gộp vào slide 27). Giữ nguyên bên dưới để trả lời nếu cô hỏi sâu.

**Nội dung slide:** Electronics, CPU hai luồng, 12 truy vấn validation, trung vị từng pha: tìm kiếm với vector truy vấn lưu sẵn **41,4 ms**; mã hóa chữ **33,8 ms**; mã hóa ảnh **54,8 ms**; xếp hạng có nền **2,9 ms**. Các pha đo riêng nên không cộng thành thời gian đầu-cuối; thời gian trên web ở slide 44.

### Slide 25. Ví dụ xuyên suốt với số thật [A B C]
**Nội dung slide:** truy vấn "điện thoại màu tím dưới 20 triệu" trên 125 bài minh họa.
- Điều kiện: ngành = điện thoại; màu = tím; giá ≤ 20.000.000 đ. Điều kiện ngành giữ lại 53 bài. Tham số: k0 = 60, trọng số 1; 1; 0,5, a = 0,2; b = 0,1; c = 0,8, BM25 k1 = 1,2, b = 0,75; RRF lớn nhất = 2,5/61 = 0,040984.

| Bài | BM25 hạng (điểm) | Chữ hạng (cosine) | Ảnh hạng (cosine) | RRF | RRF/max |
|---|---|---|---|---|---|
| #81 iPhone 14 tím | 6 (1,930) | 4 (0,482) | 5 (0,262) | 0,038469 | 0,9386 |
| #92 iPhone 14 tím | 3 (2,153) | 16 (0,432) | 1 (0,266) | 0,037228 | 0,9084 |
| #91 iPhone 14 tím | 2 (2,181) | 19 (0,425) | 2 (0,264) | 0,036852 | 0,8992 |
| #206 TCL 20 SE | 1 (3,794) | 1 (0,585) | 40 (0,237) | 0,037787 | 0,9220 |
| #80 iPhone 14 xanh | 24 (0,020) | 7 (0,466) | 13 (0,253) | 0,033679 | 0,8218 |

Ví dụ #81: 1/(60+6) + 1/(60+4) + 0,5/(60+5) = 0,038469.

| Bài | Ngành | Màu tím | Giá | Điểm cuối | Hạng cuối |
|---|---|---|---|---|---|
| #81 | thỏa | thỏa | thỏa | 0,9386 + 3×0,2 = 1,5386 | 1 |
| #206 | thỏa | **chưa rõ** (không ghi màu) | thỏa | 0,9220 + 2×0,2 − 0,1 = 1,2220 | 6 |
| #80 | thỏa | **vi phạm** (máy xanh) | thỏa | 0,8218 + 2×0,2 − 0,8 = 0,4218 | 29 |

Trong 53 bài: 5 bài thỏa mọi điều kiện, 23 bài còn điều chưa rõ, 25 bài vi phạm. Bài #206 đứng đầu hai kênh nhưng xuống hạng 6 vì không xác nhận được màu; bài #80 sai màu xuống hạng 29 **mà không bị loại**.
**Hình:** `docs/hinh/so_do/2_tro_ly.png`. **Chạy lại trên Kaggle:** notebook mục D5 và D6 (slide 42).
**Lời nói:** *"Ví dụ này cho thấy cả pipeline với số thật. Bài #206 đứng đầu hai kênh nhưng không ghi màu nên chỉ xếp hạng sáu; bài #80 sai màu thì xuống hạng 29 nhưng vẫn hiện, kèm nhãn. Đó là điểm khác với lọc cứng."*

### Slide 26. Mã giả và lựa chọn tham số [A]
**Nội dung slide:** mã giả một lượt phục vụ (xem mục 2.8.1 của quyển báo cáo): hiểu truy vấn → giữ ngành hàng → ba kênh → RRF → kiểm ràng buộc → cộng, trừ điểm → xếp hạng → sinh có viện dẫn. Bảng tham số:

| Tham số | Giá trị | Cách chọn | Độ nhạy đã đo |
|---|---|---|---|
| k0 của RRF | 60 | theo tài liệu | k0 = 10, 30, 60, 100: NDCG@10 0,119; 0,121; 0,123; 0,117 |
| Trọng số kênh (2.6) | 1; 1; 0,5 | đặt trước | chưa đo |
| Trọng số kênh (2.7) | 2; 0; 0,25 | validation, lưới {0; 0,25; 0,5; 1; 2} | Recall từng kênh |
| k1, b của BM25 (2.7) | 1,5; 0,9 | validation, 20 cấu hình | chưa trình bày |
| a, b, c của C1 | 0,2; 0,1; 0,8 | validation | triệt tiêu ở 2.7.2; **cả ba ở mép lưới** |
| η (prior gợi ý vào truy hồi) | 0,2 | đặt trước | chưa đo |
| Nhiệt độ GCL, dropout cạnh, λ | 0,2; 0,2; 0,05 | đặt trước | chưa đo |
| Chiều embedding, số lớp, tốc độ học | xem Phụ lục D | validation (2.7) | đã đo |

**Lời nói:** *"Em phân biệt rõ tham số chọn bằng dữ liệu và tham số đặt trước. Những tham số ghi 'chưa đo' là hạn chế: em không kết luận được chúng có phải giá trị tốt."*

### Slide 27. Tổng hợp: đề xuất nào lên web, đề xuất nào bỏ [A B C]

| Đề xuất | Kết quả theo tiêu chí đặt trước | Trên web |
|---|---|---|
| **C1** chấm ràng buộc mềm | **Đạt** so với BM25 và hybrid; không hơn lọc cứng chặt | **Có** |
| **C2** hợp nhất thích ứng | **Không đạt** | Không (dùng trọng số cố định) |
| **C3** sản phẩm mới | **Không đạt** (hơn phổ biến, chưa hơn hồ sơ nội dung) | Không |
| **C5** cổng theo ngành | **Không đạt** | Không |
| **Co-Guiding** (gợi ý và RAG hỗ trợ nhau) | Chưa có bằng chứng có ích | Không |

**Yêu cầu của cô "ít nhất hai đề xuất vượt baseline mạnh nhất" chưa đáp ứng.** Nguyên nhân phân tích được: dữ liệu thưa; test nhỏ; mô hình học chỉ ngang phổ biến. Em **không chỉnh tham số trên test** để làm đẹp số.
**Quyết định:** C1 đưa lên web. Mô hình đồ thị bỏ khỏi web, web dùng hồ sơ nội dung (slide 37).
**Lời nói:** *"Một đề xuất đạt và ba không đạt. Em báo cáo đúng như vậy. Khi dữ liệu thưa, mô hình học phức tạp không hơn cách đơn giản, nên web giữ cách đơn giản có kiểm chứng."*

---

# PHẦN IV. CHƯƠNG 3: HỆ THỐNG WEB

### Slide 28. Yêu cầu, chức năng, ca sử dụng [A B]
**Nội dung slide:** bốn nhóm chức năng.
- **Mạng xã hội:** đăng ký OTP, hồ sơ, theo dõi, bạn bè, chặn, đánh giá sao, nhóm, bình luận, thả tim, lưu, chia sẻ.
- **Thương mại:** đăng, sửa, xóa bài, ảnh, đánh dấu đã bán, ngành hàng, hãng, dòng máy, tin nhắn thời gian thực, thông báo.
- **AI:** trợ lý mua sắm (lời thường, ảnh, trích tài liệu hướng dẫn), "Gợi ý cho bạn" trên bảng tin, gợi ý giá, cảnh báo tin.
- **Quản trị:** khóa người dùng và nhóm, xử lý báo cáo, quản lý ngành hàng, hãng, dòng máy, tài liệu tri thức, thống kê, nhật ký thao tác.

**Hình:** `docs/hinh/so_do/9_chuc_nang_he_thong.png`, `docs/hinh/bao_cao/chuong3/uc_tong_quat.png`, `docs/hinh/bao_cao/chuong3/uc_tro_ly.png`; phân tích tĩnh: `docs/hinh/bao_cao/chuong3/lop_phan_tich.png`; phân tích động: `docs/hinh/bao_cao/chuong3/tt_hoi_tro_ly_phan_tich.png`.
**Lời nói:** *"Hệ thống là một sàn đầy đủ, không chỉ phần AI. Em phân tích yêu cầu bằng ca sử dụng, phân tích tĩnh bằng lớp phân tích và phân tích động bằng sơ đồ tuần tự cho luồng hỏi trợ lý."*

### Slide 29. Kiến trúc, công nghệ, cấu trúc dự án [A B C]
**Nội dung slide:**
- **Trình duyệt:** React 18, Vite 5; HTTPS cho API, WebSocket (STOMP) cho tin nhắn và thông báo.
- **Backend:** Spring Boot 3.5, Java 21; PostgreSQL 16 (14 bản di trú Flyway); cổng 8080 (API), 8081 (giám sát).
- **Dịch vụ AI:** FastAPI (8001), SQLite riêng, mô hình mã hóa cục bộ; gọi mô hình ngôn ngữ ngoài (DeepSeek). Backend gọi qua API nội bộ có khóa `X-AI-Token`, thời gian chờ ngắn; AI lỗi thì web vẫn chạy.
- **Docker Compose:** `postgres`, `mailpit`, `ai-service`, `app`.

| Thư mục | Nội dung |
|---|---|
| `webapp/frontend` | React; trang `Feed`, `Search`, `AiAssistant`, `PostForm`, `Messages`, `Groups`, `Admin`... |
| `webapp/backend` | module `auth`, `user`, `social`, `group`, `post`, `feed`, `comment`, `messaging`, `notification`, `rating`, `report`, `ai`, `admin`, `catalog`, `upload`, `common` |
| `webapp/ai-service` | `search/`, `assistant/`, `recommend/`, `listing/`, `config/`, `main.py`, `store.py`, `settings.py` |
| `rag/`, `pricing/` | mã nghiên cứu và mã định giá |
| `docs/` | báo cáo, hình `docs/hinh`, notebook `docs/kaggle_demo` |

**Hình:** `docs/hinh/so_do/7_kien_truc_he_thong.png`, `docs/hinh/bao_cao/chuong3/kien_truc.png`.
**Lời nói:** *"Dịch vụ AI tách riêng sau máy chủ nghiệp vụ để thay mô hình mà không đụng phần sàn, và để web vẫn chạy khi AI lỗi. Dự án có ba phần: web, mã nghiên cứu và mã định giá."*

### Slide 30. Pipeline duy nhất của hệ thống [A B C]
**Hình:** `docs/hinh/so_do/6_pipeline_tong_the.png` (chiếu, dùng chuột chỉ).
**Lời nói:** *"Đây là một pipeline duy nhất, bốn tầng. Tầng 1 chuẩn bị offline trên Kaggle. Tầng 2 nạp dữ liệu: web gửi bài, tài liệu và sự kiện qua API nội bộ, dịch vụ lập chỉ mục vector và lưu vào `store.py`. Tầng 3 phục vụ, ba khối: xanh lá là tìm kiếm và trợ lý, tím là hệ gợi ý, hồng là định giá và cảnh báo. Tầng 4 là đầu ra: khung chat, mục 'Gợi ý cho bạn', form đăng bài. Khối nét đứt, hợp nhất ứng viên của tìm kiếm và gợi ý, em chưa làm."*

### Slide 31. Cơ sở dữ liệu [A B]
**Nội dung slide:**
- **PostgreSQL (nghiệp vụ):** `users`, `posts`, `post_images`, `categories`, `brands`, `product_models`, `groups`, `group_members`, `comments`, `saved_posts`, `post_reactions`, `post_sales`, `knowledge_documents`, `ai_conversations`, `ai_turns`, ... (14 bản di trú).
- **SQLite của dịch vụ AI (`store.py`):**

| Dạng dữ liệu | Bảng | Dùng cho |
|---|---|---|
| Bản ghi bài đăng (JSON, thông số) | `posts` | kiểm điều kiện, trả lời |
| **Vector** chữ 384, vector ảnh 512 | `post_vectors` | kênh vector, gợi ý |
| Phiên bản lập chỉ mục | `post_index_versions` | biết bài nào cần lập lại |
| Văn bản (chỉ mục BM25) | `documents`, `document_passages` | tài liệu hướng dẫn |
| Chuỗi sự kiện | `events`, `searches` | hồ sơ sở thích |
| Điều kiện theo phiên chat | `sessions` | nhớ điều kiện |
| Hạn mức gọi mô hình | `llm_daily_requests` | giới hạn 300 lượt mỗi ngày |

**Hình:** `docs/hinh/bao_cao/chuong3/csdl.png`.
**Lời nói:** *"Có hai kho: PostgreSQL cho nghiệp vụ và SQLite riêng của dịch vụ AI chứa nhiều dạng: bản ghi, vector chữ và ảnh, chỉ mục chữ, chuỗi sự kiện. Phần đồ thị em đã thảo luận với cô và bỏ."*

### Slide 32. Nhiều mô hình, đầu ra khác nhau, gộp ở đâu [A B]

| Mô hình | Dữ liệu vào | Đầu ra | Gộp ở |
|---|---|---|---|
| MiniLM `paraphrase-multilingual-MiniLM-L12-v2` | chữ của bài, câu hỏi | vector 384 | bảng "vector chữ" |
| CLIP `clip-ViT-B-32` | ảnh bài (tối đa 4), ảnh người dùng gửi | vector 512 | bảng "ảnh người dùng" |
| CLIP đa ngữ `clip-ViT-B-32-multilingual-v1` | câu hỏi chữ | vector 512 (cùng không gian ảnh) | bảng "vector ảnh" |
| BM25 (tự cài) | chữ + dòng thông số | điểm từ khóa | bảng "BM25" |
| DeepSeek (hiểu câu) | câu hỏi + điều kiện trước | JSON: ngành, hãng, giá, nhu cầu, ý định | bước hiểu câu hỏi |
| DeepSeek (viết câu) | kết quả đã xếp | câu trả lời | bước tạo câu trả lời |
| CatBoost (mỗi ngành một mô hình) | đặc trưng tin đăng | giá, khoảng giá | form đăng bài |

**Hình:** `docs/hinh/so_do/6_pipeline_tong_the.png`.
**Lời nói:** *"Các mô hình cho đầu ra rất khác nhau: vector, điểm từ khóa, JSON, câu chữ, con số giá. Chỗ gộp là hai bước: RRF gộp các bảng xếp hạng thành một, rồi chấm C1 gộp thêm kết quả kiểm từng điều kiện."*

### Slide 33. Tích hợp web và dịch vụ AI: luồng dữ liệu [A B]
**Nội dung slide:** năm luồng.
1. **Đồng bộ bài đăng:** người bán tạo, sửa, ẩn, xóa bài → `PostService` ghi PostgreSQL → sau khi commit phát `PostChangedEvent` → `AiEventForwarder` (**một luồng nền**, hàng đợi 1.000) → `AiIndexService.syncPost` đọc bài đủ điều kiện công khai → `PUT /v1/posts/{id}` (còn đủ điều kiện) hoặc `DELETE` (ẩn, đã bán, nhóm kín, tác giả bị khóa) → dịch vụ AI lưu bài, mã hóa chữ và tối đa 4 ảnh, lưu vector. Đọc và ghi tuần tự để bản dựng lại không ghi đè sự kiện mới. Lập chỉ mục lại toàn bộ: quản trị viên (hạn mức 3 lần mỗi giờ).
2. **Sự kiện hành vi:** xem, thích, lưu, nhắn → sự kiện tương tác sau commit → `POST /v1/events` → bảng `events` → hồ sơ sở thích.
3. **Chat:** trình duyệt → backend `/api/v1/ai/chat` (hạn mức 10 lần mỗi phút, hội thoại phát về từng đoạn qua `StreamingResponseBody`) → `POST /v1/chat` của dịch vụ AI → backend **lọc lại kết quả theo quyền xem** (`AiPostFilter`), lưu lượt hội thoại hoàn chỉnh (`ai_conversations`, `ai_turns`) → trình duyệt.
4. **Bảng tin trộn gợi ý:** mỗi lần tải một cuộc gọi tới `/v1/recommendations` với thời gian chờ 0,3 giây kết nối và 0,8 giây đọc, **lưu tạm 60 giây** (Caffeine); `FeedBlender` trộn mẫu `NCCNCCNCCN` (4 bài theo thời gian, 6 bài gợi ý nội dung mỗi 10 bài).
5. **Khi AI lỗi:** thời gian chờ ngắn, bài vẫn đăng được, bảng tin chỉ còn bài theo thời gian, chat trả lời mẫu; quản trị viên lập chỉ mục lại sau.

**Hình:** `docs/hinh/bao_cao/chuong3/tt_dong_bo_chi_muc.png`, `docs/hinh/bao_cao/chuong3/tt_chat_thiet_ke.png`, `docs/hinh/bao_cao/chuong3/tt_hoi_tro_ly_phan_tich.png`.
**Lời nói:** *"Chương ba là tích hợp. Có năm luồng. Luồng đồng bộ bài đăng chạy nền sau khi commit nên đăng bài không bị chậm vì AI. Chat phát về từng đoạn, và kết quả của AI luôn được backend lọc lại theo quyền xem, nên bài của nhóm kín hay người bị khóa không lộ ra qua trợ lý. Bảng tin gọi AI với thời gian chờ chưa đến một giây để không làm chậm trang chủ."*

### Slide 34. Lập chỉ mục và tìm kiếm trong web (module) [A]
**Nội dung slide:**
- **Đoạn chữ của bài** (`search/embeddings.py`, `document_text`): tiêu đề, hãng, mẫu máy, dòng thông số (`search/spec_text.py`), mô tả, ngành hàng. **92%** mô tả vẫn được mô hình đọc.
- **Bốn kênh** (`search/retrieval.py`): BM25 (1), vector chữ (1), vector ảnh từ chữ (0,5), ảnh người dùng gửi (1).
- **RRF** (`search/ranking.py`): cộng điểm theo hạng của từng kênh (hệ số 60), kênh quan trọng hơn nhân nặng hơn; sâu kênh 100.
- **Phiên chat** (`search/follow_up.py`, `store.py`): câu ngắn được tìm cùng văn bản mô tả lượt trước; điều kiện cộng dồn và có thể bỏ từng nhóm.

**Hình:** `docs/hinh/so_do/1_lap_chi_muc.png`, `docs/hinh/so_do/2_tro_ly.png`.

### Slide 35. 58 nhu cầu và danh mục 189 mẫu máy [A B C]
**Nội dung slide:**
- **58 nhu cầu** (`config/needs.json`, `search/needs.py`): mỗi nhu cầu đổi thành điều kiện trên thông số có sẵn, có mức kiểm chứng (có nguồn, một phần, chưa có nguồn, không áp dụng). Ví dụ: "màn hình đẹp" → loại màn hình OLED; "pin trâu" → pin từ 5.000 mAh; "chơi game" (laptop) → RAM từ 16 GB, chip bậc 4, card rời; "chống ồn" (tai nghe).
- **Danh mục mẫu máy** (`config/catalog/`, `search/catalog.py`): 107 điện thoại, 38 laptop, 44 tai nghe, mỗi mẫu có đường dẫn nguồn và ngày tra. Nhận mẫu bằng hãng, mẫu máy và tiêu đề; biến thể không có trong danh mục (Pro, Max, Ultra) **không bị nhầm** với mẫu cơ bản. Bài thiếu thông số thì lấy từ danh mục, đánh dấu `basis: "catalog"`, câu trả lời nói "theo thông số hãng cho mẫu này". Thông số người bán ghi luôn được ưu tiên; giá trị không có nguồn để trống.
- **Nguồn:** Wikipedia, trang thông số của Apple, Microsoft, ASUS và trang cửa hàng (Thế Giới Di Động, CellphoneS); chưa đối chiếu hết với trang hãng.

**Hình:** `docs/hinh/danh_muc_do_phu.png`.
**Lời nói:** *"Người dùng ít khi biết thông số, nên em làm hai bảng: nhu cầu thành điều kiện, và danh mục mẫu máy để điền thông số người bán bỏ sót. Giá trị nào không có nguồn thì để trống, không điền theo trí nhớ."*

### Slide 36. Trợ lý: mô hình đọc trước, phiên, kiểm tra [A B]
**Nội dung slide:**
- **Mô hình đọc câu trước** (trước đây luật chạy trước, nếu luật sai thì mất thông tin ngay từ đầu): trả JSON gồm ngành, hãng, hãng loại trừ, màu, màu loại trừ, giá, RAM, bộ nhớ, màn hình, sức khỏe pin, chống ồn, không dây, nhu cầu, câu tìm, ý định (tìm hàng hay hỏi hướng dẫn), có bỏ điều kiện trước hay không.
- **Mã kiểm lại từng trường:** hãng và màu phải có trong câu; số trong giới hạn; mã nhu cầu thuộc `needs.json`; chỗ bỏ điều kiện thuộc tập đã biết. Lỗi, hết hạn mức hoặc quá giờ thì quay về luật.
- **Phiên:** model nhìn điều kiện trước đó; "bỏ tiêu chí chơi game, vẫn giữ giá" chỉ bỏ nhóm game; "tôi đổi ý" bỏ hết. Câu hướng dẫn chuyển sang trả lời từ tài liệu.
- **Giới hạn:** chỉ chat dùng bước này; `/v1/search` và `/v1/searches` dùng luật.

**Hình:** `docs/hinh/so_do/2_tro_ly.png`.

### Slide 37. Hệ gợi ý trên web [A B C]
**Nội dung slide:**
- **Hồ sơ sở thích** (`recommend/interest.py`, `recommend/recommender.py`): tổng có trọng số của vector các bài đã tương tác (xem 1, thích 2, lưu 3, nhắn tin 4; thêm 5 lần tìm gần nhất); tối đa 50 sự kiện gần nhất.
- **Giảm dần theo thời gian:** `history_half_life` = 20: cứ 20 sự kiện mới hơn thì trọng số giảm một nửa.
- **Chấm điểm bài chưa xem:** độ giống hồ sơ + 0,3 × loại hàng + 0,4 × gần cấu hình, giá + 0,3 × khớp lần tìm. Bài chưa có vector xếp sau, so theo loại hàng và hãng.
- **Đa dạng hóa MMR** (`diversity` = 0,7): bài quá giống bài đã chọn bị đẩy xuống; mỗi mẫu máy đưa một bài trước; mỗi gợi ý kèm lý do.
- **Bảng tin:** 10 bài mỗi trang, 4 theo thời gian và 6 gợi ý; khách chưa đăng nhập chỉ thấy bài theo thời gian; chưa có lịch sử thì hiện bài mới nhất.
- **Không đưa lên web:** mô hình đồ thị (đã thảo luận với cô).

**Hình:** `docs/hinh/so_do/4_goi_y_bai.png`.
**Lời nói:** *"Hệ gợi ý trên web phục vụ sở thích lâu dài: hồ sơ là tổng vector các bài đã tương tác, trọng số giảm dần theo thời gian nên sở thích mới lấn dần sở thích cũ. Phần đo hiệu quả ở slide 46."*

### Slide 38. Định giá và cảnh báo [A B]
**Nội dung slide:** `listing/listing_features.py` (rút đặc trưng giống lúc huấn luyện) → `listing/price.py` (CatBoost cho laptop và tai nghe, trung vị máy tương tự cho điện thoại) → giá, khoảng giá (phân vị 20% và 80% của sai số validation), sai số đã đo, số tin cùng dòng. **Không đủ thông tin thì không đưa số** (không nhận ra dòng máy và thiếu hãng hoặc phần lớn thông số). Cảnh báo bằng luật viết tay (`listing/listing_warnings.py`): số ghi trong tiêu đề ngoài khoảng thường gặp, khác ô thông số, giá lạ; hiện dòng "cần kiểm tra lại", **không đổi thứ hạng, không ẩn bài**. Gợi ý không lưu vào bài, không tự điền giá.
**Hình:** `docs/hinh/so_do/5_goi_y_gia.png`, `docs/hinh/so_do/3_canh_bao.png`; ảnh cũ: `docs/hinh/man_hinh_cu/goi_y_gia.png`.

### Slide 39. Quản trị [A]
**Nội dung slide:** khóa và mở khóa người dùng, khóa nhóm; xử lý hoặc từ chối báo cáo vi phạm (kèm ảnh); quản lý ngành hàng, hãng, dòng máy; **quản lý tài liệu tri thức** cho trợ lý (thêm, sửa; lập lại chỉ mục khi đổi); lập chỉ mục lại bài đăng (hạn mức 3 lần mỗi giờ); thống kê; **nhật ký thao tác quản trị** (`admin_audit_logs`).
**Lời nói:** *"Trang quản trị là nơi nhóm kiểm soát nội dung và tri thức của trợ lý: tài liệu hướng dẫn mà trợ lý trích dẫn do quản trị viên quản lý, và mọi thao tác quản trị đều ghi nhật ký."*

### Slide 40. Bảo mật và các cơ chế liên quan [A B]

| Nhóm | Cơ chế |
|---|---|
| Xác thực | Mật khẩu BCrypt (hệ số 10); JWT truy cập 15 phút; refresh token 7 ngày lưu mã băm SHA-256, xoay vòng, dùng lại token cũ thì thu hồi mọi phiên; phiên không trạng thái; cookie refresh đặt Secure |
| Đăng ký | OTP 6 số lưu HMAC-SHA256, hết hạn 5 phút, tối đa 5 lần thử, gửi lại sau 60 giây |
| Chống dò | Sai mật khẩu 5 lần thì khóa 15 phút |
| Phân quyền | `/api/v1/admin/**` chỉ ADMIN; người dùng chỉ sửa dữ liệu của mình; CORS chỉ cho nguồn cấu hình; CSRF tắt vì dùng token |
| Giới hạn tốc độ | Đăng nhập 10 lần mỗi phút; mỗi thao tác một hạn mức (chat AI 10 lần mỗi phút, đăng bài 20 lần mỗi giờ, báo cáo 10 lần mỗi giờ...); trả 429 kèm `Retry-After` |
| Riêng tư | Người khác mở hội thoại của bạn nhận 404; kết quả AI được lọc lại theo quyền xem; ảnh người dùng gửi cho trợ lý không được lưu |
| Tệp tải lên | Chỉ JPEG, PNG, WEBP, tối đa 5 MB; kiểm tra mã nhận dạng tệp; chống ảnh bom điểm ảnh; mã hóa lại ảnh, bỏ EXIF và GPS, không giữ tệp gốc |
| Dịch vụ AI | Chỉ nhận yêu cầu có khóa `X-AI-Token`, so sánh theo thời gian không đổi; hạn mức 300 lượt gọi mô hình mỗi ngày |
| Cấu hình | Môi trường prod không khởi động nếu còn secret JWT, OTP, mật khẩu admin hoặc token AI mặc định, hoặc cookie không Secure |
| Kiểm soát | Chặn người dùng, báo cáo vi phạm, nhật ký thao tác quản trị |
| Ổn định | AI lỗi thì web vẫn chạy; thời gian chờ ngắn cho bảng tin (0,8 giây), dài hơn cho chat (20 giây); giám sát qua cổng riêng 8081 |

**Hình:** `docs/hinh/so_do/8_bao_mat.png`.
**Lời nói:** *"Bảo mật em chia ba lớp: xác thực và phiên, phân quyền và chống lạm dụng, dữ liệu và tệp. Hai điểm liên quan AI: dịch vụ AI chỉ nhận yêu cầu có khóa nội bộ, và kết quả của AI luôn được backend lọc lại theo quyền xem."*
**Thành thật:** chưa có kiểm thử xâm nhập độc lập; rate limit, cache và WebSocket nằm trong bộ nhớ nên mới chạy một máy chủ.

### Slide 41. Triển khai và kiểm thử [A B]
**Nội dung slide:**
- **Môi trường:** Windows 10, 4 luồng xử lý, **không GPU**, Docker Desktop. Chạy: `cd webapp/backend && SPRING_PROFILES_ACTIVE=dev,demo docker compose up -d --build`; `cd ../frontend && npm install && npm run dev` (cổng 3000).
- **Dữ liệu demo:** tài khoản và bài mẫu do `DemoDataSeeder` tạo; thêm 72 bài có ảnh sản phẩm thật từ Amazon Reviews 2023 bằng `webapp/scripts/seed_demo_listings.py` (ghi rõ là bài minh họa); chỉ mục hiện có 125 bài.
- **Kiểm thử tự động:**

| Phần | Công cụ | Kết quả |
|---|---|---|
| Máy chủ nghiệp vụ | JUnit 5, Testcontainers | **244 bài đạt, 0 lỗi** (đo ngày 06/12/2026, `./mvnw -o test`, 2 phút 21 giây) |
| Dịch vụ AI | unittest, bộ mã hóa, mô hình ngôn ngữ và mô hình giá giả | **157 bài đạt** (đo ngày 05/12/2026) |
| Hệ thống đầu cuối | `webapp/scripts/e2e_check.py` | **10/10 kịch bản đạt** |
| Giao diện | vite build | biên dịch được; chưa có kiểm thử tự động giao diện |

**Lời nói:** *"Kiểm thử gồm ba lớp: kiểm thử đơn vị và tích hợp, kiểm thử đầu cuối trên hệ thống đang chạy, và kiểm thử chức năng nghiệp vụ. Giao diện mới được biên dịch, chưa có kiểm thử tự động, em nêu là hạn chế."*

### Slide 42. Notebook Kaggle và giải thích code [A B]
**Nội dung slide:** một notebook, chạy từ trên xuống, mỗi khối in input và output; **mang đúng mã `ai_service` của web lên Kaggle** (bộ dữ liệu `techswap-demo-ai`), dữ liệu là 16 bài mẫu nhóm soạn, chưa có khóa mô hình nên chat trả lời theo mẫu.

| Mục | Hàm chính | Giải thích |
|---|---|---|
| A | `download_models`, `main.create_app()`, `TestClient` | Ghim phiên bản 3 mô hình, bật dịch vụ ngay trong notebook, không mở cổng mạng |
| B1 | `open_image`, `LocalEncoder.embed_image` | Ảnh → 224×224 → CLIP → 512 số |
| B2 | `document_text`, `embed_document` | Bài → đoạn chữ → MiniLM → 384 số |
| B3, B4 | cosine, `embed_image_query` | Độ giống; chữ thành vector cùng không gian ảnh |
| C | `PostPayload.is_indexable`, `Embeddings.put_post` | Lập chỉ mục khi đăng bài |
| D1 | `parse_constraints` | Luật tách điều kiện (dự phòng) |
| D3, D4 | `BM25Retriever.search`, `VectorRetriever.search` | Hai loại kênh |
| D5, D6 | `rank_posts`, `check_constraint` | RRF và C1: **ví dụ xuyên suốt ở slide 25** |
| E | `small_talk`, `is_question`, `find_passages`, `Store.merge_constraints` | Định tuyến và phiên chat |
| **E0** | `build` | Mô hình đọc, mã kiểm lại: đưa JSON sai cố ý (hãng không có trong câu, RAM 9999, nhu cầu lạ) |
| **E1** | `needs`, `catalog.match`, `check_constraint` | Bảng nhu cầu và danh mục mẫu máy |
| E2 | `Embeddings.embed_photo`, `main._rank` | Tìm bằng ảnh |
| F | `ContentRecommender.recommend`, `Interest.alike` | Hồ sơ, giảm dần, MMR |
| G, H | `PriceEstimator.estimate`, `listing_warnings` | Giá và cảnh báo |

**Tệp:** bản đã chạy xem được trên GitHub `docs/kaggle_demo/techswap-tinh-nang-ai_da_chay.ipynb`; nguồn `docs/kaggle_demo/notebook_nguon.py`; dựng lại `docs/kaggle_demo/dung_notebook.py`. Notebook Kaggle riêng tư: `lvnb22dccn214/techswap-tinh-nang-ai`.
**Lời nói:** *"Chỉ có một notebook. Nó không viết lại mã mà mang đúng mã dịch vụ AI của web lên Kaggle, chạy từng bước, in đầu vào và đầu ra. Mục E0 cho thấy mô hình ngôn ngữ chỉ đề xuất, còn mã quyết định giữ phần nào."*

### Slide 43. Demo trực tiếp, dữ liệu giả lập [A B C]
**Nội dung slide:** "125 bài đăng giả lập (53 điện thoại, 48 laptop, 24 tai nghe)". Thứ tự:
1. "xin chào" → câu cố định, không tìm.
2. "điện thoại màn hình đẹp" → Galaxy A54, S23, iPhone 14, nhãn "theo thông số công bố".
3. "máy chơi game khỏe dưới 20 triệu" → thẻ điều kiện, rê chuột thấy "Từ nhu cầu".
4. "bỏ tiêu chí chơi game, vẫn giữ giá" → chỉ bỏ nhóm game.
5. "mua máy cũ cần lưu ý gì" → trả lời từ tài liệu hướng dẫn.
6. Gửi một ảnh điện thoại → tìm bằng ảnh.
7. Thả tim vài laptop, **chờ khoảng 60 giây**, mở bảng tin → "Gợi ý cho bạn".
8. Đăng bài, bấm "Gợi ý giá".
9. Trang quản trị → tài liệu tri thức.

**Lời nói:** *"Dữ liệu là dữ liệu giả lập như cô cho phép, nhưng mã chạy là mã thật."* Nếu mạng lỗi dùng video quay sẵn. **Ảnh chụp:** `docs/hinh/man_hinh_cu/` (cũ) hoặc chụp mới vào `docs/hinh/man_hinh/`.

---

# PHẦN V. ĐÁNH GIÁ HỆ THỐNG

Cách đo, tập lệnh và kết quả gốc: `webapp/docs/DANH_GIA_THUC_NGHIEM.md`, `webapp/docs/ket_qua/`.

### Slide 44. Hiệu năng và kiểm thử hệ thống [A B]
- **Kiểm thử hệ thống:** 10/10 kịch bản đạt (tìm theo màu, RAM và giá; từ chối hàng sàn không bán; nhớ điều kiện giữa hai lượt; chào hỏi; trả lời hướng dẫn kèm nguồn; hội thoại người khác nhận 404; thả tim; bảng tin có gợi ý; gợi ý giá).
- **Thời gian tìm** (25 lần qua backend, kho 125 bài, hai lần đo cùng ngày): trung vị 0,17 và 0,25 giây; p95 0,24 và 0,39 giây; lớn nhất 0,27 và 0,45 giây. Gợi ý giá trung vị 0,03 đến 0,05 giây. Quyển báo cáo ghi trung vị 0,13 giây, p95 0,56 giây (đo trước).
- **Chat đầy đủ** (18 yêu cầu, gồm hai lần gọi mô hình ngôn ngữ): trung vị **2,29 giây**, p95 6,18 giây.
- **Lập chỉ mục lại 125 bài:** 4 đến 31 giây (khi mô hình đã nạp); báo cáo ghi 66 giây khi mã hóa lại toàn bộ. **Bộ nhớ dịch vụ AI:** khoảng 1,2 đến 1,8 GB.
- **Hạn chế:** một máy, kho nhỏ; BM25 và so khớp vector quét toàn bộ chỉ mục nên thời gian tăng gần tuyến tính theo số bài; dữ liệu lớn cần chỉ mục đảo và chỉ mục vector xấp xỉ; chưa đo tải nhiều người dùng.

### Slide 45. Độ phủ danh mục mẫu máy [A B]
Đo trên 125 bài (`danh_muc_phu.json`): điện thoại 25/53 (47%), laptop 17/48 (35%), tai nghe 0/24 (0%), tất cả 42/125 (34%). Thông số điền thêm được (số bài có giá trị, trước → sau): loại màn hình 0 → 30; tần số quét 0 → 30; pin điện thoại 5 → 25; công suất sạc 0 → 18; camera chính 0 → 23; pin laptop 0 → 11; cân nặng laptop 0 → 7. Ví dụ: "điện thoại màn hình đẹp" nay trả Galaxy A54, S23, iPhone 14 (OLED) kèm nhãn nguồn.
**Hạn chế:** tai nghe trong kho demo là mẫu lạ; nguồn chưa đối chiếu hết với trang hãng.
**Hình:** `docs/hinh/danh_muc_do_phu.png`.

### Slide 46. Gợi ý: mô phỏng người dùng giả lập [A B C]
- **Mục tiêu:** kiểm cơ chế giảm dần và đa dạng hóa của hệ gợi ý trên web (vì sàn chưa có người dùng thật).
- **Cách đo:** 300 người dùng giả lập (5 hạt × 60), 125 bài, 6 khẩu vị (ngành + dải giá); chạy trên bản sao kho. Hai kịch bản: sở thích ổn định; sở thích đổi giữa chừng (12 hành vi khẩu vị A, rồi 5 hành vi khẩu vị B, cần tìm 4 bài của B). Chỉ số Hit@10, Recall@10, độ đa dạng ILD@10, số hãng; khoảng tin cậy bootstrap 95%, so cặp.

| Phương pháp | Hit@10 ổn định | Hit@10 đổi sở thích |
|---|---|---|
| Ngẫu nhiên | 0,297 | 0,353 |
| Phổ biến | 0,303 | 0,307 |
| Không giảm dần, không đa dạng | 0,943 | 0,400 |
| Giảm dần | 0,940 | 0,467 |
| **Bản trên web (giảm dần + đa dạng)** | 0,943 | **0,470** |

- **Giảm dần giúp khi sở thích đổi:** +0,067 Hit@10 ([+0,037; +0,097], có ý nghĩa); không hại khi ổn định (−0,003).
- **Đa dạng hóa:** tăng rất ít (ILD +0,006; số hãng +0,16), không làm giảm Hit@10.
- **Hạn chế quan trọng:** khẩu vị giả lập trùng với hai đặc trưng bộ gợi ý có dùng (loại hàng, giá), nên điểm tuyệt đối 0,94 **thiên về có lợi**; chênh lệch giữa các cấu hình đáng tin hơn. Không thay cho người dùng thật. Trên Amazon, hồ sơ nội dung chưa hơn phổ biến (slide 20).
**Hình:** `docs/hinh/goi_y_mo_phong.png`.

### Slide 47. Kiểm tra câu trả lời của trợ lý [A B]
- **Mục tiêu:** trong phần sinh của RAG, bao nhiêu câu do mô hình viết qua bước kiểm tra, bao nhiêu phải quay về câu mẫu.
- **Cách đo:** 40 câu hỏi qua backend (36 câu tìm hàng, một số cố ý khó hoặc ngoài phạm vi; 2 câu hướng dẫn; 1 lời chào), mỗi câu một phiên mới.

| Chỉ số | Giá trị |
|---|---|
| Câu có kết quả tìm được | 33 |
| Câu trả lời mô hình viết và qua kiểm tra | **33/33** (không cảnh báo, không đường dẫn) |
| Quay về câu mẫu khi có kết quả | **0** |
| Câu mẫu vì không tìm được bài (ốp lưng, bàn phím cơ, xe máy: ngoài phạm vi) | 3 (đúng thiết kế) |
| Số câu mô hình ngôn ngữ đọc hiểu | 36 |

- **Hạn chế:** bước kiểm tra chỉ chặn bài không hiển thị và đường dẫn, **không** đo câu chữ có đúng nghĩa với thông số hay không (cần chấm tay hoặc mô hình chấm thứ hai); 40 câu do nhóm viết, không độc lập.

### Slide 48. Hiểu câu hỏi: luật và mô hình ngôn ngữ [A]
20 câu, mỗi câu 15 ô kiểm (300 ô): luật viết tay đúng **288/300**, mô hình ngôn ngữ đọc trước đúng **297/300**. Ví dụ đã kiểm trực tiếp: "máy chơi game khỏe dưới 20 triệu" → laptop, giá, RAM từ 16, chip bậc 4 trở lên; "bỏ tiêu chí chơi game, vẫn giữ giá"; "tôi đổi ý rồi"; câu hướng dẫn không bị tìm hàng. **Hạn chế:** câu hỏi do mô hình viết, không độc lập; chưa có bộ câu hỏi người thật gán nhãn.

### Slide 49. Định giá: sai số [A B C]
- **Dữ liệu:** tin rao công khai (nguồn ghi `ai-train=no`, nên dữ liệu chỉ dùng trong đồ án; nhóm công bố tệp mô hình, không công bố dữ liệu, ghi trong `THIRD_PARTY_NOTICES.md`); chia 70/15/15 theo nhóm tin gần trùng; loại phụ kiện, tin hỏng, giá bất thường; **xóa cụm giá khỏi tiêu đề và mô tả** để mô hình không đọc đáp án.
- **Thiết lập:** 8 cấu hình CatBoost so với mốc "trung vị giá các máy tương tự"; chọn trên validation, test đọc một lần.

| Ngành | Tin train / val / test | Cách được chọn | Sai số giữa | Mốc trung vị | Lệch ≤ 20% |
|---|---|---|---|---|---|
| Laptop | 6.559 / 1.435 / 1.393 | CatBoost có từ tiêu đề | **12,5%** | 19,1% | 68,5% |
| Điện thoại | 8.486 / 1.786 / 1.761 | Trung vị | 12,8% | 12,8% | 62,5% |
| Tai nghe | 1.952 / 391 / 402 | CatBoost có từ tiêu đề | 32,9% (yếu) | 34,7% | 35,3% |

- **Khoảng giá** chứa giá thật ở 56,6% / 60,8% / 64,9% số tin test.
- **Kết luận:** laptop tốt hơn mốc rõ rệt; điện thoại không hơn mốc nên dùng trung vị; tai nghe yếu. **Hạn chế:** giá rao, không phải giá bán; một nguồn dữ liệu.
**Hình:** `docs/hinh/dinh_gia_sai_so.png`.

---

# PHẦN VI. KẾT

### Slide 50. Hạn chế [A B C]
1. Nhiều tham số đặt tay, chưa đo trên người dùng thật: ngưỡng nhu cầu, trọng số hành vi, trọng số kênh của web, a, b, c (chọn trên tập tổng hợp, ở mép lưới).
2. Câu hỏi thử là tổng hợp, do mô hình viết; chưa có nhãn người và độ đồng thuận kappa; chưa có mô hình chấm thứ hai.
3. Kiểm ràng buộc dựa hoàn toàn trên dữ liệu người bán nhập; thiếu thì "chưa rõ". Bộ tách bằng luật chỉ hiểu cách nói đã lường trước (mô hình ngôn ngữ giảm bớt hạn chế này nhưng chưa đo độc lập).
4. Ảnh chỉ dùng để tìm và minh họa, **không** dùng để xác minh thông số. Bộ mã hóa có sẵn, chưa huấn luyện lại cho tiếng Việt hay miền đồ điện tử.
5. Danh mục phủ 34% bài demo, tai nghe 0%; nguồn chưa đối chiếu hết với trang hãng.
6. Hệ gợi ý trên web: chỉ đo cơ chế bằng người dùng giả lập; trên Amazon chưa hơn phổ biến; kiểm tra thực tế cần người dùng thật.
7. Dữ liệu web giả lập; chưa thử với người dùng thật.
8. Định giá học từ tin rao của một trang, chưa được phép dùng ngoài đồ án; tai nghe yếu.
9. Ảnh lưu trên ổ đĩa máy chủ; rate limit, cache, WebSocket trong bộ nhớ nên chỉ chạy một máy chủ.
10. Chưa làm: hợp nhất ứng viên của tìm kiếm và gợi ý; kiểm thử xâm nhập độc lập; kiểm thử tải.

### Slide 51. Kết luận [A B C]
**Nội dung slide:** trả lời ba câu hỏi nghiên cứu.
- **RQ1:** C1 đạt: tỷ lệ vị trí thỏa 0,526, hơn BM25 +0,124 và hybrid +0,117; ngang lọc cứng chặt (0,530) nhưng không bỏ trống vị trí. C2 không hơn trọng số cố định.
- **RQ2:** C3 và C5 không đạt theo tiêu chí; chưa có bằng chứng ảnh giúp gợi ý ở một ngành cụ thể; nguyên nhân chính là dữ liệu thưa.
- **RQ3:** dịch vụ AI tách riêng sau máy chủ nghiệp vụ; kết quả lọc lại theo quyền xem; mỗi ràng buộc hiện một trong ba trạng thái; câu trả lời có trường dữ liệu và ảnh được trích, 33/33 câu qua kiểm tra; không gọi được mô hình ngôn ngữ thì trả lời mẫu; tìm kiếm trung vị 0,17 đến 0,25 giây trên 125 bài.
- **Đóng góp:** giao thức đánh giá ghi trước với so ghép cặp có kiểm định thống kê; một đề xuất đạt (C1); các kết quả âm kèm phân tích nguyên nhân; nền tảng chạy được tích hợp các thành phần, kèm danh mục 189 mẫu máy và 58 nhu cầu.
**Lời nói:** *"Tóm lại, đồ án có một đề xuất đạt, ba đề xuất không đạt kèm nguyên nhân, và một nền tảng chạy được. Đóng góp chính là một pipeline liền mạch và cách xử lý thiếu thông tin: không bịa, nói rõ giá trị lấy từ bài, từ danh mục hãng, hay chưa rõ. Em xin cảm ơn cô và rất mong nhận góp ý."*

### Slide 52. Hướng phát triển, tái lập, mã nguồn [A]
- **Hướng phát triển:** bộ câu hỏi có người gán nhãn và độ đồng thuận; mô hình chấm thứ hai và chấm tay 100 câu; mở rộng danh mục (Sony, Bose, JBL, laptop gaming...) và đối chiếu trang hãng; đo lại các ngưỡng; hợp nhất ứng viên tìm kiếm và gợi ý; chỉ mục đảo và chỉ mục vector xấp xỉ khi dữ liệu lớn; thử với người dùng thật; kho lưu trữ ảnh riêng.
- **Tái lập:** mã nguồn `https://github.com/levando710/social-commerce-electronics-ai` (nhánh `main`); notebook `docs/kaggle_demo/`; hình `docs/hinh/`; kết quả đo `webapp/docs/ket_qua/`; lệnh chạy lại ở `webapp/docs/DANH_GIA_THUC_NGHIEM.md`.

---

## 4. Câu cô có thể hỏi

| Câu hỏi | Trả lời ngắn, trung thực |
|---|---|
| Đây có phải simple RAG không? | Không. Là RAG nâng cao: mô hình ngôn ngữ hiểu và viết lại câu hỏi trước khi tìm, tìm bằng nhiều kênh (từ khóa, vector chữ, vector ảnh), xếp hạng lại theo điều kiện, rồi kiểm câu trả lời. Chưa phải agentic RAG: chỉ một lượt tìm, một lượt sinh, không vòng lặp tự quyết. |
| Multimodal ở đâu? | Vector chữ và vector ảnh của bài; tìm bằng chữ hoặc ảnh người dùng gửi; thông số dạng bảng chuyển thành dòng chữ. |
| Vì sao ghép RAG và hệ gợi ý? | Cùng biểu diễn vector và kho dữ liệu; RAG phục vụ nhu cầu tức thời, gợi ý phục vụ sở thích lâu dài. Hợp nhất danh sách là việc tiếp theo; nhóm đã thử Co-Guiding ở phần nghiên cứu nhưng chưa có bằng chứng tối ưu đồng thời. |
| Vì sao bỏ đồ thị? | Thống nhất với cô: sàn đồ cũ, mỗi món bán một lần; trên Amazon đồ thị không hơn rõ ràng, nên không đủ lý do đưa lên web. |
| Vì sao C2, C3, C5 không đạt? | Dữ liệu quá thưa (trung bình 2 lượt mỗi sản phẩm), nhóm test nhỏ, mô hình học chỉ ngang phổ biến; phép làm thưa cho thấy học tương phản chỉ có ích khi dữ liệu thưa. |
| Có thể làm đợt mới trên dữ liệu dày hơn không? | Có, nhưng phải ghi giả thuyết trước, dùng người dùng test mới, mất khoảng 9,6 giờ GPU, không bảo đảm đạt; nhóm chưa có đủ thời gian. |
| 0,2, 0,1, 0,8 từ đâu ra? | Chọn trên validation của tập tổng hợp, cả ba ở mép lưới nên giá trị tốt nhất có thể nằm ngoài lưới; em không mở rộng lưới rồi chấm lại trên test. |
| Vì sao vector chữ không giúp trên Amazon mà web vẫn dùng? | Trên tập Amazon tiếng Anh MiniLM riêng chỉ đạt Recall 0,041. Web dùng MiniLM đa ngữ cho bài tiếng Việt vì từ khóa bỏ sót câu diễn đạt khác chữ; chưa đo riêng nên em nêu là hạn chế. |
| Gợi ý trên web đã hiệu quả chưa? | Giảm dần có hiệu quả trong mô phỏng khi sở thích đổi (+0,067 Hit@10), nhưng người dùng và khẩu vị đều giả lập; trên Amazon hồ sơ nội dung chưa hơn phổ biến. |
| Mô hình ngôn ngữ hiểu sai thì sao? | Mã kiểm lại từng trường; không đạt thì bỏ trường hoặc dùng luật dự phòng. Notebook mục D1a cho thấy trực tiếp. |
| Câu trả lời của mô hình có đáng tin không? | 33/33 câu đi qua bước kiểm tra, nhưng kiểm tra chỉ chặn bài không hiển thị và đường dẫn, chưa đo câu chữ có đúng nghĩa thông số; cần chấm tay hoặc mô hình chấm thứ hai. |
| Bảo mật cơ chế nào quan trọng cho phần AI? | Dịch vụ AI chỉ nhận yêu cầu có khóa nội bộ; hạn mức 300 lượt gọi mô hình mỗi ngày; kết quả AI lọc lại theo quyền xem; ảnh người dùng gửi không lưu; hội thoại riêng tư. |
| Dữ liệu định giá có hợp pháp không? | Tin rao công khai, nguồn ghi không cho huấn luyện AI, nên chỉ dùng trong đồ án; nhóm công bố tệp mô hình để kiểm tra đồ án (ghi trong `THIRD_PARTY_NOTICES.md`), không công bố dữ liệu. |
| Danh mục có đáng tin không? | Mỗi mẫu có đường dẫn nguồn và ngày tra; để trống nếu nguồn không nói rõ; chưa đối chiếu hết với trang hãng. |
| Hệ thống chịu tải được bao nhiêu người? | Chưa đo tải. Quét toàn bộ chỉ mục nên thời gian tăng tuyến tính theo số bài; rate limit và cache trong bộ nhớ nên chạy một máy chủ. |
| Đóng góp riêng của em? | Tìm kiếm, trợ lý, quản trị; kiểm điều kiện ba trạng thái; bảng nhu cầu, danh mục mẫu máy; kiểm tra câu trả lời. Gợi ý và định giá do hai bạn trong nhóm làm. |

## 5. Quyển báo cáo cần cập nhật cho khớp với bản hiện tại

Quyển `docs/reports/ban_ghep/baocao_ban_ghep.docx` được viết trước một số thay đổi. Khi sửa, nên cập nhật:

| Chỗ trong quyển | Cũ | Hiện tại |
|---|---|---|
| Mục 3.5.4 (chất lượng phản hồi hội thoại) | "Chưa có khóa nên trả lời theo mẫu" | Đã bật DeepSeek; có phép đo 33/33 câu qua kiểm tra (slide 47) |
| Bảng tin (3.x, kết luận) | 4 theo thời gian, 3 gợi ý nội dung, 3 gợi ý đồ thị | 4 theo thời gian, 6 gợi ý nội dung; đã bỏ đồ thị khỏi web |
| Mục 3.5.3 (hiệu quả gợi ý) | Kiểm tra chức năng 37% so với 7% | Thêm phép mô phỏng 300 người dùng giả lập (slide 46) |
| Mục 3.4.2 (kiểm thử tự động) | Dịch vụ AI 77/77 | 157 bài đạt; Java: 244 bài đạt (báo cáo ghi 177) |
| Mục 3.5.2 (hiệu năng) | Trung vị 0,13 giây; lập chỉ mục 66 giây | Đo lại hôm nay: 0,17 đến 0,25 giây; thêm chat đầy đủ 2,29 giây |
| Mục 3.4.1 (mô hình giá) | "Mô hình xuất từ kho nghiên cứu, không kèm trong mã nguồn" | Đã đưa tệp mô hình giá lên kho (`webapp/ai-service/price_model/`) |
| Thành phần mới chưa có trong quyển | | Hiểu câu hỏi bằng mô hình ngôn ngữ, 58 nhu cầu, danh mục 189 mẫu máy, giảm dần theo thời gian và MMR |
| Mục 2.6.4.2 | Planner "hiện dùng quy tắc và từ khóa" | Web nay dùng mô hình ngôn ngữ đọc trước, luật dự phòng |
| Hình lớp thiết kế (`lop_thiet_ke_ai`, `lop_thiet_ke_spring`) | Còn nhắc đồ thị gợi ý | Cần vẽ lại |

## 6. Việc phải làm trước buổi báo cáo

**Bạn làm:**
1. **Hỏi cô thời gian thật** rồi chọn bản A, B hay C.
2. Chụp ảnh giao diện khi chạy demo (hoặc dùng ảnh cũ trong `docs/hinh/man_hinh_cu/`).
3. Bật Docker và frontend, đăng nhập, chạy thử đủ 9 bước demo. Quay video 3 phút dự phòng.
4. **Kiểm lại các số của chương 2** (slide 16 đến 27) với quyển báo cáo; mình lấy từ quyển báo cáo ghép, chưa tự tính lại từ kết quả gốc.
5. Hỏi hai bạn trong nhóm về slide 37, 38, 46, 49 (gợi ý và định giá); nhờ họ hỏi lại ít nhất 5 câu.
6. Tập nói thành tiếng ít nhất 2 lần, bấm giờ.
7. Chia sẻ notebook Kaggle cho người xem (hiện riêng tư).

## 7. Điều không nên nói quá

- Không nói đã đánh giá ngưỡng nhu cầu, danh mục hay mô hình hiểu câu trên dữ liệu người thật: **chưa**.
- Không nói hệ gợi ý trên web "tốt hơn" người dùng thật: chỉ nói cơ chế giảm dần có ích trong mô phỏng.
- Không nói "đồ thị gợi ý đang chạy trên web": đã bỏ.
- Không nói C2, C3, C5 đạt: **không đạt**.
- Không nói đã đáp ứng yêu cầu "hai đề xuất vượt baseline mạnh nhất".
- Không nói hybrid hơn BM25 trên Electronics: khoảng tin cậy chứa 0.
- Không nói P@10 0,928 là bằng chứng hiểu ngôn ngữ: nhãn và bộ kiểm cùng nguồn.
- Không nói danh mục đầy đủ: 189 mẫu, phủ 34% bài demo.
- Không nói câu trả lời của mô hình "đúng": chỉ nói đã qua bước kiểm tra bài hiển thị và đường dẫn.
- Không nói đã kiểm thử xâm nhập hoặc kiểm thử tải.
