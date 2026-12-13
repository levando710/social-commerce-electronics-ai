# Tích hợp AI vào TechMarket

## Kiến trúc

```
React ──HTTP/SSE──> Spring Boot (xác thực, quyền xem, giới hạn tần suất)
                      │  nội bộ, header X-AI-Token
                      ▼
                    ai-service (FastAPI, Python)
                      ├─ chỉ mục bài đăng (đồng bộ từ Spring qua PostIndexingListener)
                      ├─ truy hồi lai và kiểm ràng buộc ba trạng thái
                      ├─ gợi ý (gồm bài mới chưa có tương tác)
                      └─ sinh câu trả lời kèm bằng chứng (có chế độ dự phòng không cần LLM)
```

Trình duyệt không gọi thẳng `ai-service`. Chỉ bài `status = AVAILABLE` và `visibility = PUBLIC`, không thuộc nhóm
riêng tư, được đưa vào chỉ mục. Bài đổi sang trạng thái khác phải bị gỡ khỏi chỉ mục.

## API của ai-service

Mọi đường dẫn `/v1/**` yêu cầu header `X-AI-Token` bằng biến môi trường `AI_SERVICE_TOKEN`.

| Phương thức | Đường dẫn | Việc |
|---|---|---|
| GET | `/health` | trạng thái, số bài trong chỉ mục, chế độ trả lời, tên mô hình LLM và thông tin các kênh truy hồi |
| PUT | `/v1/posts/{postId}` | thêm hoặc cập nhật một bài (idempotent) |
| DELETE | `/v1/posts/{postId}` | gỡ bài |
| POST | `/v1/events` | ghi tương tác `VIEW`, `SAVE`, `UNSAVE`, `LIKE`, `UNLIKE` (thả/bỏ tim), `COMMENT`, `MESSAGE` (nhắn người bán về bài); từ 1.8.0 mỗi dòng có thêm giờ UTC (`created_at`), dòng cũ để trống |
| POST | `/v1/searches` | `{userId, query, categorySlug?}`: ghi điều kiện hiểu được từ lần tìm ngoài trợ lý |
| POST | `/v1/search` | tìm kiếm có kiểm ràng buộc |
| GET | `/v1/recommendations?userId=&limit=` | gợi ý cho người dùng theo nội dung; không có lịch sử thì trả bài mới nhất và ghi rõ lý do. Mỗi kết quả `{postId, score, reason, basis}`; `basis` là mã ổn định của lý do: `similar`, `category`, `search`, `specs`, `newest` |
| POST | `/v1/chat` | hội thoại, trả về theo luồng SSE |

### Bài đăng

```json
{"title": "...", "description": "...", "categorySlug": "dien-thoai", "brand": "Samsung", "model": "Galaxy S23",
 "price": 9500000, "condition": "LIKE_NEW", "conditionPercent": 98,
 "specs": {"ramGb": 8, "storageGb": 256, "batteryHealth": 91, "screenInch": 6.1},
 "location": "Hà Nội", "imageUrls": ["..."], "status": "AVAILABLE", "visibility": "PUBLIC",
 "authorId": 12, "updatedAt": "2026-11-26T10:00:00Z"}
```

Sàn chỉ có ba ngành hàng nên `categorySlug` là `dien-thoai`, `laptop` hoặc `tai-nghe`. Hỏi món khác (phụ kiện,
máy tính bảng, đồng hồ) tạo ràng buộc danh mục `ngoai-pham-vi`, trợ lý trả lời là sàn không bán. `specs` là đối tượng phẳng, có thể thiếu
mọi khóa. Tai nghe dùng thêm `connectivity` (`wired`/`wireless`) và `noiseCancelling` (boolean). Danh sách ô thông số
của từng ngành nằm ở `frontend/src/specs.js`; trợ lý chỉ kiểm ràng buộc trên RAM, bộ nhớ, sức khỏe pin, cỡ màn hình,
màu, kết nối, chống ồn, thương hiệu và giá. Các ô còn lại (CPU, card đồ họa…) chỉ để hiển thị.

