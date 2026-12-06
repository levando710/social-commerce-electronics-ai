# Kịch bản thuyết trình toàn dự án (bản 3, theo góp ý của cô)

Đề tài: **Nghiên cứu xây dựng nền tảng mạng xã hội thương mại cho đồ điện tử dựa trên công nghệ Multimodal RAG và hệ gợi ý.**
Người nói: Lê Văn Đô, một mình nói hết. Đồ thị gợi ý **đã bỏ** theo thống nhất với cô, nên không còn trong kịch bản.

Mỗi slide có: **Nội dung slide** (để dựng slide), **Hình** (đường dẫn trong kho GitHub, xem `docs/hinh/README.md`), **Lời nói**, và **Số liệu** nếu có. Bản gốc **28 phút**; bảng ở mục 2 có bản 15 phút.

## 0. Cô yêu cầu gì và kịch bản đáp ứng ở đâu

| Yêu cầu của cô | Đáp ứng ở slide |
|---|---|
| Phân tích tên đề tài, từ tên đề tài suy ra xử lý gì, công nghệ đóng vai trò gì | 2, 3 |
| Vì sao kết hợp Multimodal RAG và hệ gợi ý, nêu bản chất kỹ thuật | 4 |
| Cơ sở dữ liệu nội bộ chứa nhiều dạng (vector, ...) | 9 |
| Gợi ý tăng trải nghiệm theo sở thích lâu dài | 4, 13 |
| Các chức năng của dự án | 5 |
| Dự án xây dựng trên cấu trúc gì, công nghệ gì | 6, 7 |
| Cơ chế bảo mật và các cơ chế liên quan | 15 |
| Trình bày từ tổng quan đến chi tiết, một pipeline liên kết từ offline đến hết luồng | 6, 8, 11 đến 14 |
| Chức năng AI cụ thể (chương 2), đặt tên module chính xác | 3, 10 đến 14 |
| Multimodal cần nhiều mô hình, gộp vào một pipeline | 10 |
| Một notebook Kaggle chạy tuần tự, thấy input và output, giải thích code, tích hợp web | 16 |
| RAG dùng loại đơn giản (simple RAG) | 2, 4, 11 |
| Dữ liệu trên web có thể là giả lập | 17 |
| Thực nghiệm có thông số hiệu quả | 18 đến 23 |

## 1. Đường dây chính

> "Từ tên đề tài, em suy ra ba việc phải làm: **hiểu cả chữ lẫn ảnh** của đồ điện tử (Multimodal), **tìm rồi mới trả lời để không bịa** (RAG), và **chủ động đưa bài hợp sở thích lâu dài** (hệ gợi ý). Ba việc dùng chung một biểu diễn vector và một kho dữ liệu, nên em ghép thành **một pipeline** từ chuẩn bị offline đến câu trả lời."

## 2. Phân bổ thời gian

| # | Slide | 28 phút | 15 phút |
|---|---|---|---|
| 1 | Mở đầu | 0:45 | 0:30 |
| 2 | Phân tích tên đề tài | 2:00 | 1:15 |
| 3 | Từ tên đề tài suy ra xử lý và công nghệ | 1:30 | 1:00 |
| 4 | Vì sao ghép Multimodal RAG và hệ gợi ý | 2:00 | 1:15 |
| 5 | Chức năng của hệ thống | 1:00 | 0:30 |
| 6 | Kiến trúc tổng quan | 1:30 | 1:00 |
| 7 | Cấu trúc dự án và công nghệ | 1:00 | 0:30 |
| 8 | Pipeline duy nhất (sơ đồ) | 1:30 | 1:00 |
| 9 | Cơ sở dữ liệu nội bộ | 1:00 | 0:30 |
| 10 | Nhiều mô hình, đầu ra khác nhau, gộp ở đâu | 1:30 | 1:00 |
| 11 | Chi tiết: lập chỉ mục và tìm kiếm | 1:45 | 1:00 |
| 12 | Chi tiết: hiểu câu hỏi, nhu cầu, kiểm điều kiện (C1) | 2:00 | 1:15 |
| 13 | Chi tiết: trợ lý và hệ gợi ý | 1:30 | 0:45 |
| 14 | Chi tiết: định giá và cảnh báo | 1:00 | 0:30 |
| 15 | Bảo mật và các cơ chế liên quan | 1:30 | 0:45 |
| 16 | Notebook Kaggle và giải thích code | 2:00 | 1:00 |
| 17 | Demo trực tiếp (dữ liệu giả lập) | 2:30 | 1:30 |
| 18 đến 23 | Thực nghiệm (6 slide) | 4:00 | 2:00 |
| 24 | Hạn chế và việc còn lại | 1:00 | 0:45 |
| 25 | Kết luận | 0:30 | 0:30 |

Khi rút còn 15 phút: gộp 2 với 3, 5 với 6 với 7, 9 với 10, 11 với 12, 13 với 14; slide 15 nói ba ý chính; thực nghiệm còn ba slide (C1, mô phỏng gợi ý, danh mục). Không rút demo.

---

## 3. Từng slide

### Slide 1. Mở đầu (0:45)
**Nội dung slide:** tên đề tài, tên em, "báo cáo trước giảng viên hướng dẫn", một câu: "Một sàn mua bán đồ điện tử cũ có AI giúp tìm, gợi ý và định giá."
**Lời nói:** *"Em xin báo cáo đồ án theo thứ tự cô yêu cầu: phân tích tên đề tài, từ đó suy ra cần xử lý gì, rồi trình bày kiến trúc từ tổng quan đến chi tiết, cuối cùng là thực nghiệm."*

### Slide 2. Phân tích tên đề tài (2:00)
**Nội dung slide:** bảng cụm từ và nghĩa.

| Cụm từ | Nghĩa trong đề tài này |
|---|---|
| Nghiên cứu xây dựng | Vừa nghiên cứu phương pháp (có thực nghiệm đo), vừa dựng hệ thống chạy được. |
| Nền tảng mạng xã hội thương mại | **Mạng xã hội:** tài khoản, hồ sơ, theo dõi, nhóm, bình luận, nhắn tin, đánh giá. **Thương mại:** đăng bán, danh mục, lưu bài, đánh dấu đã bán, định giá. Dữ liệu là hành vi người dùng và bài đăng. |
| Đồ điện tử | Ba nhóm: điện thoại, laptop, tai nghe; hàng cũ. Mỗi bài có **chữ** (tiêu đề, mô tả), **bảng thông số** (RAM, pin, chip) và **ảnh**. |
| Multimodal | Xử lý nhiều loại dữ liệu cùng lúc: chữ, ảnh (và thông số dạng bảng). |
| RAG | Tìm tài liệu liên quan **trước**, đưa cho mô hình ngôn ngữ làm căn cứ, **rồi** sinh câu trả lời. Dùng loại **simple RAG**: một lượt tìm, một lượt sinh, không vòng lặp tự quyết. |
| Hệ gợi ý | Chủ động đưa bài hợp **sở thích lâu dài**, không cần người dùng gõ câu hỏi. |

