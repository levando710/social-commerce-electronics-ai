"""Chèn phần giải thích logic, mã nguồn thật và phần tính tay vào notebook_nguon.py (chạy một lần)."""
from pathlib import Path

PATH = Path(__file__).with_name("notebook_nguon.py")
source = PATH.read_text(encoding="utf-8")


def md(text):
    return "# %% [md]\n" + "\n".join(("# " + line).rstrip() for line in text.strip("\n").split("\n")) + "\n"


def code(text):
    return "# %%\n" + text.strip("\n") + "\n"


def before(heading, *blocks):
    """Chèn các khối ngay trước khối chữ mở đầu bằng `heading`."""
    global source
    nl = chr(10)
    marker = nl + "# " + heading
    assert source.count(marker) == 1, heading
    at = source.index(marker) + 1
    cell = "# %% [md]" + nl
    start = source.rfind(cell, 0, at)
    kept = source[start + len(cell):at]
    head = source[:start] + (cell + kept + nl if kept.strip("# " + nl) else "")
    source = head + nl.join(blocks) + nl + cell + source[at:]


# ---------------------------------------------------------------- hàm xem mã
before("### A2.", code('''
import inspect
from IPython.display import Markdown


def show_code(*objects):
    """In đúng mã nguồn đang chạy (không phải bản chép lại), kèm tên file và số dòng."""
    for item in objects:
        lines, first = inspect.getsourcelines(item)
        name = Path(inspect.getsourcefile(item)).name
        display(Markdown(f"**{name}**, từ dòng {first}\\n\\n```python\\n{''.join(lines)}```"))
'''))

# ---------------------------------------------------------------- B: mã hóa
before("### B2.", md('''
**Logic bên trong**

1. `open_image`: chỉ nhận JPEG, PNG, WEBP, tối đa 12 triệu điểm ảnh, chuyển sang RGB.
2. Thư viện thu cạnh ngắn về 224, cắt giữa thành 224×224 rồi chuẩn hóa màu.
3. CLIP chia ảnh thành các ô 32×32 và tính ra 512 số.
4. `_embed`: chia vector cho độ dài của nó (`normalize_embeddings=True`); vector toàn 0 hoặc lỗi thì bỏ.

CLIP được huấn luyện trước (không phải do nhóm) trên rất nhiều cặp ảnh và câu mô tả, sao cho ảnh và câu mô tả đúng
nó nằm gần nhau.
'''), code('''
from encoders import LocalEncoder
from image_files import open_image

show_code(open_image, LocalEncoder._embed, LocalEncoder.embed_image)
'''))

before("### B3.", md('''
**Logic bên trong**

1. Ghép tiêu đề, hãng, mẫu máy, mô tả, tên ngành hàng thành một đoạn chữ.
2. Tách thành các mảnh từ, đưa qua mô hình, lấy trung bình thành 384 số, chia cho độ dài.
3. Hai câu **cùng ý** nhưng khác chữ cho hai vector gần nhau; đây là điểm khác so với tìm từ khóa.
'''), code('''
show_code(document_text)
'''))

# ---------------------------------------------------------------- C: chỉ mục
before("## D. Tìm kiếm", md('''
**Logic bên trong**

1. Bài chỉ được lưu khi đang bán, công khai (nhóm kín thì không). Ngược lại bị xóa khỏi chỉ mục.
2. Mỗi vector có một "khóa": chữ thì là mã băm của đoạn chữ, ảnh thì là đường dẫn ảnh.
3. Khóa đã có thì **không tính lại**; khóa không còn dùng thì xóa. Nhờ vậy sửa giá không phải mã hóa lại ảnh.
4. Mỗi bài có tối đa 8 giây để mã hóa; hết giờ thì bài vẫn tìm được bằng từ khóa.
'''), code('''
from embeddings import Embeddings

show_code(main.PostPayload.is_indexable, Embeddings.put_post)
'''))

# ---------------------------------------------------------------- D: tìm kiếm
before("### D2.", md('''
**Logic bên trong**

1. Chuyển "15 củ", "5tr5" về dạng số (`_expand_money`), rồi viết thường và bỏ dấu (`normalize`).
2. Dò lần lượt: phụ kiện không bán → ngành hàng → hãng (có cả tên dòng máy: iPhone là Apple) → RAM, bộ nhớ, pin,
   màn hình → màu (phải có chữ "màu") → có dây hay không dây, chống ồn → giá.
3. "dưới" thành `lte` (nhỏ hơn hoặc bằng), "trên" thành `gte`, "khoảng" thành giá ±15%, số tiền đứng một mình là
   mức tối đa.
'''), code('''
show_code(parse_constraints)
'''))