### Tìm kiếm

Yêu cầu: `{"query": "laptop dell ram 16gb dưới 15 triệu", "userId": 3, "limit": 10}`

```json
{"constraints": [{"name": "category", "operator": "eq", "value": "laptop"},
                 {"name": "ramGb", "operator": "gte", "value": 16},
                 {"name": "price", "operator": "lte", "value": 15000000}],
 "results": [{"postId": 5, "score": 0.0312, "state": "UNKNOWN",
              "channels": {"bm25": 2, "text": 1, "image": null},
              "citedImage": null,
              "warnings": [{"field": "specs.storageGb", "message": "Bộ nhớ nằm ngoài khoảng thông thường, cần kiểm tra lại."}],
              "checks": [{"name": "ramGb", "required": ">= 16", "observed": null, "state": "UNKNOWN", "source": null}]}]}
```

Trạng thái của một ràng buộc: `SATISFIED` (dữ liệu của bài xác nhận), `UNKNOWN` (bài không có dữ liệu),
`VIOLATED` (dữ liệu của bài mâu thuẫn). Trạng thái của bài là trạng thái xấu nhất trong các ràng buộc.

Toán tử: `eq`, `gte`, `lte`, và từ 1.9.0 có `ne` (không bằng) cho thương hiệu và màu bị từ chối ("không phải Samsung",
"không phải màu trắng"); bài khớp giá trị bị từ chối là `VIOLATED`, bài không có dữ liệu là `UNKNOWN`.

**Nhu cầu phổ biến (từ 1.10.0).** `ai-service/config/needs.json` ghi các nhu cầu thường gặp ("chơi game", "đồ họa", "pin
trâu", "đi tàu xe ồn"...) và mỗi nhu cầu ứng với điều kiện nào trên thông tin dự án đang có (RAM, bộ nhớ, màn hình, sức khỏe
pin, chống ồn, kết nối, `chipTier`), theo từng loại hàng. Điều kiện sinh ra từ nhu cầu có thêm khóa `need` (giao diện hiện
tên nhu cầu khi rê chuột). Điều kiện người mua tự nêu (ví dụ RAM 16GB) không bị ghi đè. Nhu cầu chưa có trường dữ liệu
tương ứng (chụp ảnh đẹp, vì chưa có trường camera) không sinh điều kiện, chỉ nằm trong câu tìm. `chipTier` không do người bán
điền: nó được suy từ trường `cpu` hoặc tiêu đề bằng luật viết tay (`recommend.interest.chip_tier`, thang 1 đến 5), nên bài
không nêu chip là `UNKNOWN`. Mọi ngưỡng đặt tay theo `docs/knowledge/chon-may-va-thong-so.md`, chưa được đánh giá.
`scripts/build_needs_doc.py` sinh `docs/knowledge/nhu-cau-pho-bien.md` từ cùng file này để lời khuyên và điều kiện không
lệch nhau. Từ phiên bản 2.0 của `needs.json` có 58 nhu cầu cho điện thoại, laptop và tai nghe (chơi game, màn hình đẹp, mượt,
sáng, pin trâu, sạc nhanh, chụp ảnh, zoom, selfie, loa hay, chống nước, cổng kết nối, bàn phím, chống ồn, chơi game có mic...).