**Hình:** không cần (bảng).
**Lời nói:** *"Em tách tên đề tài thành sáu cụm. Hai cụm cuối quan trọng nhất: RAG trả lời khi người dùng hỏi, tức người dùng kéo thông tin về; hệ gợi ý chủ động đưa thông tin tới theo sở thích lâu dài. Hai thứ bổ sung nhau nên đề tài ghép chúng."*

### Slide 3. Từ tên đề tài suy ra xử lý và công nghệ (1:30)
**Nội dung slide:** bảng "Yêu cầu, Công nghệ, Vai trò, Module".

| Yêu cầu suy ra | Công nghệ | Vai trò | Module chính |
|---|---|---|---|
| Hiểu chữ theo nghĩa | MiniLM đa ngữ (vector 384) | Chữ thành vector để so độ giống | `search/encoders.py`, `search/embeddings.py` |
| Hiểu ảnh | CLIP ViT-B/32 (vector 512) | Ảnh thành vector; tìm ảnh bằng chữ | `search/encoders.py`, `search/image_files.py` |
| Tìm chính xác theo từ khóa | BM25 | Bắt tên máy, mã máy | `search/retrieval.py` |
| Gộp nhiều bảng xếp hạng | RRF | Hợp nhất các kênh | `search/ranking.py` |
| Kiểm yêu cầu của người mua | Luật + mô hình ngôn ngữ, bảng nhu cầu, danh mục mẫu máy | Câu nói thành điều kiện, kiểm từng bài | `search/llm_understanding.py`, `search/constraints.py`, `search/needs.py`, `search/catalog.py` |
| Sinh câu trả lời không bịa | Mô hình ngôn ngữ (DeepSeek) | Viết từ kết quả đã chọn; mã kiểm lại | `assistant/llm.py`, `assistant/answers.py` |
| Gợi ý theo sở thích lâu dài | Hồ sơ sở thích từ vector các bài đã tương tác | Xếp bài chưa xem theo độ giống hồ sơ | `recommend/interest.py`, `recommend/recommender.py` |
| Hỗ trợ người bán | CatBoost, luật | Gợi ý giá, cảnh báo tin | `listing/price.py`, `listing/listing_warnings.py` |

**Lời nói:** *"Mỗi yêu cầu suy ra từ tên đề tài có một công nghệ và một module cụ thể. Em đặt tên khối trùng tên file để cô mở được đúng file."*

### Slide 4. Vì sao ghép Multimodal RAG và hệ gợi ý (2:00)
**Nội dung slide:** bảng so sánh.

| | Multimodal RAG (tìm kiếm và trợ lý) | Hệ gợi ý |
|---|---|---|
| Kiểu | **Kéo** (pull): người dùng hỏi | **Đẩy** (push): hệ thống chủ động |
| Tín hiệu | Câu hỏi hiện tại (nhu cầu ngắn hạn) | Hành vi tích lũy: xem, thích, lưu, nhắn tin, tìm (sở thích dài hạn) |
| Có câu hỏi? | Có | Không |
| Cơ chế | Vector chữ + ảnh + BM25 → RRF → kiểm điều kiện → sinh câu | Hồ sơ vector, trọng số giảm dần theo thời gian → xếp theo độ giống → đa dạng hóa (MMR) |
| Điểm mạnh | Đúng ý lúc này, có bằng chứng | Khám phá bài người dùng chưa nghĩ tới |
| Điểm yếu | Người dùng phải biết hỏi gì | Không biết nhu cầu tức thời |

**Dùng chung:** bộ mã hóa MiniLM và CLIP, kho vector `post_vectors`, bảng `posts`, bảng sự kiện `events`.
**Hình:** `docs/hinh/so_do/0_tong_quan.png`.
**Lời nói:** *"Về bản chất kỹ thuật, cả hai đều biến bài đăng thành vector và so độ giống. Khác nhau ở điểm so: RAG lấy câu hỏi hiện tại; hệ gợi ý lấy hồ sơ sở thích, là tổng có trọng số của vector các bài đã tương tác, hành vi cũ có trọng số giảm dần. Ghép lại thì người đang cần gì thì hỏi, người chưa biết cần gì thì thấy bài hợp trên bảng tin. Hai nhánh dùng chung bộ mã hóa và kho vector, nên không tốn thêm mô hình."*
**Ghi chú:** bước hợp nhất ứng viên của hai nhánh là hướng làm tiếp, chưa làm.

### Slide 5. Chức năng của hệ thống (1:00)
**Nội dung slide:** bốn nhóm.
- **Mạng xã hội:** đăng ký OTP, hồ sơ, theo dõi, bạn bè, chặn, đánh giá sao, nhóm, bình luận, thả tim, lưu, chia sẻ.
- **Thương mại:** đăng, sửa, xóa bài, ảnh, đánh dấu đã bán, ngành hàng, hãng, dòng máy, tin nhắn thời gian thực, thông báo.
- **AI:** trợ lý mua sắm (hỏi bằng lời thường, tìm bằng ảnh, trích tài liệu hướng dẫn), hệ gợi ý ("Gợi ý cho bạn" trộn vào bảng tin), gợi ý giá, cảnh báo tin.
- **Quản trị:** khóa người dùng và nhóm, xử lý báo cáo vi phạm, quản lý ngành hàng, hãng, dòng máy, quản lý tài liệu tri thức, thống kê, nhật ký thao tác.

**Hình:** `docs/hinh/so_do/9_chuc_nang_he_thong.png`; ca sử dụng: `docs/hinh/he_thong/uc_tong_quat.png`.
**Lời nói:** *"Hệ thống là một sàn đầy đủ, không chỉ là phần AI. Bốn nhóm chức năng: mạng xã hội, thương mại, AI và quản trị. Phần AI là phần nghiên cứu của đề tài, chạy trên nền sàn này."*

