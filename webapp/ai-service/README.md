# TechMarket AI Service

Dịch vụ FastAPI nội bộ cho TechMarket. Dịch vụ lưu chỉ mục bài đăng, tương tác và ràng buộc hội thoại trong SQLite. BM25 tìm bài theo văn bản đã bỏ dấu tiếng Việt. Công thức RRF và các ràng buộc mềm quyết định thứ tự kết quả. Gợi ý dựa trên nội dung, loại hàng, cấu hình và giá của những bài người dùng đã quan tâm.

## Cấu trúc mã

```
ai-service/
  main.py                 API FastAPI: nối các phần bên dưới, không chứa luật tìm kiếm
  settings.py             cấu hình xếp hạng và gợi ý (đọc config/ranking.json)
  store.py                SQLite: bài, vector, sự kiện, phiên chat
  search/                 tìm kiếm và xếp hạng
    llm_understanding.py    mô hình ngôn ngữ đọc câu hỏi trước, mã kiểm lại từng trường
    needs.py                nhu cầu phổ biến thành điều kiện (đọc config/needs.json)
    constraints.py          bộ luật tách điều kiện (dự phòng) và kiểm điều kiện với bài
    follow_up.py            giữ ý mô tả khi hỏi tiếp
    spec_text.py            thông số người bán thành một dòng chữ
    retrieval.py            kênh BM25 và kênh vector
    ranking.py              hợp nhất RRF và chấm C1
    embeddings.py, encoders.py, image_files.py   mã hóa chữ và ảnh
  assistant/              trợ lý chat
    smalltalk.py            chào hỏi
    knowledge.py            trả lời câu hỏi hướng dẫn từ tài liệu
    answers.py              câu trả lời theo mẫu và bằng chứng
    llm.py                  câu trả lời bằng mô hình ngôn ngữ (DeepSeek, OpenAI...)
  recommend/              gợi ý
    recommender.py          gợi ý theo nội dung
    interest.py             sở thích suy từ lịch sử và lần tìm
    graph_model.py          ánh xạ mô hình đồ thị (thử nghiệm)
  listing/                kiểm tra tin đăng
    price.py                gợi ý giá
    listing_features.py, listing_warnings.py
  config/                 ranking.json, warnings.json, encoders.json, graph_mapping.npz
  tests/
```

Quy ước: `search` không phụ thuộc `assistant` hay `recommend`; `assistant` và `recommend` được dùng `search`. Mã mới đặt vào gói
đúng nhóm; thêm gói mới thì phải thêm dòng `COPY` tương ứng vào `Dockerfile`.

## Chạy cục bộ

Từ thư mục `webapp/`, chạy bằng Python 3.10+ với các thư viện trong `requirements.txt` đã có sẵn. Ví dụ PowerShell dùng môi trường Python của dự án.

```powershell
Set-Location ai-service
$env:AI_SERVICE_TOKEN = 'local-dev-token'
$env:AI_DB_PATH = 'ai.sqlite3'
python -m uvicorn main:app --host 127.0.0.1 --port 8001
```

Spring Boot gửi cùng token trong header `X-AI-Token` khi gọi API `/v1`. Dùng token riêng của môi trường triển khai thay cho giá trị ví dụ.