**Danh mục mẫu máy (`config/catalog/*.json`, `search/catalog.py`).** Người bán và người mua thường không biết thông số
(bài chỉ ghi "iPhone 14"). Danh mục lưu, theo từng mẫu, thông số hãng công bố (tấm nền, tần số quét, độ sáng, pin mAh, sạc W,
camera, loa stereo, chuẩn chống nước, cân nặng...), kèm đường dẫn nguồn và ngày tra. Bài đăng được nhận ra mẫu máy bằng hãng,
mẫu máy và tiêu đề (tên dài nhất thắng; biến thể không có trong danh mục như "Pro", "Max", "Ultra", "Plus" không bị nhầm với
mẫu cơ bản). Thông số người bán không ghi sẽ được lấy từ mẫu máy; giá trị người bán ghi luôn thắng. Kết quả kiểm có thêm
`basis: "catalog"` và câu trả lời phải nói "theo thông số hãng cho mẫu này". Giá trị không có nguồn thì để trống, điều kiện đó là
`UNKNOWN`, không điền theo trí nhớ. Hiện danh mục có 107 mẫu điện thoại, 38 mẫu laptop và 44 mẫu tai nghe (hãng phổ biến ở Việt Nam; nguồn là Wikipedia, trang thông số của Apple, Microsoft, ASUS và trang thông số của cửa hàng Thế Giới Di Động, CellphoneS); các hãng và dòng khác chưa có. Nhiều mẫu chưa đối chiếu với trang chính hãng.

**Mô hình ngôn ngữ đọc câu hỏi trước (từ 1.10.0).** Khi có `AI_LLM_API_KEY` và `AI_LLM_MODEL`, mỗi tin nhắn của trợ lý
(trừ lời chào) được gửi tới nhà cung cấp mô hình để đóng gói thành điều kiện, mã nhu cầu và một câu tìm ngắn
(`search/llm_understanding.py`). Mô hình chỉ đề xuất; mã kiểm lại từng trường: hãng và màu phải là loại sàn biết và phải
xuất hiện trong câu hỏi, số phải hợp lý, mã nhu cầu phải nằm trong `needs.json`; trường nào không qua thì bỏ, không đoán.
Câu tìm ngắn của mô hình (nếu có) thay câu gốc khi tìm; câu gốc vẫn dùng để viết câu trả lời. Mô hình cũng được xem các điều
kiện đang áp dụng trong phiên (`previous`) và trả thêm `clearPrevious` (người mua đổi ý, bỏ hết điều kiện cũ),
`dropPrevious` (bỏ riêng vài điều kiện, theo tên hoặc theo mã nhu cầu, ví dụ "bỏ tiêu chí chơi game" giữ lại giá) và `intent`
(`guide` nếu là câu hỏi kiến thức, `search` nếu là tìm hàng; chỉ `guide` mới đi tra tài liệu hướng dẫn, nên chữ "chọn" trong
"không cần chọn mấy máy đó nữa" không còn bị hiểu nhầm là câu hỏi hướng dẫn). Mã chỉ nhận tên điều kiện và mã nhu cầu có thật.
Khi mô hình tắt thì luật tự hiểu "đổi ý", "bỏ hết điều kiện" là bỏ tất cả, còn bỏ riêng từng điều kiện thì chưa làm được.
Khi mô hình tắt, hết hạn mức
ngày, quá 6 giây hoặc trả kết quả không dùng được thì quay về bộ luật `search/constraints.py` (cùng bảng nhu cầu).
`AI_UNDERSTANDING=rules` tắt bước này. Sự kiện `done` có `"understanding": "llm"` khi mô hình đã đọc câu hỏi. Mỗi tin nhắn
tốn tối đa 2 lượt trong hạn mức ngày (đọc câu hỏi và viết câu trả lời). `POST /v1/search` và `/v1/searches` (trang tìm
từ khóa) vẫn dùng luật, không gọi mô hình. **Câu hỏi của người mua được gửi ra ngoài tới nhà cung cấp mô hình.** Bước này
đã thử trên 20 câu tự soạn (xem `Y_TUONG_CAI_TIEN.md`), chưa đo trên bộ câu độc lập.
`source` cho biết giá trị lấy từ đâu (`specs.ramGb`, `price`, `title`...). Không suy đoán thông số từ ảnh hay đánh giá.