### Slide 6. Kiến trúc tổng quan (1:30)
**Nội dung slide:** ba tầng.
- **Trình duyệt:** React 18 + Vite; HTTPS cho API, WebSocket (STOMP) cho tin nhắn và thông báo.
- **Backend:** Spring Boot 3.5, Java 21; PostgreSQL 16 (14 bản di trú Flyway); cổng 8080 (API) và 8081 (giám sát); ảnh tải lên lưu ổ đĩa, phục vụ qua `/files`.
- **Dịch vụ AI:** FastAPI (cổng 8001) + SQLite riêng + mô hình mã hóa cục bộ; gọi mô hình ngôn ngữ ngoài (DeepSeek). Backend gọi dịch vụ AI qua API nội bộ có khóa `X-AI-Token`, thời gian chờ ngắn; AI lỗi thì web vẫn chạy.
- Tất cả chạy bằng Docker Compose: `postgres`, `mailpit`, `ai-service`, `app`.

**API nội bộ của dịch vụ AI:** `/v1/documents/retain`, `/v1/events`, `/v1/searches`, `/v1/search`, `/v1/recommendations`, `/v1/price-estimate`, `/v1/chat`, `/health`.
**Hình:** `docs/hinh/so_do/7_kien_truc_he_thong.png`.
**Lời nói:** *"Mức 0: người dùng dùng web, web gọi dịch vụ AI. Mức 1: bốn khối. Em tách dịch vụ AI riêng để thay mô hình mà không đụng phần sàn, và để web vẫn chạy khi AI lỗi."*

### Slide 7. Cấu trúc dự án và công nghệ (1:00)
**Nội dung slide:** cây thư mục.

| Thư mục | Nội dung |
|---|---|
| `webapp/frontend` | React 18, Vite 5; các trang `Feed`, `Search`, `AiAssistant`, `PostForm`, `Messages`, `Groups`, `Admin`... |
| `webapp/backend` | Spring Boot; module `auth`, `user`, `social`, `group`, `post`, `feed`, `comment`, `messaging`, `notification`, `rating`, `report`, `ai`, `admin`, `catalog`, `upload`, `common` |
| `webapp/ai-service` | Dịch vụ AI: `search/`, `assistant/`, `recommend/`, `listing/`, `config/`, `main.py`, `store.py`, `settings.py` |
| `webapp/docs`, `webapp/scripts` | Tài liệu tích hợp, kết quả đo, kịch bản nạp dữ liệu và đo |
| `rag/` | Mã nghiên cứu: `rag/src/phone_assistant/{data, features, retrieval, recommendation, training, evaluation}` |
| `pricing/` | Mã định giá: `pricing/src/phone_pricing/{data, features, models, training}` |
| `docs/` | Báo cáo, hình (`docs/hinh`), notebook Kaggle (`docs/kaggle_demo`) |

**Kiểm thử:** 157 bài kiểm thử dịch vụ AI; kiểm thử Java dùng Testcontainers.
**Lời nói:** *"Dự án có ba phần: web (frontend, backend, dịch vụ AI), mã nghiên cứu `rag/` và mã định giá `pricing/`. Phần AI trên web dùng lại kết quả nghiên cứu: cùng bộ mã hóa, cùng công thức chấm điều kiện C1."*

### Slide 8. Pipeline duy nhất, từ offline đến đầu ra (1:30)
**Hình:** `docs/hinh/so_do/6_pipeline_tong_the.png` (chiếu, dùng chuột chỉ).
**Lời nói:** *"Đây là một pipeline duy nhất, bốn tầng. Tầng 1, chuẩn bị offline trên Kaggle: dữ liệu, trích đặc trưng, bộ mã hóa và mô hình giá. Tầng 2, nạp dữ liệu: web gửi bài, tài liệu và sự kiện qua API nội bộ, dịch vụ lập chỉ mục vector và lưu vào kho `store.py`. Tầng 3, phục vụ, ba khối: xanh lá là tìm kiếm và trợ lý, tím là hệ gợi ý, hồng là định giá và cảnh báo. Tầng 4, đầu ra: khung chat, mục 'Gợi ý cho bạn', form đăng bài. Khối nét đứt, hợp nhất ứng viên của tìm kiếm và gợi ý, em chưa làm."*

### Slide 9. Cơ sở dữ liệu nội bộ (1:00)
**Nội dung slide:** bảng các dạng dữ liệu trong SQLite của dịch vụ AI (`store.py`).

| Dạng dữ liệu | Bảng | Dùng cho |
|---|---|---|
| Bản ghi bài đăng (JSON, thông số) | `posts` | kiểm điều kiện, trả lời |
| **Vector** chữ 384, vector ảnh 512 | `post_vectors` | kênh vector, gợi ý |
| Phiên bản lập chỉ mục | `post_index_versions` | biết bài nào cần lập lại |
| Văn bản (chỉ mục từ khóa BM25) | `documents`, `document_passages` | tài liệu hướng dẫn, BM25 |
| Chuỗi sự kiện | `events`, `searches` | hồ sơ sở thích |
| Điều kiện giữ theo phiên chat | `sessions` | nhớ điều kiện |
| Hạn mức gọi mô hình ngôn ngữ | `llm_daily_requests` | giới hạn 300 lượt mỗi ngày |

Cơ sở dữ liệu nghiệp vụ (PostgreSQL) tách riêng, xem sơ đồ.
**Hình:** `docs/hinh/he_thong/csdl.png`.
**Lời nói:** *"Dịch vụ AI có kho riêng nhiều dạng: bản ghi có cấu trúc, vector chữ và ảnh, chỉ mục chữ, chuỗi sự kiện. Phần đồ thị em đã thảo luận với cô và bỏ, vì sàn đồ cũ mỗi món chỉ bán một lần nên khó học quan hệ mua chung."*

### Slide 10. Nhiều mô hình, đầu ra khác nhau, gộp ở đâu (1:30)

| Mô hình | Dữ liệu vào | Đầu ra | Gộp ở |
|---|---|---|---|
| MiniLM `paraphrase-multilingual-MiniLM-L12-v2` | chữ của bài, câu hỏi | vector 384 | bảng xếp hạng "vector chữ" |
| CLIP `clip-ViT-B-32` | ảnh bài (tối đa 4), ảnh người dùng gửi | vector 512 | bảng "ảnh người dùng" |
| CLIP đa ngữ `clip-ViT-B-32-multilingual-v1` | câu hỏi chữ | vector 512 (cùng không gian ảnh) | bảng "vector ảnh" |
| BM25 (tự cài) | chữ + dòng thông số | điểm từ khóa | bảng "BM25" |
| DeepSeek (hiểu câu) | câu hỏi + điều kiện trước | JSON: ngành, hãng, giá, nhu cầu, ý định | bước hiểu câu hỏi |
| DeepSeek (viết câu) | kết quả đã xếp | câu trả lời | bước tạo câu trả lời |
| CatBoost (mỗi ngành một mô hình) | đặc trưng tin đăng | giá, khoảng giá | form đăng bài |