| Biến môi trường | Ý nghĩa |
| --- | --- |
| `AI_SERVICE_TOKEN` | Token nội bộ. Thiếu hoặc rỗng trả HTTP 503 cho `/v1`. Token thiếu hoặc sai khi dịch vụ đã cấu hình trả HTTP 401. |
| `AI_DB_PATH` | Đường dẫn file SQLite, mặc định là `ai.sqlite3` trong thư mục làm việc. Dùng đường dẫn tuyệt đối nếu chạy từ nhiều thư mục. |
| `AI_LLM_API_KEY`, `AI_LLM_MODEL` | Bật LLM khi cả hai có giá trị. Xem [cấu hình LLM](../docs/AI_INTEGRATION.md#bật-mô-hình-ngôn-ngữ) để chọn nhà cung cấp và hạn mức. |

## API và các quy ước bổ sung

Hợp đồng chính nằm trong [tài liệu tích hợp](../docs/AI_INTEGRATION.md). Các phản hồi HTTP của API và `/health` gửi phiên bản trong header `X-Ranking-Version`, lấy từ `config/ranking.json`. Sửa cấu hình thì tăng phiên bản và khởi động lại dịch vụ.

| API | Chi tiết |
| --- | --- |
| `GET /health` | Công khai. Trả số bài trong chỉ mục, tình trạng truy hồi, `mode` theo cấu hình và `model` là tên mô hình LLM hoặc `null`. |
| `PUT /v1/posts/{postId}` | Trả 204. Mỗi lần PUT thay toàn bộ dữ liệu bài. Chỉ lập chỉ mục bài `AVAILABLE`, `PUBLIC`. Với bài có `groupId`, Spring gửi thêm `groupPrivacy: "PUBLIC"` để đưa bài vào chỉ mục. Nếu nhóm thiếu thông tin quyền riêng tư hoặc có quyền riêng tư khác `PUBLIC`, bài được gỡ khỏi chỉ mục. |
| `DELETE /v1/posts/{postId}` | Trả 204, kể cả khi bài đã vắng khỏi chỉ mục. |
| `PUT /v1/documents/{documentId}` | Nhận `{"title","content"}` (Markdown hoặc chữ thường, tối đa 100.000 ký tự), cắt thành đoạn tối đa 900 ký tự theo tiêu đề và trả 204. Thay toàn bộ tài liệu cũ cùng mã. |
| `DELETE /v1/documents/{documentId}` | Trả 204. |
| `POST /v1/events` | Nhận `{"userId":3,"postId":5,"type":"VIEW"}` và trả 204. Chấp nhận tương tác đến trước bản cập nhật chỉ mục. |
| `POST /v1/search` | Trả `{"constraints":[...],"results":[...]}`. `userId` có thể bỏ qua vì tìm kiếm dùng truy vấn và ràng buộc. |
| `GET /v1/recommendations?userId=3&limit=10` | Trả `{"mode":"content","results":[{"postId":5,"score":0.5,"reason":"...","basis":"similar"}]}`. `basis` là mã ổn định của lý do: `similar`, `category`, `search`, `specs`, `newest` (chưa có lịch sử, không trùng gì, hoặc mô hình đồ thị thiếu dữ liệu) hoặc `graph` (mô hình đồ thị thật sự xếp hạng). |
| `POST /v1/chat` | Trả SSE theo thứ tự `constraints`, `results`, `token`, `evidence`, `done`. Hai sự kiện đầu chứa mảng tương ứng từ tìm kiếm. Dịch vụ lưu ràng buộc theo cặp `(userId, sessionId)`. `done.mode` phản ánh chế độ đã sinh câu trả lời. |

- Tìm kiếm và gợi ý có `limit` mặc định 10, nhận giá trị từ 1 đến 100. Chat trả tối đa 10 bài. Dùng `updatedAt` mới nhất rồi `postId` lớn nhất để xử lý đồng điểm. Thời gian thiếu múi giờ được hiểu là UTC và bài thiếu `updatedAt` đứng sau bài có thời gian.
- BM25 dùng tiêu đề, mô tả, danh mục, thương hiệu, mẫu máy, tình trạng và địa điểm. Mọi bài trong chỉ mục được xét ràng buộc, kể cả bài có điểm BM25 bằng 0. Bài đó nhận điểm RRF bằng 0. Nếu truy vấn không có ràng buộc, trạng thái bài là `SATISFIED`.
- Một khoảng giá dùng hai ràng buộc `price` có toán tử `gte` và `lte`. Khi lượt chat mới có giá, cả hai đầu của khoảng cũ được thay bằng các điều kiện giá mới. Các giới hạn dùng so sánh bao gồm hai đầu theo ví dụ của đặc tả. Giá tính bằng VND, hỗ trợ đơn vị ngắn như `tr` và `k`. Cụm giá cần đơn vị tiền hoặc nhãn như `giá` hay `budget`. Nếu khoảng chỉ ghi một đơn vị, đơn vị đó áp dụng cho cả hai đầu.
- Số tiền không kèm từ so sánh được hiểu là mức trần (“laptop 10 triệu” → `price <= 10000000`). “khoảng”, “tầm”, “xấp xỉ” được hiểu là khoảng ±15%.
- Dòng sản phẩm suy ra hãng (iPhone → Apple, Galaxy → Samsung…). Hãng bị phủ định (“không phải Samsung”) không tạo ràng buộc. Câu hỏi về phụ kiện (ốp lưng, sạc, cáp…) nhận danh mục `phu-kien`, không nhận danh mục của thiết bị đi kèm.
- RAM, bộ nhớ và sức khỏe pin mặc định là ngưỡng tối thiểu. Kích thước màn hình mặc định so sánh bằng. Quy đổi 1 TB thành 1024 GB. TB đứng riêng được hiểu là dung lượng lưu trữ và GB đứng riêng được bỏ qua để tránh nhầm RAM với bộ nhớ. Việc nhận diện danh mục dựa trên các tên phổ biến của ba nhóm trong đặc tả. Thương hiệu được nhận diện từ danh sách tên phổ biến và các bài hiện có. Số mẫu máy vẫn dùng làm từ khóa BM25.
- Kiểm tra ràng buộc dùng trường có cấu trúc của bài. Thiếu trường hoặc sai kiểu cho trạng thái `UNKNOWN`. Bằng chứng gồm tiêu đề, giá và các trường được kiểm tra. Giá trị `null` xuất hiện trong câu trả lời dưới dạng “chưa xác định”.
- Gợi ý dùng bài đã xem, đang thả tim (`LIKE`, nặng hơn xem và nhẹ hơn lưu), đang lưu, đã nhắn người bán (`MESSAGE`) và điều kiện của các lần tìm gần đây (bảng `searches`, không lưu câu gõ). `UNSAVE` hủy tín hiệu lưu, `UNLIKE` hủy tín hiệu tim; `COMMENT` được ghi lại nhưng chưa dùng. Điểm là cosine nội dung cộng ba thành phần loại hàng, cấu hình–giá và lần tìm (trọng số trong `config/ranking.json`, đặt bằng tay). Bài đã quan tâm và bài của chính người dùng không được gợi ý; bài cùng mẫu chỉ giữ một ở đầu.
- “15 củ”, “5tr5”, “8/128”, “đt” được hiểu; iPhone, MacBook, AirPods… suy ra luôn loại hàng. Đổi loại hàng trong cùng cuộc trò chuyện chỉ giữ ràng buộc giá.

## Tài liệu tri thức của trợ lý

Admin thêm tài liệu ở trang Knowledge Base; backend giữ bản gốc và gửi sang đây (`assistant/knowledge.py`).

- `/v1/chat` trả lời từ tài liệu khi câu hỏi có dạng hỏi cách làm (“làm sao”, “thế nào”, “có nên”…), không có điều kiện giá, và một đoạn trùng ít nhất hai từ và một nửa số từ có nghĩa với câu hỏi. Còn lại vẫn là tìm bài đăng như trước.
- Chỉ so theo từ (BM25), chưa dùng tìm theo ngữ nghĩa. Danh sách từ và ngưỡng đặt bằng tay, chưa đánh giá.
- Trả lời vẫn đủ các sự kiện SSE, với `constraints`, `results`, `evidence` rỗng và không đổi ràng buộc của cuộc trò chuyện. `done.mode` là `knowledge` (trích nguyên đoạn) hoặc `knowledge_llm`.
- Có LLM thì gửi câu hỏi và tối đa 3 đoạn. Câu trả lời có liên kết hoặc `NO_ANSWER` bị bỏ và thay bằng đoạn trích.

## Chạy kiểm thử

Trong `ai-service/`, chạy các bài kiểm thử `unittest` và `TestClient`. Kiểm thử dùng file SQLite tạm.

```powershell
python -m unittest discover -s tests -v
```

## Gợi ý giá (`POST /v1/price-estimate`)

Ước lượng giá **rao bán** cho bài đang soạn. Mô hình không nằm trong mã nguồn; xuất từ kho nghiên cứu:

```
python pricing/src/run.py train_listing_prices --export webapp/ai-service/price_model
```

Compose gắn thư mục `price_model/` vào container ở chế độ chỉ đọc; sau khi xuất, khởi động lại `ai-service`. Thiếu mô hình thì endpoint trả `{"available": false}` và các chức năng khác vẫn chạy; `/health` liệt kê các ngành đã nạp ở `priceCategories`. `listing_features.py` được chép từ kho nghiên cứu, không sửa tay ở đây.

Mô hình học từ tin rao của bên thứ ba có tuyên bố `ai-train=no`: không commit, không công bố.