Mỗi kênh trong `channels` trả thứ hạng bắt đầu từ 1 hoặc `null` nếu bài thiếu hạng hoặc kênh có trọng số 0.
`citedImage` chứa `{"url": "..."}` với URL công khai gốc của ảnh khớp nhất trong kênh ảnh đang dùng.
Với cấu hình hiện tại, trường này có ảnh khi kênh `photo` tìm được ảnh khớp. Các trường hợp còn lại trả `null`.
Ảnh chỉ dùng để đo độ liên quan và minh họa. Việc xác nhận thông số dựa trên dữ liệu văn bản hoặc trường có cấu trúc của bài.

`warnings` nêu các điểm cần kiểm tra lại dựa trên dữ liệu bài đăng, chẳng hạn dung lượng ghi ở tiêu đề khác dung lượng đã nhập,
sức khỏe pin thấp ở máy mới hoặc giá rất thấp so với danh mục. Các ngưỡng nằm trong `config/warnings.json`.
Cảnh báo không ảnh hưởng điểm hay trạng thái ràng buộc. Câu trả lời theo mẫu thêm một dòng ngắn cho mỗi bài được nhắc đến có cảnh báo.

### Xếp hạng (C1)

`điểm = RRF / RRF_tối_đa + a × (số ràng buộc thỏa) − b × (số chưa xác định) − c × (số vi phạm)`, với `0 ≤ b < c`.
`RRF_tối_đa` là tổng trọng số các kênh đang dùng chia cho `k0 + 1`. Khi tổng bằng 0, phần điểm RRF bằng 0.
Danh mục là bộ lọc cứng. Khi truy vấn có ràng buộc danh mục, chỉ xét bài thuộc đúng danh mục. Các ràng buộc còn lại là ràng buộc mềm.

Bộ tìm kiếm của `web_coefficients_v1` đạt trên test tiếng Việt sau hiệu chỉnh Holm và qua phép kiểm tra tiếng Anh.
Phiên bản `1.12.0` dùng BM25 với `k1 = 1,2`, `b = 0,9` và C1 với `a = 0,8`, `b = 0,2`, `c = 3,2`.

RRF cộng `trọng số / (k0 + thứ hạng)` cho mỗi kênh có hạng. Cấu hình dùng `k0 = 100` và lấy tối đa 100 bài mỗi kênh.
Trọng số BM25 là 2, văn bản là 0,25 và ảnh theo chữ là 0,25. Kênh có trọng số 0 được bỏ qua khi xếp hạng.
Thực nghiệm chọn ảnh theo chữ bằng 0. Sàn giữ 0,25 để câu hỏi bằng chữ vẫn xét được ảnh tin đăng (màu, ngoại hình)
và có ảnh trích dẫn. Phân tích bổ sung không thấy khác biệt có ý nghĩa so với mức 0
([kết quả](../../rag/artifacts/evaluation/web_coefficients_v1_posthoc_image/summary.md)).
Kênh `photo` có trọng số 4 và chỉ có hạng khi dùng được ảnh người mua gửi. Kết quả test ảnh mô phỏng đạt sau hiệu chỉnh Holm.
[Kết quả thực nghiệm hệ số](../../rag/artifacts/evaluation/web_coefficients_v1).
Kênh văn bản so sánh truy vấn tiếng Việt hoặc tiếng Anh với vector của tiêu đề, thương hiệu, mẫu máy, mô tả và tên danh mục.
Kênh ảnh theo chữ mã hóa truy vấn vào cùng không gian với ảnh bài đăng và lấy ảnh có độ tương đồng cao nhất.

### Hội thoại (SSE)

Yêu cầu: `{"userId": 3, "sessionId": "...", "message": "..."}`. Ràng buộc được cộng dồn qua các lượt trong cùng phiên;
lượt mới ghi đè ràng buộc cùng tên. Khi đổi sang ngành hàng khác, chỉ giữ ràng buộc giá. "bỏ giới hạn giá",
"giá nào cũng được" gỡ ràng buộc giá; "xóa hết điều kiện" gỡ tất cả.