**Hình:** `docs/hinh/so_do/6_pipeline_tong_the.png`.
**Lời nói:** *"Các mô hình cho đầu ra rất khác nhau: vector, điểm từ khóa, JSON, câu chữ, con số giá. Chỗ gộp là hai bước: RRF gộp bốn bảng xếp hạng thành một, rồi chấm điều kiện C1 gộp thêm kết quả kiểm từng điều kiện."*

### Slide 11. Chi tiết: lập chỉ mục và tìm kiếm (1:45)
**Nội dung slide:**
- **Bài thành đoạn chữ** (`search/embeddings.py`, `document_text`): tiêu đề, hãng, mẫu máy, **dòng thông số** (`search/spec_text.py`), mô tả, ngành hàng. Dòng thông số đặt trước mô tả vì MiniLM chỉ đọc khoảng 128 từ đầu (khoảng 92% mô tả vẫn đọc được).
- **Bốn kênh** (`search/retrieval.py`): BM25 (trọng số 1), vector chữ (1), vector ảnh từ câu chữ (0,5), ảnh người dùng gửi (1).
- **RRF** (`search/ranking.py`): `điểm = Σ trọng số / (60 + hạng)`.

**Hình:** `docs/hinh/so_do/1_lap_chi_muc.png`, `docs/hinh/so_do/2_tro_ly.png`.
**Lời nói:** *"Đây là phần R trong RAG. Một bài đăng ghép thành một đoạn chữ rồi đổi thành 384 số; ảnh đổi riêng thành 512 số. Câu hỏi đi qua bốn kênh song song, RRF gộp: bài đứng cao ở nhiều kênh thì điểm cao."*

### Slide 12. Chi tiết: hiểu câu hỏi, nhu cầu, kiểm điều kiện (2:00)
**Nội dung slide:**
- **Hiểu câu hỏi** (`search/llm_understanding.py`): mô hình trả JSON; mã kiểm lại hãng phải có trong câu, số phải trong giới hạn, mã nhu cầu phải thuộc bảng. Lỗi hoặc quá giờ thì quay về luật (`search/constraints.py`).
- **58 nhu cầu** (`config/needs.json`, `search/needs.py`): "chơi game", "màn hình đẹp", "pin trâu" đổi thành điều kiện thông số.
- **Danh mục mẫu máy** (`config/catalog/`, `search/catalog.py`): 107 điện thoại, 38 laptop, 44 tai nghe; bài thiếu thông số thì lấy từ danh mục, đánh dấu `basis: "catalog"`.
- **Chấm C1:** điểm = RRF + 0,2 × (thỏa) − 0,1 × (chưa rõ) − 0,8 × (vi phạm); ba trạng thái SATISFIED, UNKNOWN, VIOLATED.

**Hình:** `docs/hinh/so_do/2_tro_ly.png`.
**Lời nói:** *"Phần A trong RAG là làm giàu ngữ cảnh. Mô hình đọc câu hỏi trước, nhưng mã kiểm lại từng trường nên không thể bịa hãng hay con số. Mỗi điều kiện kiểm trên từng bài cho ba trạng thái; bài thiếu thông tin không bị loại mà bị xếp thấp hơn, vì thiếu thông tin chưa chắc là sai."*

### Slide 13. Chi tiết: trợ lý và hệ gợi ý (1:30)
**Nội dung slide:**
- **Trợ lý** (`assistant/llm.py`, `assistant/answers.py`, `assistant/knowledge.py`, `assistant/smalltalk.py`): chào hỏi (câu cố định), câu hỏi hướng dẫn (trích đoạn tài liệu BM25), tìm hàng (mô hình viết từ kết quả). Kiểm: chỉ nhắc bài đang hiện, không có đường dẫn; không đạt thì dùng câu mẫu.
- **Hệ gợi ý** (`recommend/interest.py`, `recommend/recommender.py`): hồ sơ sở thích = tổng có trọng số của vector các bài đã tương tác (xem 1, thích 2, lưu 3, nhắn 4), hành vi cũ giảm dần (`history_half_life` = 20: cứ 20 sự kiện mới hơn thì trọng số giảm một nửa). Xếp theo độ giống rồi đa dạng hóa MMR (`diversity` = 0,7). Mỗi gợi ý kèm lý do. Bảng tin mỗi 10 bài: 4 theo thời gian, 6 gợi ý (`FeedBlender` ở backend).

**Hình:** `docs/hinh/so_do/4_goi_y_bai.png`.
**Lời nói:** *"Phần G trong RAG là sinh câu trả lời, và mã kiểm lại. Hệ gợi ý phục vụ sở thích lâu dài: hồ sơ là tổng vector các bài đã tương tác, trọng số giảm dần, nên sở thích mới lấn dần sở thích cũ."*

### Slide 14. Chi tiết: định giá và cảnh báo (1:00)
**Nội dung slide:** `listing/listing_features.py` (rút đặc trưng) → `listing/price.py` (CatBoost hoặc trung vị) → giá và khoảng giá; `listing/listing_warnings.py` (luật cảnh báo pin, giá lệch, thiếu thông tin).
**Hình:** `docs/hinh/so_do/5_goi_y_gia.png`, `docs/hinh/so_do/3_canh_bao.png`.
**Lời nói:** *"Khi người bán đăng bài, hệ thống rút đặc trưng rồi đoán giá. Mỗi ngành một mô hình; điện thoại dùng trung vị vì mô hình học không hơn. Không nhận ra dòng máy thì không đưa con số."*

### Slide 15. Bảo mật và các cơ chế liên quan (1:30)
**Nội dung slide:** bảng cơ chế.