before("### D4.", md('''
**Công thức BM25** cho mỗi từ của câu hỏi trong mỗi bài:

- `IDF = ln(1 + (N − n + 0,5) / (n + 0,5))`: từ càng **ít bài có** thì càng đáng giá.
- `điểm = IDF × f × 2,2 / (f + 1,2 × (0,25 + 0,75 × độ dài bài / độ dài trung bình))`, với `f` là số lần từ xuất
  hiện. Lặp nhiều thì tăng nhưng chậm dần; bài dài bị trừ bớt.

Điểm của bài là tổng trên các từ.
'''), code('''
show_code(BM25Retriever.search)

first_id, first_score = keyword[0]
counts, length = bm25.documents[first_id]
N, average = len(bm25.documents), bm25.total_length / len(bm25.documents)
parts = []
for term in dict.fromkeys(_terms(QUERY)):
    n, f = bm25.document_frequencies[term], counts[term]
    idf = math.log(1 + (N - n + 0.5) / (n + 0.5))
    part = idf * f * 2.2 / (f + 1.2 * (0.25 + 0.75 * length / average))
    parts.append({"từ": term, "số bài có từ": n, "số lần trong bài": f, "IDF": round(idf, 3), "điểm": round(part, 3)})
display(pd.DataFrame(parts))
by_hand = sum(p["điểm"] for p in parts)
print(f"Tính tay cho {name_of(first_id)}: {by_hand:.2f} | web tính: {first_score:.2f}")
'''))

before("### D5.", md('''
**Logic bên trong:** mã hóa câu hỏi thành vector, nhân với vector từng bài (cosine). Một bài có nhiều ảnh thì lấy
**ảnh giống nhất**, và ảnh đó được hiện làm bằng chứng. Mỗi kênh giữ tối đa 100 bài.

Kênh vector đem **nguyên câu hỏi** đi mã hóa, kể cả phần "dưới 8 triệu"; vector không hiểu so sánh số, nên việc
kiểm giá là của phần luật.
'''), code('''
show_code(VectorRetriever.search)
'''))

before("### D6.", md('''
**Ví dụ cách cộng:** bài đứng hạng 1 ở từ khóa, hạng 2 ở chữ, hạng 3 ở ảnh được
`1/61 + 1/62 + 0,5/63 = 0,0405`; tối đa là `2,5/61 = 0,0410`; vậy điểm là `0,99`. Bài không xuất hiện ở kênh nào thì
kênh đó cộng 0.

Số 60 làm cho chênh lệch giữa hạng 1 và hạng 2 không quá lớn. Kênh ảnh trọng số 0,5 vì kém tin cậy hơn.
'''))

before("## E. Trợ lý", md('''
**Tính lại bằng tay cho bài đứng đầu**
'''), code('''
best = results[0]
states = [check["state"] for check in best["checks"]]
s, u, v = states.count("SATISFIED"), states.count("UNKNOWN"), states.count("VIOLATED")
by_hand = rrf[best["postId"]] + config.a * s - config.b * u - config.c * v
print(f"{rrf[best['postId']]:.3f} + {config.a}×{s} − {config.b}×{u} − {config.c}×{v} = {by_hand:.3f}")
print("Web tính:", round(best["score"], 3))

from constraints import check_constraint

show_code(check_constraint, rank_posts)
'''), md('''
**Vì sao phạt vi phạm (0,8) nặng hơn thưởng thỏa (0,2)?** RRF nằm trong khoảng 0 đến 1, nên một vi phạm gần như xóa
hết điểm liên quan: bài đúng yêu cầu luôn có lợi thế hơn bài sai. "Chưa xác định" chỉ bị trừ nhẹ vì người bán có
thể chỉ quên ghi. Ba hệ số được chọn trên tập validation của nghiên cứu (tiếng Anh).
'''))

# ---------------------------------------------------------------- E: trợ lý
before("## F. Gợi ý", md('''
**Logic của ba nhánh**

- **Chào hỏi:** chỉ khi **cả câu** là lời chào hay cảm ơn. "chào shop, tìm laptop" vẫn là tìm kiếm.
- **Câu hỏi cách làm:** câu có cụm như "thế nào", "kiểm tra", "lưu ý", và không nêu giá. Tài liệu được cắt thành đoạn
  tối đa 900 ký tự; đoạn phải trùng ít nhất 2 từ có nghĩa và một nửa số từ của câu; xếp bằng BM25, đoạn có tiêu đề
  khớp được cộng thêm. Không đoạn nào đạt thì chuyển sang tìm hàng.
- **Tìm hàng:** điều kiện mới thay điều kiện cùng tên; nói "bỏ giới hạn giá" thì xóa; **đổi ngành hàng** thì chỉ giữ
  lại giá.
'''), code('''
from smalltalk import small_talk
from knowledge import find_passages, is_question
from store import Store

show_code(small_talk, is_question, find_passages, Store.merge_constraints)
'''))