Sự kiện, theo thứ tự: `constraints`, `results` (cùng trường với kết quả tìm kiếm), nhiều `token` (`{"text": "..."}`),
`evidence` (`[{"postId", "field", "value"}]`), `done` (`{"mode": "template"|"llm", "warnings": []}`).
Câu trả lời dựa trên bằng chứng và nêu rõ các ràng buộc không đạt hoặc chưa xác định.

**Tìm bằng ảnh.** Yêu cầu có thể thêm `"image"`: ảnh dạng base64, không rỗng và không quá 5 MB (sai thì trả 422).
`message` có thể rỗng. Khi có ảnh, lượt đó luôn là tìm hàng (không rẽ sang lời chào hay câu hỏi hướng dẫn). Ảnh được
mã hóa bằng cùng mô hình với ảnh bài đăng và so với mọi vector ảnh (bài nào cũng lấy ảnh giống nhất) trong một kênh
riêng tên `photo`, hợp nhất bằng RRF cùng các kênh khác; trong `results[].channels` có thêm khóa `photo` (hạng hoặc
`null`) và `citedImage` ưu tiên ảnh khớp với ảnh người mua gửi. Ảnh chỉ nằm trong bộ nhớ lúc tìm, không được lưu. Nếu
không dùng được ảnh (mô hình tắt, quá thời gian, ảnh hỏng) thì kết quả chỉ dựa trên chữ và `done.warnings` có
`"image_unavailable"`.

Backend nhận ảnh qua `POST /api/v1/ai/chat` dạng `multipart/form-data` (`sessionId`, `message` có thể rỗng, `image`);
yêu cầu JSON không ảnh vẫn như cũ. Ảnh được kiểm tra loại file bằng magic bytes, giới hạn điểm ảnh, xoay theo EXIF,
bỏ siêu dữ liệu rồi thu nhỏ (cạnh dài tối đa 400 px) như ảnh tải lên; chỉ bản nhỏ được gửi sang dịch vụ AI và
không bản nào được lưu. File không phải ảnh bị từ chối (415) trước khi bắt đầu luồng. Lịch sử lưu chữ của lượt; lượt
chỉ có ảnh lưu thành `(Tìm bằng ảnh)`, ảnh không được lưu. Giới hạn tần suất dùng chung `ai-chat`.

## Gợi ý trộn trong bảng tin

`GET /api/v1/feed` của người đã đăng nhập trộn bài gợi ý vào bảng tin (`feed/service`). Khách không có gợi ý.

- Một trang 10 mục theo thứ tự `N C C N C C N C C N` (N bài thường theo thời gian, C gợi ý theo nội dung); trang cỡ
  khác lặp hoặc cắt mẫu này, tổng số mục không quá `size`. Hết gợi ý (hoặc AI tắt, lỗi, chưa có lịch sử) thì ô đó lấy
  bài thường.
- Trang đầu gọi `/v1/recommendations` một lần (`limit=60`). Chỉ dùng `basis` `similar`, `category`, `search`, `specs`.
  Bỏ bài của chính mình, đã lưu, đã thả tim, cũ hơn 30 ngày, không còn được xem; giữ tối đa 30 bài.
- Hàng đợi và các bài đã chèn nằm trong `nextCursor`, nên trang sau không gọi AI. Mỗi bài xuất hiện đúng một lần: bài
  đã chèn bị loại khỏi truy vấn bài thường, bài đã tới lượt ở vị trí thường thì bỏ khỏi hàng đợi. Lượt chia sẻ không
  bị ảnh hưởng. Quyền xem được kiểm tra lại ở mọi trang.
- Mục được gợi ý có `recommendation: {basis, reason}`, các mục khác là `null`.
- Thời gian chờ riêng: `AI_FEED_CONNECT_TIMEOUT` (300ms), `AI_FEED_READ_TIMEOUT` (800ms). Kết quả được nhớ 60 giây
  cho mỗi người. Khi lỗi: bỏ qua AI 30 giây.
  Không tính vào giới hạn `ai-recommendations`; `GET /api/v1/ai/recommendations` vẫn như cũ.