| Nhóm | Cơ chế |
|---|---|
| Xác thực | Mật khẩu BCrypt (hệ số 10); JWT truy cập 15 phút; refresh token 7 ngày lưu mã băm SHA-256, xoay vòng, dùng lại token cũ thì thu hồi mọi phiên; phiên không trạng thái (stateless); cookie refresh đặt Secure |
| Đăng ký | OTP 6 số lưu HMAC-SHA256, hết hạn 5 phút, tối đa 5 lần thử, gửi lại sau 60 giây |
| Chống dò | Sai mật khẩu 5 lần thì khóa 15 phút |
| Phân quyền | `/api/v1/admin/**` chỉ ADMIN; người dùng chỉ sửa dữ liệu của mình; CORS chỉ cho nguồn cấu hình; CSRF tắt vì dùng token |
| Giới hạn tốc độ | Đăng nhập 10 lần mỗi phút; mỗi thao tác một hạn mức (chat AI 10 lần mỗi phút, đăng bài 20 lần mỗi giờ, báo cáo 10 lần mỗi giờ...); trả 429 kèm `Retry-After` |
| Riêng tư | Người khác mở hội thoại của bạn nhận 404; ảnh người dùng gửi cho trợ lý không được lưu |
| Tệp tải lên | Chỉ JPEG, PNG, WEBP, tối đa 5 MB; kiểm tra mã nhận dạng tệp; chống ảnh bom điểm ảnh; mã hóa lại ảnh, bỏ EXIF và GPS, không giữ tệp gốc |
| Dịch vụ AI | Chỉ nhận yêu cầu có khóa `X-AI-Token`, so sánh theo thời gian không đổi; hạn mức 300 lượt gọi mô hình ngôn ngữ mỗi ngày |
| Cấu hình | Môi trường prod không khởi động nếu còn secret JWT, OTP, mật khẩu admin hoặc token AI mặc định, hoặc cookie không Secure |
| Kiểm soát | Chặn người dùng, báo cáo vi phạm, nhật ký thao tác quản trị (`admin_audit_logs`) |
| Ổn định | Dịch vụ AI lỗi thì web vẫn chạy; thời gian chờ ngắn cho bảng tin (0,8 giây) và dài hơn cho chat (20 giây); giám sát qua cổng riêng 8081 |

**Hình:** `docs/hinh/so_do/8_bao_mat.png`.
**Lời nói:** *"Bảo mật em chia ba lớp: xác thực và phiên, phân quyền và chống lạm dụng, dữ liệu và tệp. Em nhấn mạnh hai điểm liên quan đến AI: dịch vụ AI chỉ nhận yêu cầu có khóa nội bộ, và ảnh người dùng gửi cho trợ lý không được lưu."*
**Thành thật:** chưa có kiểm thử xâm nhập (penetration test) độc lập; các cơ chế được kiểm bằng kiểm thử tích hợp.

### Slide 16. Notebook Kaggle và giải thích code (2:00)
**Nội dung slide:** bảng "mục notebook, hàm chính, giải thích".

| Mục | Hàm hoặc đối tượng chính | Giải thích |
|---|---|---|
| A. Chuẩn bị | `download_models`, `main.create_app()`, `TestClient` | Mang đúng mã `ai_service` của web lên Kaggle (bộ dữ liệu `techswap-demo-ai`), ghim phiên bản 3 mô hình, bật dịch vụ ngay trong notebook; không cần mở cổng mạng |
| B1 | `open_image`, `LocalEncoder.embed_image` | Ảnh → thu và cắt 224×224 → CLIP → 512 số, chia cho độ dài |
| B2 | `document_text`, `embed_document` | Bài → đoạn chữ (thông số đặt trước mô tả) → MiniLM → 384 số |
| B3, B4 | cosine, `embed_image_query` | Độ giống = tích vô hướng; chữ thành vector cùng không gian ảnh |
| C | `PostPayload.is_indexable`, `Embeddings.put_post` | Khi đăng bài: điều kiện đủ để lập chỉ mục, lưu vector vào `store.py` |
| D1 | `parse_constraints` | Luật tách điều kiện (dự phòng) |
| D3, D4 | `BM25Retriever.search`, `VectorRetriever.search` | Hai loại kênh xếp hạng |
| D5 | `rank_posts` | RRF gộp thứ hạng: ví dụ tính tay một bài |
| D6 | `check_constraint` | Ba trạng thái và điểm C1: ví dụ tính tay |
| E | `small_talk`, `is_question`, `find_passages`, `Store.merge_constraints`, `/v1/chat` | Định tuyến chào hỏi, hướng dẫn, tìm hàng; cộng dồn điều kiện qua các lượt |
| **E0** | `build` | **Mô hình đọc, mã kiểm lại:** đưa vào bản JSON sai cố ý (hãng không có trong câu, RAM 9999, nhu cầu lạ), xem mã loại bỏ |
| **E1** | `needs.load_needs`, `catalog.match`, `check_constraint` | Bảng nhu cầu; danh mục mẫu máy điền thông số cho "iPhone 14" |
| E2 | `Embeddings.embed_photo`, `main._rank` | Tìm bằng ảnh người dùng gửi |
| F | `ContentRecommender.recommend`, `Interest.alike` | Hồ sơ sở thích, giảm dần, MMR |
| G | `PriceEstimator.estimate` | Gợi ý giá |
| H | `listing_warnings` | Cảnh báo bài bất thường |

**Cách chạy và tích hợp:** một notebook, chạy từ trên xuống, mỗi khối in **input và output**. Web (backend Spring Boot) gọi cùng dịch vụ đó qua API `/v1`, nên ví dụ trong notebook giải thích đúng hành vi của web. Bài đăng trong notebook là 16 bài mẫu nhóm soạn; chưa có khóa mô hình ngôn ngữ nên phần chat trả lời theo mẫu.
**Hình/tệp:** notebook đã chạy xem được trên GitHub: `docs/kaggle_demo/techswap-tinh-nang-ai_da_chay.ipynb`; nguồn: `docs/kaggle_demo/notebook_nguon.py`; dựng lại: `docs/kaggle_demo/dung_notebook.py`.
**Lời nói:** *"Chỉ có một notebook. Nó không viết lại mã mà mang đúng mã dịch vụ AI của web lên Kaggle rồi chạy từng bước, in đầu vào và đầu ra. Mục E0 cho thấy mô hình ngôn ngữ chỉ đề xuất, còn mã quyết định giữ phần nào."*

### Slide 17. Demo trực tiếp, dữ liệu giả lập (2:30)
**Nội dung slide:** "125 bài đăng giả lập (53 điện thoại, 48 laptop, 24 tai nghe)".
Thứ tự (mỗi bước 20 đến 30 giây):
1. "xin chào" → câu cố định, không tìm.
2. "điện thoại màn hình đẹp" → Galaxy A54, S23, iPhone 14; chỉ nhãn "theo thông số công bố của mẫu máy".
3. "máy chơi game khỏe dưới 20 triệu" → thẻ điều kiện; rê chuột thấy "Từ nhu cầu".
4. "bỏ tiêu chí chơi game, vẫn giữ giá" → chỉ bỏ nhóm game.
5. "mua máy cũ cần lưu ý gì" → trả lời từ tài liệu hướng dẫn.
6. Thả tim vài laptop, **chờ khoảng 60 giây**, mở bảng tin → bài "Gợi ý cho bạn".
7. Đăng bài, bấm "Gợi ý giá".
8. Trang quản trị → tài liệu tri thức.