# ---------------------------------------------------------------- F: gợi ý
before("### F2.", md('''
**Logic bên trong**

1. Mỗi bài có một vector gộp: vector chữ và vector ảnh, mỗi bên nhân `√0,5`, nối lại (896 số).
2. Mỗi bài đã quan tâm chỉ tính **tín hiệu mạnh nhất** (nhắn > lưu > tim > xem), lấy tối đa 50 bài gần nhất.
3. Vector sở thích = tổng (trọng số × vector bài).
4. `điểm = cosine(sở thích, bài) + 0,3 × phần cùng ngành + 0,4 × độ gần cấu hình và giá + 0,3 × khớp lần tìm gần đây`.
5. Bỏ bài đã xem và bài của chính mình; mỗi mẫu máy chỉ đưa một bài lên trước.
'''), code('''
from engines import ContentRecommender, _content_vectors
from interest import Interest

show_code(ContentRecommender.recommend, Interest.alike)

_, history, all_vectors = store.recommendation_data(USER, app.state.embeddings.model_keys())
items = _content_vectors(all_vectors, weights.text_weight)
strength = {"VIEW": weights.view_weight, "LIKE": weights.like_weight, "SAVE": weights.save_weight,
            "MESSAGE": weights.message_weight}
print("Lịch sử (tín hiệu mạnh nhất mỗi bài):", history)
profile = sum(strength[kind] * items[i] for i, kind in history)
profile = profile / np.linalg.norm(profile)
interest = Interest([(posts_in_db[i], strength[kind]) for i, kind in history], store.recent_searches(USER, 5))
rows = []
for i, post in posts_in_db.items():
    if i not in dict(history):
        parts = (float(profile @ items[i]), weights.category_weight * interest.category(post),
                 weights.spec_weight * interest.alike(post), weights.search_weight * interest.searched(post))
        rows.append({"bài": name_of(i), "cosine": parts[0], "ngành": parts[1], "cấu hình, giá": parts[2],
                     "lần tìm": parts[3], "tổng": sum(parts)})
print("Tính tay:")
display(pd.DataFrame(rows).sort_values("tổng", ascending=False).head(5).round(3))
'''))

before("## G. Gợi ý giá", md('''
**Logic bên trong:** vector đồ thị của một bài = [384 số chữ, 512 số ảnh, có ảnh hay không, 1] × ma trận. Người dùng
được coi là **trung bình có trọng số** của các bài đã quan tâm; điểm là tích vô hướng. Chế độ này không cộng thêm
luật nào.
'''), code('''
from graph_model import GraphMapping

show_code(GraphMapping.item_vectors, ContentRecommender._by_graph)
'''))

# ---------------------------------------------------------------- G, H
before("## H. Cảnh báo", md('''
**Logic ước lượng giá**

1. Rút đặc trưng: hãng, dòng máy, RAM, bộ nhớ, chip, tình trạng, bảo hành, dấu hiệu hỏng…
2. Không nhận ra dòng máy và thiếu quá nhiều thông số thì **không đoán**.
3. Điện thoại: CatBoost (nhiều cây quyết định cộng lại) dự đoán **logarit** của giá, rồi đổi ngược.
4. Laptop, tai nghe: lấy trung vị của nhóm cụ thể nhất có dữ liệu (hãng + dòng + cấu hình, rồi rộng dần).
5. Khoảng giá lấy từ độ lệch trên dữ liệu kiểm tra; dưới 20 tin tương tự thì cảnh báo.
'''), code('''
from price import PriceEstimator

show_code(PriceEstimator.estimate, listing_features.baseline_keys)
'''))

before("## Tóm tắt", md('''
**Logic bên trong:** đọc dung lượng, cỡ màn hình, giá được viết trong tiêu đề và mẫu máy, so với ô thông số. Tiêu đề
liệt kê nhiều lựa chọn ("128/256GB", "hoặc") thì bỏ qua để tránh báo nhầm. Cảnh báo chỉ để người mua kiểm tra lại,
không chặn bài.
'''), code('''
show_code(listing_warnings)
'''), md('''
## Câu hỏi thường gặp khi bảo vệ

| Hỏi | Trả lời |
|---|---|
| Nhóm có huấn luyện mô hình mã hóa không? | Không. Dùng CLIP và MiniLM có sẵn, ghim phiên bản |
| Vậy phần nhóm làm là gì? | Ghép các kênh, tách và chấm điều kiện (C1), luồng trợ lý, gợi ý, đưa vào web |
| Sao dùng cả từ khóa và vector? | Từ khóa giỏi khớp tên máy chính xác; vector bắt được cách nói khác |
| Sao không cộng thẳng điểm ba kênh? | Ba loại điểm khác thang đo, nên chỉ dùng thứ hạng |
| Sao điều kiện không phải bộ lọc cứng? | Người bán hay bỏ trống thông số; lọc cứng làm mất bài tốt |
| Có dùng mô hình ngôn ngữ không? | Web có đường gọi nhưng đang tắt; câu trả lời theo mẫu |
| Vector lưu ở đâu? | Bảng `post_vectors` trong SQLite của dịch vụ AI; so lần lượt, đủ nhanh khi ít bài |
| Nhiều bài thì sao? | Phải dùng chỉ mục tìm gần đúng (ví dụ HNSW); nhóm chưa làm |
'''))

source = source.replace("show_code(main.create_app) if False else None\n", "")
PATH.write_text(source, encoding="utf-8")
print("Đã chèn.")