## Gợi ý giá rao

`POST /v1/price-estimate` trả giá khi đã nạp mô hình của loại hàng. Thực nghiệm `web_coefficients_v1` chọn trả giá
cả khi thiếu hãng, dòng máy hoặc thông số chính. Phản hồi vẫn nêu thông số thiếu và các cảnh báo về độ tin cậy.
Các ngưỡng 20 tin tương tự và sai số trung vị 25% dùng để báo cáo. Loại hàng chưa có mô hình trả `available: false`.
[Kết quả kiểm tra cổng giá](../../rag/artifacts/evaluation/web_coefficients_v1).

## Bật mô hình ngôn ngữ

Dịch vụ dùng chế độ theo mẫu mặc định. Để bật LLM bằng Docker Compose, đặt `AI_LLM_MODEL` thành tên mô hình
được nhà cung cấp hỗ trợ và thêm `AI_LLM_API_KEY` vào `backend/.env`. Git bỏ qua tệp này theo `backend/.gitignore`.
Từ thư mục `backend/`, chạy `docker compose up -d --build ai-service` để nạp cấu hình. Khi chạy trực tiếp,
đặt cùng các biến vào môi trường của tiến trình Python. `/health` trả `mode` theo cấu hình và `model` là tên
mô hình khi bật LLM hoặc `null` khi dùng chế độ theo mẫu. `done.mode` cho biết chế độ thực sự dùng cho lượt đó.

| Biến môi trường | Mặc định | Ý nghĩa |
|---|---|---|
| `AI_LLM_API_KEY` | Rỗng | Khóa nhà cung cấp, gửi bằng header `Authorization: Bearer`. |
| `AI_LLM_MODEL` | Rỗng | Tên mô hình. Cần có cả tên mô hình và khóa để bật LLM. |
| `AI_LLM_BASE_URL` | `https://api.openai.com/v1` | Dịch vụ thêm `/chat/completions` vào cuối. Bắt buộc HTTPS, riêng HTTP được phép với `localhost`, `127.0.0.1` và `::1`. |
| `AI_LLM_TIMEOUT_SECONDS` | `10` | Thời gian tối đa cho bước sinh câu trả lời. Dịch vụ giới hạn ở 12 giây và dùng phần thời gian còn lại trong ngân sách 15 giây của lượt chat. |
| `AI_LLM_MAX_OUTPUT_TOKENS` | `500` | Số token đầu ra tối đa yêu cầu từ nhà cung cấp. |
| `AI_LLM_DAILY_REQUEST_LIMIT` | `200` | Hạn mức chung theo ngày UTC. Mỗi lần gọi được ghi vào SQLite trước khi gửi, kể cả khi nhà cung cấp trả lỗi. Khởi động lại giữ nguyên bộ đếm. Giá trị `0` chặn mọi lượt gọi. |