**Lời nói:** *"Dữ liệu là dữ liệu giả lập như cô cho phép, nhưng mã chạy là mã thật."* Nếu mạng lỗi: dùng video quay sẵn.
**Ảnh chụp:** chưa có; chụp khi chạy demo, đặt vào `docs/hinh/man_hinh/`.

---

## 4. Thực nghiệm (slide 18 đến 23)

Mỗi slide có mục tiêu, dữ liệu, thiết lập, chỉ số, kết quả, kết luận, hạn chế. Kết quả đo của web và cách chạy lại: `webapp/docs/DANH_GIA_THUC_NGHIEM.md`.

### Slide 18. Tìm kiếm: C1 chấm điều kiện mềm
- **Mục tiêu:** chấm điều kiện mềm có đưa nhiều bài đúng yêu cầu lên đầu hơn không.
- **Dữ liệu:** 8.856 sản phẩm Amazon (980 điện thoại, 2.587 laptop, 5.289 tai nghe); 780 câu hỏi test do mô hình ngôn ngữ viết (4 loại bằng nhau: thông số, ngoại hình, thương hiệu, nhu cầu); chỉ số chính đo trên 200 câu.
- **Thiết lập:** giao thức ghi trước (`config/experiments/retrieval_study_v1.json`); tham số chọn trên validation (a = 0,2; b = 0,1; c = 0,8); test chạy một lần; hiệu chỉnh Holm.
- **Chỉ số:** tỷ lệ vị trí top-10 thỏa mọi yêu cầu; Recall@10; NDCG@10.

| Hệ | Thỏa mọi yêu cầu | Vi phạm | Bỏ trống | Recall@10 | NDCG@10 |
|---|---|---|---|---|---|
| BM25 | 0,403 | 0,492 | 0,000 | 0,177 | 0,112 |
| Hybrid không kiểm | 0,410 | 0,481 | 0,000 | 0,187 | 0,112 |
| Lọc cứng, bỏ bài vi phạm | 0,483 | 0,345 | 0,037 | 0,218 | 0,136 |
| Lọc cứng, bỏ cả bài chưa rõ | **0,530** | 0,290 | 0,086 | **0,236** | **0,154** |
| **C1** | 0,526 | 0,356 | 0,000 | 0,235 | 0,153 |

- **Kiểm định:** C1 − BM25 = +0,124 ([0,098; 0,151], p < 0,001); C1 − hybrid = +0,117 ([0,091; 0,144], p < 0,001); C1 − lọc cứng bỏ cả bài chưa rõ = −0,004 ([−0,013; 0,004], p = 0,41). Cổng an toàn Recall +0,047, đạt.
- **Theo ngành:** C1 0,384 (điện thoại), 0,609 (laptop), 0,588 (tai nghe). Theo loại câu: thông số 0,571; ngoại hình 0,584; thương hiệu 0,590; nhu cầu 0,360 (ít lợi nhất).
- **Bỏ từng thành phần (NDCG@10):** đầy đủ 0,153; bỏ a 0,148; bỏ b 0,151; bỏ c 0,146; không kiểm 0,112.
- **Kết luận được phép nói:** C1 đạt tiêu chí đặt trước. **Không** hơn bộ lọc cứng chặt, nhưng C1 luôn trả đủ 10 vị trí còn bộ lọc đó bỏ trống 8,6%.
- **Hạn chế:** câu hỏi tổng hợp tiếng Anh; một mô hình ngôn ngữ chấm, chưa có nhãn người; ba hệ số nằm ở mép lưới.

**Hình:** `docs/hinh/c1_ty_le_thoa.png`.

### Slide 19. Tìm kiếm: từng kênh, trọng số, tiếng Việt (C2)
- **Từng kênh đứng riêng (Recall@10, test):** BM25 0,177; BM25F 0,183; MiniLM 0,041; e5 0,083; CLIP ảnh 0,033.
- **C2 (hợp nhất thích ứng) không đạt.** Bộ chọn trọng số học được 0,108 NDCG@10 trên validation, thấp hơn trọng số cố định 0,123, nên dùng trọng số cố định. Trọng số cố định tốt nhất trên tập này là BM25 : văn bản : ảnh = 2 : 0 : 0,25.
- **Tiếng Việt (780 câu viết lại, báo cáo phụ):**

| Hệ | Recall@10 Anh | Recall@10 Việt | NDCG@10 Anh | NDCG@10 Việt |
|---|---|---|---|---|
| BM25 | 0,177 | 0,096 | 0,112 | 0,053 |
| Hybrid không kiểm | 0,187 | 0,100 | 0,111 | 0,055 |
| C1 | 0,235 | 0,138 | 0,153 | 0,088 |

- **Cần nói thẳng:** web dùng trọng số 1 : 1 : 0,5 : 1 (BM25, chữ, ảnh từ chữ, ảnh người dùng), do nhóm đặt cho bài đăng tiếng Việt, **khác** trọng số tốt nhất trên tập Amazon tiếng Anh; MiniLM đa ngữ chưa đo riêng trên bài đăng tiếng Việt.

**Hình:** `docs/hinh/c2_tung_kenh.png`, `docs/hinh/tieng_viet_so_voi_tieng_anh.png`.

### Slide 20. Hiểu câu hỏi và danh mục mẫu máy
**20a. Hiểu câu hỏi:** 20 câu, mỗi câu 15 ô kiểm (300 ô). Luật viết tay đúng **288/300**; mô hình ngôn ngữ đọc trước đúng **297/300**. **Hạn chế:** câu hỏi do mô hình viết, không độc lập; chưa có bộ câu hỏi người thật gán nhãn.
**20b. Độ phủ danh mục mẫu máy** (đo trên 125 bài kho demo, `webapp/docs/ket_qua/danh_muc_phu.json`):

| Ngành | Bài khớp một mẫu | Tỷ lệ |
|---|---|---|
| Điện thoại | 25 / 53 | 47% |
| Laptop | 17 / 48 | 35% |
| Tai nghe | 0 / 24 | 0% |
| Tất cả | 42 / 125 | 34% |