Với Gemini, đặt `AI_LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/` và dùng tên mô hình Gemini.
[Tài liệu tương thích OpenAI của Gemini](https://ai.google.dev/gemini-api/docs/openai).

Dữ liệu gửi đi gồm câu hỏi hiện tại (tối đa 1.000 ký tự) và tối đa ba bài đầu theo thứ hạng.
Mỗi bài chỉ có mã bài, các trường bằng chứng, kết quả kiểm tra ràng buộc và cảnh báo. Mỗi giá trị chuỗi của bài
được giới hạn 256 ký tự. Dữ liệu bài gửi đi không gồm ảnh, mã người dùng, mã phiên hay lịch sử hội thoại.
Ràng buộc tích lũy có thể xuất hiện trong kết quả kiểm tra. Câu hỏi và dữ liệu bài được đặt trong một khối JSON riêng.
Chỉ dẫn hệ thống yêu cầu mô hình bỏ qua mọi chỉ dẫn bên trong dữ liệu, trả lời theo ngôn ngữ câu hỏi, chỉ dùng
bằng chứng đã gửi và trích dẫn bài theo dạng `#<id>`.

Dịch vụ kiểm tra toàn bộ câu trả lời trước khi phát sự kiện `token`. Câu trả lời phải có nội dung, dài tối đa
3.000 ký tự, có ít nhất một trích dẫn, chỉ trích dẫn bài đã gửi và không chứa URL. Dịch vụ không ghi nhật ký khóa,
lời nhắc hay nội dung phản hồi thô. Khi không có bài, dịch vụ dùng mẫu ngay và không gọi mô hình.
Nếu bước sinh câu trả lời gặp lỗi, dịch vụ dùng mẫu và gửi một mã trong `done.warnings`. Mỗi lượt chỉ thử gọi một lần.

| Mã | Ý nghĩa |
|---|---|
| `llm_timeout` | Hết thời gian chờ mô hình. |
| `llm_quota` | Nhà cung cấp trả HTTP 429 hoặc mã lỗi hạn mức. |
| `llm_provider_error` | Lỗi cấu hình, kết nối, HTTP, cấu trúc phản hồi hoặc bộ đếm SQLite. |
| `llm_invalid_answer` | Câu trả lời không qua kiểm tra hoặc bị cắt dở. |
| `llm_daily_limit` | Dịch vụ đã đạt giới hạn lượt gọi trong ngày UTC. |

## Nội bộ ai-service

Ba giao diện tách rời để thay bằng mô hình đã huấn luyện mà không đổi API:

- `Retriever.search(query, limit) -> [(postId, score)]`: các kênh BM25, vector văn bản và vector ảnh chạy riêng
  rồi hợp nhất bằng RRF. BM25 bỏ dấu tiếng Việt khi so khớp. Từ phiên bản 1.8.0, thông số người bán điền (`specs`:
  RAM, bộ nhớ, màn hình, pin, màu, chống ồn và vài trường khác) được ghép thành một dòng như
  `RAM 12GB, bộ nhớ 256GB, màu tím` (`search/spec_text.py`). BM25 đọc dòng này, còn bộ mã hóa văn bản đọc nó **trước** mô tả
  (bộ mã hóa chỉ đọc phần đầu của văn bản dài). Vì văn bản mã hóa đổi, bài đã lập chỉ mục sẽ tính lại vector văn bản
  ở lần PUT hoặc lập lại chỉ mục kế tiếp.
- **Hỏi tiếp trong cùng phiên chat** (`search/follow_up.py`): một câu ngắn (tối đa 6 từ) chỉ thêm hoặc bỏ điều kiện, cùng
  ngành hàng, được tìm cùng với phần mô tả của câu trước ("điện thoại màu tím chụp đẹp" rồi "dưới 15 triệu thôi").
  Đổi ngành hàng, "bỏ hết điều kiện" hoặc một câu không có điều kiện thì bắt đầu lại. Các câu gõ chỉ nằm trong bộ nhớ
  (tối đa 1000 phiên, mất khi khởi động lại), không ghi vào cơ sở dữ liệu. Chưa được đánh giá bằng phép đo.
- `Recommender.recommend(userId, limit) -> [(postId, score, reason)]`: độ gần nội dung (vector chữ và ảnh, tỉ lệ
  `recommendation.text_weight`) với các bài đã xem, lưu, nhắn người bán, cộng `category_weight` × tỷ trọng loại hàng,
  `spec_weight` × độ gần cấu hình và giá (`recommend/interest.py`), `search_weight` × độ khớp lần tìm gần đây. Sự kiện cũ nhẹ dần: trọng số giảm một nửa cho mỗi `history_half_life` (20) sự kiện mới hơn (0 là tắt). Sau khi
  chấm, danh sách được đa dạng hóa theo MMR (`diversity` = 0,7): chọn dần từng bài, mỗi bài được 70% điểm theo độ phù hợp
  trừ 30% theo độ giống với bài đã chọn (cosine vector nội dung). Giá trị 1 tắt phần phạt.
  Giữ bộ hệ số hiện tại vì bộ gộp của `web_coefficients_v1` không đạt trên RetailRocket.
  Chỉ lưu điều kiện hiểu được từ lần tìm. Hai tham số dùng lịch sử tìm kiếm thiếu dữ liệu đánh giá.
- `TemplateAnswerGenerator` sinh câu trả lời theo mẫu. `LLMAnswerGenerator` trả câu trả lời đã kiểm tra
  khi môi trường có cả khóa và tên mô hình.

SQLite lưu bài và vector trong cùng file (`AI_DB_PATH`). Mỗi bài có tối đa một vector văn bản và bốn vector ảnh theo
`config/encoders.json`. PUT dùng lại vector khi nội dung văn bản hoặc URL ảnh và định danh mô hình vẫn giống nhau.
Khi cập nhật hoặc xóa bài, vector cũ được gỡ cùng giao dịch SQLite. Nếu tải ảnh, mã hóa hoặc chờ mô hình quá hạn,
PUT vẫn lưu bài để BM25 có thể tìm thấy. Gửi lại PUT để bổ sung vector còn thiếu. Sau khi bật local cho dữ liệu
đã có hoặc đổi revision mô hình, quản trị viên có thể lập lại chỉ mục qua `POST /api/v1/admin/ai/reindex` của Spring.

## Cấu hình bộ mã hóa

- `AI_ENCODERS=off` là mặc định và chỉ dùng BM25. `AI_ENCODERS=local` bật ba mô hình Sentence Transformers trên CPU.
  Tên và revision nằm trong `config/encoders.json`. Revision `null` dùng snapshot của nhánh mặc định trong bộ nhớ đệm.
- Chạy `python download_models.py` trong `ai-service/` trước khi bật chế độ local và dùng cùng `HF_HOME` lúc chạy.
  Docker tải mô hình trong lớp build riêng và dùng cache đó khi chạy ngoại tuyến. Mô hình được nạp khi có yêu cầu đầu tiên
  cần bộ mã hóa hoặc gọi `/health`.
- `/health` trả thêm `retrieval.channels`, `retrieval.models` (tên mô hình và revision cấu hình),
  `retrieval.rankingVersion` và `retrieval.encoderStatus` (`off`, `loading`, `ready`, `error`).
  Danh sách kênh ở đây phản ánh khả năng của bộ mã hóa. Trọng số xếp hạng lấy từ `ranking.json`.
  Khi đang nạp hoặc nạp lỗi, dịch vụ tiếp tục phục vụ qua BM25.
- Để lập chỉ mục ảnh cần cả `AI_FILES_PUBLIC_BASE` và `AI_FILES_INTERNAL_BASE`. Compose ánh xạ
  `http://localhost:8080/files` sang `http://app:8080/files`, nơi Spring phục vụ tệp đã lưu.
  Dịch vụ chỉ tải đường dẫn hợp lệ bên dưới tiền tố công khai, qua địa chỉ nội bộ đã cấu hình. Mỗi ảnh JPEG, PNG
  hoặc WebP có giới hạn 5 MiB, 12 triệu pixel và 1,5 giây tải. Chuyển hướng bị từ chối. Ngân sách lập chỉ mục
  mặc định là 8 giây mỗi PUT.
- Khi ảnh lưu trên Cloudinary, đặt `CLOUDINARY_CLOUD_NAME` cho dịch vụ AI. Dịch vụ tải thẳng ảnh bên dưới
  `https://res.cloudinary.com/<cloud>/image/upload/` với giới hạn 4 giây; các giới hạn khác giữ nguyên.
  Dịch vụ AI không cần API key hay API secret.