Thông số điền thêm được (số bài có giá trị, trước và sau): loại màn hình 0 → 30; tần số quét 0 → 30; pin điện thoại 5 → 25; công suất sạc 0 → 18; camera chính 0 → 23; pin laptop 0 → 11; cân nặng laptop 0 → 7. Ví dụ định tính: "điện thoại màn hình đẹp" trả Galaxy A54, S23, iPhone 14 là màn OLED, kèm nhãn nguồn.
**Hạn chế:** tai nghe trong kho demo là mẫu lạ chưa có trong danh mục; nguồn danh mục chưa đối chiếu hết với trang hãng.
**Hình:** `docs/hinh/danh_muc_do_phu.png`.

### Slide 21. Hiệu năng và kiểm thử hệ thống
- **Kiểm thử hệ thống:** 10/10 kịch bản đạt (`webapp/docs/ket_qua/ket_qua_he_thong.json`): tìm theo màu, theo RAM và giá; từ chối hàng sàn không bán; nhớ điều kiện giữa hai lượt; chào hỏi; trả lời hướng dẫn kèm nguồn; hội thoại người khác nhận 404; thả tim; bảng tin có gợi ý; gợi ý giá.
- **Thời gian tìm (25 lần, qua backend):** trung vị 0,17 đến 0,25 giây, p95 0,24 đến 0,39 giây, lớn nhất 0,27 đến 0,45 giây (hai lần đo cùng ngày). Gợi ý giá: trung vị 0,03 đến 0,05 giây.
- **Thời gian chat đầy đủ** (18 yêu cầu, gồm hai lần gọi mô hình ngôn ngữ): trung vị 2,29 giây, p95 6,18 giây, lớn nhất 6,22 giây.
- **Kiểm thử đơn vị:** 157 bài của dịch vụ AI đạt.
- **Hạn chế:** đo trên máy phát triển, kho 125 bài; chưa đo tải nhiều người dùng đồng thời.

### Slide 22. Định giá
- **Dữ liệu:** tin rao công khai (nguồn ghi `ai-train=no`, nên mô hình và dữ liệu chỉ dùng trong đồ án); chia 70/15/15 theo nhóm tin gần trùng; loại phụ kiện, tin hỏng, giá bất thường; xóa cụm giá khỏi tiêu đề và mô tả để mô hình không đọc đáp án.
- **Thiết lập:** 8 cấu hình CatBoost so với mốc "trung vị giá các máy tương tự"; chọn trên validation, test đọc một lần.

| Ngành | Tin train / val / test | Cách được chọn | Sai số giữa | Mốc trung vị | Lệch ≤ 20% |
|---|---|---|---|---|---|
| Laptop | 6.559 / 1.435 / 1.393 | CatBoost có từ tiêu đề | **12,5%** | 19,1% | 68,5% |
| Điện thoại | 8.486 / 1.786 / 1.761 | Trung vị | 12,8% | 12,8% | 62,5% |
| Tai nghe | 1.952 / 391 / 402 | CatBoost có từ tiêu đề | 32,9% (yếu) | 34,7% | 35,3% |

- **Khoảng giá** (phân vị 20% và 80% của sai số validation) chứa giá thật ở 56,6% / 60,8% / 64,9% số tin test.
- **Kết luận:** laptop tốt hơn mốc rõ rệt; điện thoại không hơn mốc nên dùng trung vị; tai nghe yếu. **Hạn chế:** giá rao, không phải giá bán; một nguồn dữ liệu.

**Hình:** `docs/hinh/dinh_gia_sai_so.png`.

### Slide 23. Hệ gợi ý
**23a. Đo trên web bằng người dùng giả lập** (`webapp/docs/ket_qua/mo_phong_goi_y.json`, cách đo ở `webapp/docs/DANH_GIA_THUC_NGHIEM.md`): 300 người dùng giả lập, 125 bài, 6 khẩu vị (ngành + dải giá). Chỉ số Hit@10.

| Phương pháp | Sở thích ổn định | Sở thích đổi giữa chừng |
|---|---|---|
| Ngẫu nhiên | 0,297 | 0,353 |
| Phổ biến | 0,303 | 0,307 |
| Không giảm dần, không đa dạng | 0,943 | 0,400 |
| Giảm dần | 0,940 | 0,467 |
| **Bản trên web (giảm dần + đa dạng hóa)** | 0,943 | **0,470** |

- **Giảm dần theo thời gian giúp khi sở thích đổi:** +0,067 Hit@10, khoảng tin cậy 95% [+0,037; +0,097]; không làm hại khi sở thích ổn định (−0,003).
- **Đa dạng hóa:** tăng độ đa dạng rất ít (ILD +0,006; số hãng +0,16), không làm giảm Hit@10.
- **Hạn chế quan trọng:** khẩu vị giả lập trùng với hai đặc trưng bộ gợi ý có dùng (loại hàng, giá), nên điểm tuyệt đối 0,94 thiên về có lợi. Đáng tin hơn là **chênh lệch giữa các cấu hình**. Không thay cho đo với người dùng thật.

**23b. Nghiên cứu trên Amazon Reviews 2023** (11.916 người dùng, 108.438 sản phẩm, 200.596 tương tác huấn luyện, 5 seed): hồ sơ nội dung (gần nhất với bản trên web) HR@10 0,19%, **thấp hơn** phương pháp phổ biến 0,55%. Nguyên nhân phân tích được: dữ liệu rất thưa (mỗi sản phẩm trung bình 2 lượt) và nhóm test điện thoại, laptop chỉ 185 và 126 người. Các đề xuất C3 (sản phẩm mới) và C5 (cổng theo ngành) **không đạt** theo tiêu chí đặt trước; chúng dựa trên mô hình đồ thị mà nhóm đã bỏ khỏi dự án.
**Hình:** `docs/hinh/goi_y_mo_phong.png`.

---

### Slide 24. Hạn chế và việc còn lại (1:00)
1. Nhiều tham số đặt tay chưa đo trên người dùng thật: ngưỡng nhu cầu, 0,2/0,1/0,8 (chọn trên validation của tập tổng hợp), trọng số kênh của web, trọng số hành vi.
2. Câu hỏi thử là tổng hợp, chưa có nhãn người và độ đồng thuận kappa.
3. Danh mục phủ 34% bài demo, tai nghe 0%; nguồn là Wikipedia và trang cửa hàng, chưa đối chiếu hết với trang hãng.
4. Hệ gợi ý trên web: chỉ đo được cơ chế bằng người dùng giả lập; trên Amazon chưa hơn phương pháp phổ biến.
5. Dữ liệu web là giả lập, chưa thử với người dùng thật.
6. Chưa làm: hợp nhất ứng viên của tìm kiếm và gợi ý; kiểm thử xâm nhập độc lập.

### Slide 25. Kết luận (0:30)
*"Đề tài ghép Multimodal RAG và hệ gợi ý trên cùng biểu diễn vector và kho dữ liệu. Đóng góp chính là một pipeline liền mạch, và cách xử lý thiếu thông tin: không bịa, nói rõ giá trị lấy từ bài, từ danh mục hãng, hay chưa rõ. Em xin cảm ơn cô."*

---

## 5. Cấu trúc quyển báo cáo (cô yêu cầu viết những phần mình hiểu)

| Chương | Nội dung | Gắn với slide |
|---|---|---|
| 1 | Phân tích tên đề tài, bài toán, mục tiêu | 2, 3, 4 |
| **2** | **Pipeline và kiến trúc dịch vụ AI:** từ offline đến đầu ra; chức năng AI cụ thể từng module; ví dụ minh họa (nhiều mô hình xử lý đa dạng dữ liệu) chạy trên Kaggle cùng các bước | 8 đến 14, 16 |
| **3** | **Tích hợp vào web:** kiến trúc, backend gọi API `/v1`, bảng tin trộn gợi ý, trợ lý, quản trị, bảo mật | 5 đến 7, 15, 17 |
| 4 | Thực nghiệm và đánh giá | 18 đến 23 |
| 5 | Hạn chế, kết luận | 24, 25 |

Mỗi mục chương 2 theo khuôn: **mục đích → module → input → output → ví dụ minh họa (notebook) → hạn chế**.

## 6. Câu cô có thể hỏi

| Câu hỏi | Trả lời ngắn, trung thực |
|---|---|
| "Simple RAG" nghĩa là gì ở đây? | Một lượt tìm, một lượt sinh. Không có vòng lặp tự quyết (agentic). |
| Multimodal ở đâu? | Vector chữ và vector ảnh của bài; tìm bằng chữ hoặc bằng ảnh người dùng gửi; thông số dạng bảng chuyển thành dòng chữ. |
| Vì sao ghép RAG và hệ gợi ý? | Cùng biểu diễn vector và kho dữ liệu; RAG phục vụ nhu cầu tức thời, gợi ý phục vụ sở thích lâu dài. Hợp nhất danh sách là việc tiếp theo. |
| Vì sao bỏ đồ thị? | Thống nhất với cô: sàn đồ cũ, mỗi món bán một lần; trên Amazon đồ thị không hơn rõ ràng. |
| Vì sao vector chữ không giúp trên Amazon mà web vẫn dùng? | Trên tập Amazon tiếng Anh, MiniLM riêng chỉ đạt Recall 0,041, thấp hơn BM25. Web dùng MiniLM đa ngữ cho bài tiếng Việt vì từ khóa bỏ sót câu diễn đạt khác chữ; chưa đo riêng trên bài tiếng Việt nên em nêu là hạn chế. |
| Gợi ý trên web đã hiệu quả chưa? | Cơ chế giảm dần có hiệu quả trong mô phỏng khi sở thích đổi (+0,067 Hit@10, có ý nghĩa), nhưng người dùng và khẩu vị đều giả lập. Trên Amazon hồ sơ nội dung chưa hơn phương pháp phổ biến. |
| Mô hình ngôn ngữ hiểu sai thì sao? | Mã kiểm lại từng trường; không đạt thì bỏ trường đó hoặc dùng luật dự phòng. Notebook mục E0 cho thấy trực tiếp. |
| Bảo mật cơ chế nào quan trọng nhất cho phần AI? | Dịch vụ AI chỉ nhận yêu cầu có khóa nội bộ; hạn mức 300 lượt gọi mô hình ngôn ngữ mỗi ngày; ảnh người dùng gửi không lưu; hội thoại riêng tư (người khác nhận 404). |
| Dữ liệu định giá có hợp pháp không? | Tin rao công khai, nguồn ghi không cho huấn luyện AI, nên chỉ dùng trong đồ án. Nhóm đã công bố tệp mô hình để kiểm tra đồ án (ghi trong `THIRD_PARTY_NOTICES.md`), không công bố dữ liệu tin rao. |
| Danh mục có đáng tin không? | Mỗi mẫu có đường dẫn nguồn và ngày tra; để trống nếu nguồn không nói rõ. Chưa đối chiếu hết với trang hãng. |
| Đóng góp riêng của em? | Tìm kiếm, trợ lý, quản trị; cách kiểm điều kiện ba trạng thái; bảng nhu cầu, danh mục mẫu máy; kiểm tra câu trả lời. Gợi ý và định giá do hai bạn trong nhóm làm. |

## 7. Việc phải làm trước buổi báo cáo

**Đã làm hôm nay:** chạy lại kiểm thử hệ thống (10/10, sạch phần đồ thị); đo độ phủ danh mục; chạy mô phỏng gợi ý; vẽ lại sơ đồ (gợi ý, trợ lý, tổng quan, kiến trúc, bảo mật, chức năng); đưa hình, kết quả đo và mã đo lên GitHub.

**Còn lại cho bạn:**
1. **Chụp ảnh màn hình giao diện** khi chạy demo (danh sách ở `docs/hinh/README.md`), vì chưa có ảnh mới.
2. Bật Docker và frontend (cổng 3000), đăng nhập, chạy thử đủ 8 bước demo. **Quay video 3 phút** dự phòng.
3. **Kiểm lại các số** ở slide 18, 19, 22 với báo cáo mới nhất; các số này lấy từ báo cáo kết quả của nhóm, mình chưa tự tính lại từ kết quả gốc.
4. **Hỏi hai bạn trong nhóm** về slide 13 và 22 (gợi ý và định giá); nhờ họ hỏi lại ít nhất 5 câu.
5. Tập nói thành tiếng ít nhất 2 lần, bấm giờ; hỏi cô thời gian thật.
6. Chia sẻ notebook Kaggle cho người xem (hiện riêng tư).

## 8. Điều không nên nói quá

- Không nói đã đánh giá ngưỡng nhu cầu, danh mục hay mô hình hiểu câu trên dữ liệu người thật: **chưa**.
- Không nói hệ gợi ý trên web "tốt hơn" khi chưa có người dùng thật: chỉ nói cơ chế giảm dần có ích trong mô phỏng.
- Không nói "đồ thị gợi ý đang chạy": đã bỏ khỏi web.
- Không nói C3, C5 đạt: **không đạt**.
- Không nói đã đáp ứng yêu cầu "hai đề xuất vượt baseline mạnh nhất".
- Không nói danh mục đầy đủ: 189 mẫu, phủ 34% bài demo.
- Không nói đã kiểm thử xâm nhập.
