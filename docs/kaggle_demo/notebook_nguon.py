# Nguồn của notebook trình diễn. "# %% [md]" mở khối chữ, "# %%" mở khối mã.
# Dựng và chạy thử: .venvs/notebook/Scripts/python.exe -X utf8 docs/kaggle_demo/dung_notebook.py

# %% [md]
# # TechSwap: các tính năng thông minh hoạt động thế nào
#
# Notebook này **gọi đúng mã mà web đang chạy** (thư mục `webapp/ai-service`), chạy từng khối từ trên xuống.
# Mỗi khối làm một việc: đầu vào là gì, đầu ra là gì, nằm ở file nào.
#
# | Phần | Nội dung | File |
# |---|---|---|
# | A | Chuẩn bị (làm sẵn): mã, mô hình, tài nguyên, dịch vụ, dữ liệu mẫu | `download_models.py`, `search/encoders.py`, `config/` |
# | B | Ảnh, chữ → vector; so sánh vector | `search/encoders.py` |
# | C | Lập chỉ mục: bài đăng và tài liệu hướng dẫn | `search/embeddings.py`, `store.py`, `assistant/knowledge.py` |
# | D | Một lượt tìm kiếm: hiểu câu hỏi, từ khóa, vector chữ và ảnh, hợp nhất, ràng buộc (C1) | `search/llm_understanding.py`, `search/constraints.py`, `search/retrieval.py`, `search/ranking.py` |
# | E | Trợ lý trả lời trọn một câu | `main.py`, `assistant/smalltalk.py`, `assistant/knowledge.py` |
# | F | Gợi ý | `recommend/recommender.py`, `recommend/interest.py` |
# | G | Hỗ trợ người bán: gợi ý giá, cảnh báo bài đăng | `listing/price.py`, `listing/listing_features.py`, `listing/listing_warnings.py` |
# | H | Tóm tắt, câu hỏi thường gặp | |
#
# **Thứ tự đọc:** làm sẵn (A, B) → lúc đăng bài (C) → mỗi lượt hỏi (D, E) → gợi ý (F) → hỗ trợ người bán (G).
#
# **Lưu ý trung thực:** bài đăng trong notebook là **dữ liệu mẫu nhóm tự soạn** để minh họa, ảnh là ảnh quảng cáo
# sản phẩm. Kết quả ở đây cho thấy *cách hoạt động*, không phải phép đo chất lượng.

# %% [md]
# ## A. Chuẩn bị (làm sẵn)
# ### A1. Nạp mã của web
# Notebook không huấn luyện gì, chỉ dùng mô hình có sẵn (riêng mô hình giá ở mục G1 được huấn luyện ngoài notebook).
# Trên Kaggle nên chọn **Accelerator: GPU**.

# %%
import importlib.util, json, math, os, subprocess, sys, tempfile, time
from io import BytesIO
from pathlib import Path

missing = [name for name in ("fastapi", "httpx", "sentence_transformers") if importlib.util.find_spec(name) is None]
if missing:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", *[m.replace("_", "-") for m in missing]])


def find_data() -> Path:
    """Thư mục chứa mã web và dữ liệu mẫu: dataset gắn vào Kaggle, hoặc thư mục cạnh notebook."""
    for root in (os.environ.get("DEMO_DIR"), "/kaggle/input", "."):
        if root and Path(root).exists():
            found = sorted(Path(root).rglob("ai_service/main.py"))
            if found:
                return found[0].parent.parent
    raise FileNotFoundError("Không thấy ai_service/main.py. Hãy gắn dataset vào notebook (Add Input).")


DATA = find_data()
CODE = DATA / "ai_service"
WORK = Path(tempfile.mkdtemp(prefix="techswap_"))
sys.path.insert(0, str(CODE))

# Cấu hình giống docker-compose của web; không đặt khóa mô hình ngôn ngữ nên trợ lý trả lời theo mẫu.
for name in ("AI_LLM_API_KEY", "AI_LLM_MODEL"):
    os.environ.pop(name, None)
os.environ.update(AI_DB_PATH=str(WORK / "ai.sqlite3"), AI_SERVICE_TOKEN="demo", AI_ENCODERS="local",
                  AI_FILES_PUBLIC_BASE="http://files.local/files", AI_FILES_INTERNAL_BASE="http://files.internal/files")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from IPython.display import display
from PIL import Image

pd.set_option("display.max_colwidth", 90)
print("Các file mã của web:", ", ".join(sorted(str(p.relative_to(CODE)).replace("\\", "/")
                                           for p in CODE.rglob("*.py") if p.name != "__init__.py")))

# %%
import inspect
from IPython.display import Markdown


def show_code(*objects):
    """In đúng mã nguồn đang chạy (không phải bản chép lại), kèm tên file và số dòng."""
    for item in objects:
        lines, first = inspect.getsourcelines(item)
        name = Path(inspect.getsourcefile(item)).name
        display(Markdown(f"**{name}**, từ dòng {first}\n\n```python\n{''.join(lines)}```"))

# %% [md]
# ### A2. Ba mô hình mã hóa
# Nhóm **không tự huấn luyện** ba mô hình này; dùng bản có sẵn, ghim đúng phiên bản.

# %%
display(pd.DataFrame(json.loads((CODE / "config/encoders.json").read_text(encoding="utf-8"))["models"]).T)
import download_models

download_models.main()   # tải một lần (cần bật Internet trong Settings của notebook)
print("Đã tải xong.")

# %% [md]
# ### A3. Tài nguyên làm sẵn: nhu cầu phổ biến và danh mục mẫu máy
# Người mua thường nói nhu cầu ("màn hình đẹp", "pin trâu", "chơi game") chứ không nói thông số, và người bán
# nhiều khi không ghi đủ thông số. Hai bảng dữ liệu của web giải quyết việc này.
#
# **1. Bảng nhu cầu** (`config/needs.json`, `search/needs.py`): mỗi nhu cầu đổi thành điều kiện trên thông số có sẵn.
# **2. Danh mục mẫu máy** (`config/catalog/*.json`, `search/catalog.py`): thông số hãng công bố cho từng mẫu máy,
# kèm đường dẫn nguồn. Bài đăng thiếu thông số thì lấy từ danh mục; giá trị người bán ghi luôn được ưu tiên.
# Giá trị nào không có nguồn thì để trống, không điền theo trí nhớ.
#
# Hệ số xếp hạng (`config/ranking.json`, dùng ở mục D6) và bộ mô hình giá (`price_model/`, dùng ở mục G1) cũng là tài nguyên làm sẵn.

# %%
from search import catalog, needs
from search.constraints import check_constraint

all_needs = needs.load_needs()
print(len(all_needs), "nhu cầu; ví dụ:")
for need_id in ("beautiful_display", "long_battery", "gaming", "gaming_headset"):
    if need_id in all_needs:
        need = all_needs[need_id]
        print(f"  {need['name']}: {need['criteria']}")

entries = catalog.load()
print()
print(len(entries), "mẫu trong danh mục:", {c: sum(e.category == c for e in entries) for c in ("dien-thoai", "laptop", "tai-nghe")})

# %% [md]
# ### A4. Bật dịch vụ AI ngay trong notebook
# `main.create_app()` là chính ứng dụng mà web gọi. `TestClient` gửi yêu cầu vào nó mà không cần mở cổng mạng.

# %%
from fastapi.testclient import TestClient

import main

app = main.create_app()
client = TestClient(app)
client.__enter__()
client.headers["X-AI-Token"] = "demo"
while client.get("/health").json()["retrieval"]["encoderStatus"] == "loading":
    time.sleep(2)
health = client.get("/health").json()
print(json.dumps(health, ensure_ascii=False, indent=2))
assert health["retrieval"]["encoderStatus"] == "ready", "Không nạp được mô hình"
encoder = app.state.embeddings.encoder
store = app.state.store

# %% [md]
# ### GPU hay CPU?
# Web chạy mô hình bằng **CPU** (`search/encoders.py` đặt `device="cpu"`) vì máy chủ không có GPU và mỗi lần chỉ mã hóa
# vài mẫu. Trên Kaggle, notebook chuyển ba mô hình sang **GPU** nếu có. Đây là thay đổi duy nhất so với web:
# vector gần như y hệt, chỉ khác tốc độ.

# %%
import torch


def speed():
    started = time.time()
    for _ in range(20):
        encoder.embed_query("điện thoại màu tím chụp ảnh đẹp")
        encoder.embed_image_query("điện thoại màu tím chụp ảnh đẹp")
    return (time.time() - started) / 40 * 1000


encoder.embed_query("khởi động")
cpu_vector, cpu_ms = encoder.embed_query("laptop mỏng nhẹ"), speed()
print(f"CPU: trung bình {cpu_ms:.1f} mili giây cho một câu")
if torch.cuda.is_available():
    try:
        for model in encoder._loaded.values():
            model.to("cuda")
        speed()   # lượt đầu trên GPU chậm vì khởi tạo
        gpu_vector, gpu_ms = encoder.embed_query("laptop mỏng nhẹ"), speed()
        print(f"GPU ({torch.cuda.get_device_name(0)}): {gpu_ms:.1f} mili giây cho một câu")
        print("Độ giống giữa vector tính bằng CPU và GPU:", round(float(cpu_vector @ gpu_vector), 6))
    except RuntimeError as error:   # card quá cũ so với phiên bản torch
        for model in encoder._loaded.values():
            model.to("cpu")
        print("Không dùng được GPU này, tiếp tục bằng CPU:", str(error).split("\n")[0])
else:
    print("Không có GPU: toàn bộ notebook chạy bằng CPU, kết quả như nhau.")

# %% [md]
# ### A5. Dữ liệu mẫu
# Ảnh được tải từ đường dẫn công khai lúc chạy.

# %%
from urllib.request import Request, urlopen

SAMPLES = json.loads((DATA / "bai_dang.json").read_text(encoding="utf-8"))
PHOTO_LINKS = json.loads((DATA / "demo_photos.json").read_text(encoding="utf-8"))
PHOTOS = WORK / "anh"
PHOTOS.mkdir()
posts = {}
for item in SAMPLES:
    post_id, photo_model, photo_colour = item["id"], item.pop("anhMau"), item.pop("anhMauSac")
    urls = []
    for number, link in enumerate(PHOTO_LINKS[photo_model][photo_colour][:2]):
        name = f"{post_id}_{number}.jpg"
        try:
            with urlopen(Request(link, headers={"User-Agent": "demo-notebook"}), timeout=30) as response:
                image = Image.open(BytesIO(response.read())).convert("RGB")
        except OSError as error:
            print("Không tải được ảnh của bài", post_id, "-", error)
            continue
        image.thumbnail((800, 800))
        image.save(PHOTOS / name, "JPEG")
        urls.append(f"http://files.local/files/{name}")
    posts[post_id] = {**{k: v for k, v in item.items() if k != "id"}, "imageUrls": urls, "status": "AVAILABLE",
                      "visibility": "PUBLIC", "authorId": 100 + post_id,
                      "updatedAt": f"2026-11-{post_id:02d}T08:00:00Z"}


def photo(post_id, number=0):
    return Image.open(PHOTOS / f"{post_id}_{number}.jpg")


def show_photos(ids, titles=None, columns=6):
    ids = [i for i in ids if (PHOTOS / f"{i}_0.jpg").exists()]
    rows = math.ceil(len(ids) / columns)
    figure, axes = plt.subplots(rows, columns, figsize=(2.3 * columns, 2.6 * rows), squeeze=False)
    for axis in axes.flat:
        axis.axis("off")
    for axis, post_id, number in zip(axes.flat, ids, range(len(ids))):
        axis.imshow(photo(post_id))
        axis.set_title(titles[number] if titles else f"#{post_id} {posts[post_id]['model']}", fontsize=8)
    plt.tight_layout()
    plt.show()


display(pd.DataFrame([{"id": i, "tiêu đề": p["title"], "giá": f"{p['price']:,}", "thông số": p["specs"]}
                      for i, p in posts.items()]))
show_photos(list(posts))

# %% [md]
# ## B. Từ ảnh và chữ đến vector
# ### B1. Một ảnh → 512 con số
# **File:** `search/encoders.py`, hàm `embed_image`. **Mô hình:** CLIP ViT-B-32.
#
# Các bước: mở ảnh → thu và cắt về 224×224 điểm ảnh → mô hình tính → 512 số → chia cho độ dài để vector dài đúng 1.

# %%
EXAMPLE = 1
raw = (PHOTOS / f"{EXAMPLE}_0.jpg").read_bytes()
image = photo(EXAMPLE)
image_vector = encoder.embed_image(raw)

figure, axes = plt.subplots(1, 2, figsize=(12, 3), gridspec_kw={"width_ratios": [1, 4]})
axes[0].imshow(image)
axes[0].axis("off")
axes[0].set_title(f"Ảnh {image.width}×{image.height}")
axes[1].bar(range(len(image_vector)), image_vector, width=1.0)
axes[1].set_title("Vector của ảnh: mỗi cột là một con số")
plt.show()
print("Số phần tử:", image_vector.shape[0])
print("8 số đầu :", np.round(image_vector[:8], 4))
print("Độ dài vector:", round(float(np.linalg.norm(image_vector)), 4))

# %% [md]
# Từng con số **không có tên** ("số thứ 5 là màu đen" là sai). Chỉ cả vector mới có ý nghĩa, và ý nghĩa đó thể hiện
# khi **so** hai vector với nhau.

# %% [md]
# **Logic bên trong**
#
# 1. `open_image`: chỉ nhận JPEG, PNG, WEBP, tối đa 12 triệu điểm ảnh, chuyển sang RGB.
# 2. Thư viện thu cạnh ngắn về 224, cắt giữa thành 224×224 rồi chuẩn hóa màu.
# 3. CLIP chia ảnh thành các ô 32×32 và tính ra 512 số.
# 4. `_embed`: chia vector cho độ dài của nó (`normalize_embeddings=True`); vector toàn 0 hoặc lỗi thì bỏ.
#
# CLIP được huấn luyện trước (không phải do nhóm) trên rất nhiều cặp ảnh và câu mô tả, sao cho ảnh và câu mô tả đúng
# nó nằm gần nhau.

# %%
from search.encoders import LocalEncoder
from search.image_files import open_image

show_code(open_image, LocalEncoder._embed, LocalEncoder.embed_image)

# %% [md]
# ### B2. Một bài đăng → vector chữ (384 số)
# **File:** `search/embeddings.py` (`document_text`) rồi `search/encoders.py` (`embed_document`). **Mô hình:** MiniLM đa ngữ.

# %%
from search.embeddings import document_text

text = document_text(posts[EXAMPLE])
print("Phần chữ đem mã hóa:\n---\n" + text + "\n---")
text_vector = encoder.embed_document(text)
print("Số phần tử:", text_vector.shape[0], "| 8 số đầu:", np.round(text_vector[:8], 4))
print("Mô hình đọc tối đa", encoder._loaded["text"].max_seq_length, "mảnh từ; phần dài hơn bị cắt.")
print("Ô thông số (specs) CÓ nằm trong phần chữ này, thành một dòng sau mẫu máy:", posts[EXAMPLE]["specs"])

# %% [md]
# **Logic bên trong**
#
# 1. Ghép tiêu đề, hãng, mẫu máy, dòng thông số (RAM, bộ nhớ, pin, màu...), mô tả, tên ngành hàng thành một đoạn chữ.
# 2. Tách thành các mảnh từ, đưa qua mô hình, lấy trung bình thành 384 số, chia cho độ dài.
# 3. Hai câu **cùng ý** nhưng khác chữ cho hai vector gần nhau; đây là điểm khác so với tìm từ khóa.

# %%
show_code(document_text)

# %% [md]
# ### B3. Làm sao biết vector nào giống vector nào?
# Dùng **độ tương đồng cosine**: nhân từng cặp số rồi cộng lại. Vì mọi vector đã dài 1, kết quả nằm trong
# khoảng -1 đến 1; **càng lớn càng giống**.

# %%
a = np.array([0.6, 0.8]); b = np.array([0.8, 0.6]); c = np.array([-0.8, 0.6])
print("Ví dụ 2 chiều:")
print("  a·b =", "0.6×0.8 + 0.8×0.6 =", round(float(a @ b), 2), "(gần nhau)")
print("  a·c =", "0.6×(-0.8) + 0.8×0.6 =", round(float(a @ c), 2), "(vuông góc, không liên quan)")

ids = [i for i in posts if posts[i]["imageUrls"]]
vectors = np.stack([encoder.embed_image((PHOTOS / f"{i}_0.jpg").read_bytes()) for i in ids])
similar = vectors @ vectors.T
labels = [f"#{i} {posts[i]['model']}" for i in ids]
figure, axis = plt.subplots(figsize=(9, 8))
shown = axis.imshow(similar, cmap="viridis")
axis.set_xticks(range(len(ids)), labels, rotation=90, fontsize=8)
axis.set_yticks(range(len(ids)), labels, fontsize=8)
axis.set_title("Độ giống giữa ảnh các bài (càng sáng càng giống)")
figure.colorbar(shown)
plt.show()

# %%
chosen = ids.index(EXAMPLE)
order = [k for k in np.argsort(-similar[chosen]) if k != chosen][:5]
print(f"Ảnh giống bài #{EXAMPLE} nhất:")
show_photos([EXAMPLE] + [ids[k] for k in order],
            ["Ảnh gốc"] + [f"#{ids[k]} cos={similar[chosen, k]:.3f}" for k in order])

# %% [md]
# ### B4. Gõ chữ, tìm ảnh
# Câu hỏi được mã hóa bằng mô hình CLIP **đa ngữ** (`embed_image_query`), cho ra vector **cùng không gian** với
# vector ảnh, nên so trực tiếp được. Web tìm ảnh bài đăng bằng chữ theo cách này; còn tìm bằng ảnh do người mua gửi
# là một kênh khác (mục D4b).

# %%
for question in ("điện thoại màu tím", "tai nghe chụp tai màu đen", "laptop màu bạc"):
    scores = vectors @ encoder.embed_image_query(question)
    best = np.argsort(-scores)[:5]
    print(f"Câu hỏi: {question!r}")
    show_photos([ids[k] for k in best], [f"#{ids[k]} cos={scores[k]:.3f}" for k in best], columns=5)

# %% [md]
# Chỉ **thứ tự** mới dùng được; trị số cosine giữa chữ và ảnh thường nhỏ, và mô hình có thể xếp nhầm.
# Nhóm chưa đo riêng độ chính xác của kênh ảnh trên dữ liệu tiếng Việt.

# %% [md]
# ## C. Lập chỉ mục: chuyện gì xảy ra khi đăng bài
# ### C1. Bài đăng → vector → cơ sở dữ liệu
# Web gửi bài sang dịch vụ AI (`PUT /v1/posts/{id}`). `store.py` lưu nội dung bài, `search/embeddings.py` tính vector chữ
# và vector tối đa 4 ảnh rồi lưu lại. Vì vậy lúc tìm kiếm **không phải tính lại** vector của bài.

# %%
class LocalPhotos:
    """Thay cho bộ tải ảnh của web: đọc ảnh từ thư mục thay vì từ máy chủ file."""

    def internal_url(self, url):
        return url if url.startswith("http://files.local/files/") else None

    def fetch(self, url, deadline):
        return (PHOTOS / url.rsplit("/", 1)[1]).read_bytes()


app.state.embeddings.fetcher = LocalPhotos()
wanted = sum(1 + len(p["imageUrls"]) for p in posts.values())
started = time.time()
for attempt in range(3):   # bài nào hết thời gian thì gửi lại, chỉ tính phần còn thiếu
    for post_id, post in posts.items():
        client.put(f"/v1/posts/{post_id}", json=post).raise_for_status()
    _, saved = store.search_data(app.state.embeddings.model_keys())
    count = sum(len(rows) for rows in saved.values())
    if count == wanted:
        break
print(f"{len(posts)} bài | {len(saved['text'])} vector chữ | {len(saved['image'])} vector ảnh "
      f"| {time.time() - started:.1f} giây | cần {wanted}, có {count}")
post_id, source, blob = saved["image"][0]
print("Một dòng trong cơ sở dữ liệu: bài", post_id, "|", source, "|", len(blob), "byte =", len(blob) // 4, "số thực")

# %% [md]
# **Logic bên trong**
#
# 1. Bài chỉ được lưu khi đang bán, công khai (nhóm kín thì không). Ngược lại bị xóa khỏi chỉ mục.
# 2. Mỗi vector có một "khóa": chữ thì là mã băm của đoạn chữ, ảnh thì là đường dẫn ảnh.
# 3. Khóa đã có thì **không tính lại**; khóa không còn dùng thì xóa. Nhờ vậy sửa giá không phải mã hóa lại ảnh.
# 4. Mỗi bài có tối đa 8 giây để mã hóa; hết giờ thì bài vẫn tìm được bằng từ khóa.

# %%
from search.embeddings import Embeddings

show_code(main.PostPayload.is_indexable, Embeddings.put_post)

# %% [md]
# ### C2. Tài liệu hướng dẫn → đoạn
# Nạp tài liệu hướng dẫn, như quản trị viên làm trên web. Phần trợ lý dùng các đoạn này nằm ở mục E1.

# %%
for number, path in enumerate(sorted((DATA / "knowledge").glob("*.md")), 1):
    content = path.read_text(encoding="utf-8")
    title = content.lstrip("# ").split("\n")[0].strip()[:200]
    client.put(f"/v1/documents/{number}", json={"title": title, "content": content}).raise_for_status()
print(len(store.passages()), "đoạn từ", number, "tài liệu")

# %% [md]
# ## D. Một lượt tìm kiếm
# Lấy một câu hỏi và đi qua từng bước.

# %%
QUERY = "điện thoại iPhone màu tím dưới 8 triệu"
DEPTH = app.state.ranking.channel_depth
posts_in_db, saved = store.search_data(app.state.embeddings.model_keys())


def name_of(post_id):
    return f"#{post_id} {posts_in_db[post_id]['title']}"


print("Câu hỏi:", QUERY)

# %% [md]
# ### D1a. Hiểu câu hỏi: mô hình đọc trước, mã kiểm lại
# **File:** `search/llm_understanding.py`, hàm `build`. Trên web, mô hình ngôn ngữ đọc câu hỏi và trả về một bản JSON
# (ngành hàng, hãng, giá, nhu cầu...). Mã **không tin** bản JSON đó: hãng và màu phải có trong câu của người dùng,
# số phải trong giới hạn, mã nhu cầu phải thuộc bảng `needs.json`. Notebook này không có khóa mô hình, nên ta
# đưa vào một bản JSON "sai cố ý" để xem mã loại bỏ phần sai thế nào.

# %%
from search.llm_understanding import build

question = "điện thoại màn hình đẹp dưới 10 triệu"
model_output = {                         # giả lập mô hình trả về, có 4 chỗ sai cố ý
    "category": "dien-thoai",
    "brand": "Samsung",                  # sai: câu hỏi không nhắc hãng nào
    "color": "tím",                      # sai: câu hỏi không nhắc màu
    "priceMax": 10_000_000,
    "ramGbMin": 9999,                    # sai: ngoài giới hạn hợp lý
    "needs": ["beautiful_display", "hack_the_planet"],   # nhu cầu thứ hai không có trong bảng
    "searchText": "điện thoại màn hình đẹp", "intent": "search",
}
understood = build(model_output, question, ["Apple", "Samsung", "Xiaomi"])
print("Điều kiện giữ lại:")
for item in understood.constraints:
    print("  ", {key: item[key] for key in ("name", "operator", "value")}, "← từ nhu cầu" if "need" in item else "")
print("Nhu cầu giữ lại:", understood.needs, "| ý định:", understood.intent)

# %% [md]
# Kết quả: hãng "Samsung", màu "tím", RAM 9999 và nhu cầu "hack_the_planet" **bị bỏ**; giữ lại ngành hàng, giá và nhu cầu
# "màn hình đẹp" (đổi thành điều kiện loại màn hình OLED). Mô hình hỏng hoặc quá giờ thì web quay về luật ở mục D1b.

# %% [md]
# ### D1b. Tách điều kiện bằng luật
# **File:** `search/constraints.py`, `parse_constraints`. Đây là **dò mẫu chữ**, không phải mô hình học.

# %%
from search.constraints import parse_constraints

brands = [p["brand"] for p in posts_in_db.values()]
constraints = parse_constraints(QUERY, brands)
display(pd.DataFrame(constraints))

print("Vài câu khác:")
for question in ("laptop RAM 16GB SSD 512 khoảng 15 triệu", "tai nghe chống ồn không dây", "máy 8/128 giá 5tr5",
                 "điện thoại không phải Samsung", "Dell hoặc HP", "điện thoại chơi game khỏe pin trâu"):
    print(f"  {question!r}\n     → {[(x['name'], x['operator'], x['value']) for x in parse_constraints(question, brands)]}")

# %% [md]
# Luật xử lý được cả câu phủ định ("không phải Samsung"), "Dell hoặc HP" (không ràng buộc hãng) và nhu cầu hiệu năng như
# "chơi game" (đổi thành điều kiện qua bảng nhu cầu, xem mục A3). Các nhu cầu khác như "pin trâu", "màn hình đẹp" luật
# **không nhận ra** (câu "pin trâu" ở trên không ra điều kiện pin nào); chỉ mô hình ngôn ngữ đổi được chúng (mục D1a).
# Luật vẫn **dò chữ**, nên câu diễn đạt lạ có thể sót; trong chat, mô hình ngôn ngữ đọc câu trước, luật chỉ là phương
# án dự phòng. Trang tìm kiếm từ khóa của web (`/v1/search`) thì chỉ dùng luật này, không qua mô hình ngôn ngữ.

# %% [md]
# **Logic bên trong**
#
# 1. Chuyển "15 củ", "5tr5" về dạng số (`_expand_money`), rồi viết thường và bỏ dấu (`normalize`).
# 2. Dò lần lượt: phụ kiện không bán → ngành hàng → hãng (có cả tên dòng máy: iPhone là Apple) → RAM, bộ nhớ, pin,
#    màn hình → màu (màu tiếng Việt phải có chữ "màu"; màu tiếng Anh như black, purple thì không cần) → có dây hay
#    không dây, chống ồn → giá.
# 3. "dưới" thành `lte` (nhỏ hơn hoặc bằng), "trên" thành `gte`, "khoảng" thành giá ±15%, số tiền đứng một mình là
#    mức tối đa.

# %%
show_code(parse_constraints)

# %% [md]
# ### D2. Điều kiện cứng duy nhất: ngành hàng
# Hỏi điện thoại thì laptop và tai nghe bị loại ngay. Mọi điều kiện khác là **mềm**.

# %%
from search.ranking import rank_posts
from search.retrieval import BM25Retriever, VectorRetriever, category_matches

eligible = {i: p for i, p in posts_in_db.items() if category_matches(p, constraints)}
print(f"Còn {len(eligible)}/{len(posts_in_db)} bài:", sorted(eligible))

# %% [md]
# ### D3. Kênh 1: từ khóa (BM25)
# Chữ được bỏ dấu, tách từ. Chữ của bài gồm tiêu đề, mô tả, ngành hàng, hãng, mẫu máy, tình trạng, nơi bán và dòng
# thông số. Bài chứa nhiều từ hiếm của câu hỏi được điểm cao.

# %%
from search.retrieval import _terms

print("Từ của câu hỏi:", _terms(QUERY))
bm25 = BM25Retriever(eligible)
keyword = bm25.search(QUERY, DEPTH)
display(pd.DataFrame([{"hạng": rank, "bài": name_of(i), "điểm BM25": round(score, 3),
                       "từ trùng": sorted(set(_terms(QUERY)) & set(bm25.documents[i][0]))}
                      for rank, (i, score) in enumerate(keyword[:6], 1)]))

# %% [md]
# **Công thức BM25** cho mỗi từ của câu hỏi trong mỗi bài:
#
# - `IDF = ln(1 + (N − n + 0,5) / (n + 0,5))`: từ càng **ít bài có** thì càng đáng giá.
# - `điểm = IDF × f × 2,2 / (f + 1,2 × (0,25 + 0,75 × độ dài bài / độ dài trung bình))`, với `f` là số lần từ xuất
#   hiện. Lặp nhiều thì tăng nhưng chậm dần; bài dài bị trừ bớt.
#
# Điểm của bài là tổng trên các từ.

# %%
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

# %% [md]
# ### D4a. Kênh 2 và 3: vector chữ, vector ảnh
# Mã hóa **câu hỏi** rồi tính cosine với các vector đã lưu. Mỗi bài lấy ảnh giống nhất.

# %%
def vector_channel(name, encode):
    return VectorRetriever([row for row in saved[name] if row[0] in eligible], encode)


channels = {"text": vector_channel("text", encoder.embed_query),
            "image": vector_channel("image", encoder.embed_image_query)}
for name, channel in channels.items():
    found = channel.search(QUERY, DEPTH)
    print("Kênh", "vector chữ" if name == "text" else "vector ảnh")
    display(pd.DataFrame([{"hạng": rank, "bài": name_of(i), "cosine": round(score, 3)}
                          for rank, (i, score) in enumerate(found[:5], 1)]))

# %% [md]
# **Logic bên trong:** mã hóa câu hỏi thành vector, nhân với vector từng bài (cosine). Một bài có nhiều ảnh thì lấy
# **ảnh giống nhất**, và ảnh đó được hiện làm bằng chứng. Mỗi kênh giữ tối đa 100 bài.
#
# Kênh vector đem **nguyên câu hỏi** đi mã hóa, kể cả phần "dưới 8 triệu"; vector không hiểu so sánh số, nên việc
# kiểm giá là của phần luật.
#
# **Trên web:** khi mô hình ngôn ngữ bật, các kênh nhận cụm `searchText` ngắn (đã bỏ giá, hãng, thông số) chứ không
# phải nguyên câu; notebook này không có khóa mô hình nên dùng nguyên câu.

# %%
show_code(VectorRetriever.search)

# %% [md]
# ### D4b. Kênh 4: tìm bằng ảnh người mua gửi
# **File:** `main.py` (`ChatPayload.image`, `chat`, `_rank`), `search/embeddings.py` (`embed_photo`), `search/ranking.py` (`rank_posts`).
#
# Người mua đính kèm một ảnh trong khung chat, có thể kèm chữ ("dưới 8 triệu"). Hệ thống làm hai việc:
#
# 1. Ảnh được đổi thành **vector 512 số bằng chính mô hình CLIP** đã dùng cho ảnh bài đăng, nên hai bên nằm trong
#    cùng một không gian và so được với nhau bằng cosine (như phần B).
# 2. Vector đó là **một kênh riêng, tên "photo"**, đứng cạnh các kênh BM25, vector chữ và "image" (chữ → ảnh). Các kênh
#    được hợp nhất bằng RRF và chấm điều kiện như phần D. Một bài có tối đa 4 ảnh thì lấy **ảnh giống nhất**.
#
# Ảnh chỉ nằm trong bộ nhớ lúc tìm, **không được lưu**. Có ảnh thì trợ lý luôn tìm hàng (không coi là lời chào hay
# câu hỏi hướng dẫn). Trên web, backend kiểm tra file có đúng là ảnh không và thu nhỏ trước khi gửi sang đây.

# %%
from search.embeddings import Embeddings

show_code(Embeddings.embed_photo, main._rank)

# %% [md]
# ### D5. Hợp nhất ba bảng xếp hạng (RRF)
# Điểm của ba kênh khác thang đo nên chỉ dùng **thứ hạng**: mỗi kênh cho `trọng số / (60 + hạng)`, cộng lại,
# rồi chia cho mức tối đa (đứng đầu cả ba kênh). Ví dụ dưới đây dùng ba kênh vì chưa có ảnh người mua gửi; khi có ảnh,
# kênh "photo" (trọng số 1,0) thành kênh thứ tư và mức tối đa tính trên cả bốn kênh.

# %%
config = app.state.ranking
ranks = {"bm25": {i: r for r, (i, _) in enumerate(keyword, 1)}}
for name, channel in channels.items():
    ranks[name] = {i: r for r, (i, _) in enumerate(channel.search(QUERY, DEPTH), 1)}
top = sum(config.weights[name] for name in ranks) / (config.k0 + 1)
rrf = {i: sum(config.weights[n] / (config.k0 + ranks[n][i]) for n in ranks if i in ranks[n]) / top for i in eligible}
print("Trọng số:", {name: config.weights[name] for name in ranks}, "| k0 =", config.k0)
# config.weights còn một kênh thứ tư, "photo", chỉ chạy khi người mua gửi ảnh (mục D4b).
display(pd.DataFrame([{"bài": name_of(i), "hạng từ khóa": ranks["bm25"].get(i), "hạng chữ": ranks["text"].get(i),
                       "hạng ảnh": ranks["image"].get(i), "điểm RRF": round(value, 3)}
                      for i, value in sorted(rrf.items(), key=lambda kv: -kv[1])]))

# %% [md]
# **Ví dụ cách cộng:** bài đứng hạng 1 ở từ khóa, hạng 2 ở chữ, hạng 3 ở ảnh được
# `1/61 + 1/62 + 0,5/63 = 0,0405`; tối đa là `2,5/61 = 0,0410`; vậy điểm là `0,99`. Bài không xuất hiện ở kênh nào thì
# kênh đó cộng 0. Khi có thêm kênh "photo", mức tối đa là `3,5/61`.
#
# Số 60 làm cho chênh lệch giữa hạng 1 và hạng 2 không quá lớn. Kênh ảnh trọng số 0,5 vì kém tin cậy hơn.

# %% [md]
# ### D6. Chấm điều kiện (đề xuất C1)
# **File:** `search/constraints.py` (`check_constraint`), `search/ranking.py` (`rank_posts`).
# Mỗi điều kiện trên mỗi bài có một trong ba trạng thái: **thỏa**, **chưa xác định** (người bán không ghi),
# **vi phạm**.
#
# `điểm = RRF + 0,2 × số thỏa − 0,1 × số chưa xác định − 0,8 × số vi phạm`
#
# Bài vi phạm bị đẩy xuống chứ không biến mất, để người mua vẫn thấy lựa chọn gần nhất.

# %%
results = rank_posts(eligible, bm25, QUERY, constraints, 10, config, channels)
rows = []
for position, result in enumerate(results, 1):
    states = [check["state"] for check in result["checks"]]
    rows.append({"hạng": position, "bài": name_of(result["postId"]), "RRF": round(rrf[result["postId"]], 3),
                 "thỏa": states.count("SATISFIED"), "chưa rõ": states.count("UNKNOWN"),
                 "vi phạm": states.count("VIOLATED"), "điểm cuối": round(result["score"], 3)})
display(pd.DataFrame(rows))
print("Chi tiết bài đứng đầu:")
display(pd.DataFrame(results[0]["checks"]))
show_photos([r["postId"] for r in results[:5]], [f"hạng {n}: #{r['postId']}" for n, r in enumerate(results[:5], 1)], 5)

# %% [md]
# **Tính lại bằng tay cho bài đứng đầu**

# %%
best = results[0]
states = [check["state"] for check in best["checks"]]
s, u, v = states.count("SATISFIED"), states.count("UNKNOWN"), states.count("VIOLATED")
by_hand = rrf[best["postId"]] + config.a * s - config.b * u - config.c * v
print(f"{rrf[best['postId']]:.3f} + {config.a}×{s} − {config.b}×{u} − {config.c}×{v} = {by_hand:.3f}")
print("Web tính:", round(best["score"], 3))

from search.constraints import check_constraint

show_code(check_constraint, rank_posts)

# %% [md]
# **Vì sao phạt vi phạm (0,8) nặng hơn thưởng thỏa (0,2)?** RRF nằm trong khoảng 0 đến 1, nên một vi phạm gần như xóa
# hết điểm liên quan: bài đúng yêu cầu luôn có lợi thế hơn bài sai. "Chưa xác định" chỉ bị trừ nhẹ vì người bán có
# thể chỉ quên ghi. Ba hệ số được chọn trên tập validation của nghiên cứu (tiếng Anh).

# %% [md]
# ### D6b. Thông số thiếu thì lấy từ danh mục mẫu máy
# Một bài đăng chỉ ghi "iPhone 14 128GB" (không nói loại màn hình). Danh mục nhận ra mẫu máy và trả lời thay,
# kèm dấu `basis: "catalog"` để câu trả lời nói rõ "theo thông số hãng".

# %%
demo = {"categorySlug": "dien-thoai", "title": "iPhone 14 128GB màu tím", "brand": "Apple", "model": None, "specs": {}}
entry = catalog.match(demo)
print("Nhận ra mẫu:", entry.id if entry else None, "| nguồn:", entry.sources if entry else None)
for name, operator, value in (("panelType", "eq", "OLED"), ("refreshHz", "gte", 90)):
    print(" ", check_constraint(demo, {"name": name, "operator": operator, "value": value}))

# Mỗi mẫu máy lấy đúng thông số của nó (iPhone 14: 60 Hz, 14 Pro Max: 120 Hz; cả hai đều là OLED nên loại màn hình
# không phân biệt được), còn máy lạ thì "chưa rõ".
for title in ("iPhone 14 128GB màu tím", "iPhone 14 Pro Max 256GB", "Điện thoại lạ không rõ mẫu"):
    post = {**demo, "title": title}
    print(f"{title!r:34} →", check_constraint(post, {"name": "refreshHz", "operator": "gte", "value": 90})["state"])

# %% [md]
# ### D6c. Cảnh báo bài đăng gắn vào kết quả
# `rank_posts` còn gắn cảnh báo bài đăng bất thường vào từng kết quả; luật cảnh báo trình bày ở mục G2.

# %% [md]
# ## E. Trợ lý trả lời trọn một câu
# **File:** `main.py`, hàm `chat`. Thứ tự xử lý:
#
# 1. Chào hỏi, cảm ơn? → trả lời cố định (`assistant/smalltalk.py`).
# 2. Câu hỏi "làm thế nào"? → trích đoạn tài liệu hướng dẫn (`assistant/knowledge.py`).
# 3. Còn lại → tách điều kiện, **cộng dồn với các lượt trước**, tìm kiếm như phần D, viết câu trả lời theo mẫu.
#
# **Trên web:** khi mô hình ngôn ngữ bật, bước hiểu câu hỏi (mục D1a) chạy ngay sau lời chào, và `intent` của mô hình
# quyết định hướng dẫn hay tìm hàng; luật `is_question` ở dưới chỉ là phương án dự phòng.
#
# ### E1. Ba nhánh xử lý, nhớ điều kiện qua lượt

# %%
def ask(message, session="demo"):
    response = client.post("/v1/chat", json={"userId": 1, "sessionId": session, "message": message})
    response.raise_for_status()
    events = {}
    for block in response.text.strip().split("\n\n"):
        event, data = block.split("\n", 1)
        events.setdefault(event.removeprefix("event: "), []).append(json.loads(data.removeprefix("data: ")))
    done = events["done"][0]
    print("\n" + "=" * 90 + f"\nNGƯỜI MUA: {message}\n[nhánh: {done['mode']}]")
    if events["constraints"][0]:
        print("[điều kiện đang nhớ:", [(c["name"], c["operator"], c["value"]) for c in events["constraints"][0]], "]")
    print("TRỢ LÝ:", "".join(token["text"] for token in events["token"]))


ask("xin chào shop")
ask("kiểm tra pin iPhone cũ thế nào")
ask("mình muốn mua điện thoại iPhone")
ask("dưới 8 triệu thôi")
ask("màu tím")

# %% [md]
# **Logic của ba nhánh**
#
# - **Chào hỏi:** chỉ khi **cả câu** là lời chào hay cảm ơn. "chào shop, tìm laptop" vẫn là tìm kiếm.
# - **Câu hỏi cách làm:** câu có cụm như "thế nào", "kiểm tra", "lưu ý", và không nêu giá. Tài liệu được cắt thành đoạn
#   tối đa 900 ký tự; đoạn phải trùng ít nhất 2 từ có nghĩa và một nửa số từ của câu; xếp bằng BM25, đoạn có tiêu đề
#   khớp được cộng thêm. Không đoạn nào đạt thì chuyển sang tìm hàng.
# - **Tìm hàng:** điều kiện mới thay điều kiện cùng tên (riêng hãng: "Apple" và "không phải Samsung" không thay nhau);
#   nói "bỏ giới hạn giá" thì xóa; **đổi ngành hàng** thì chỉ giữ lại giá. Câu ngắn (tối đa 6 từ, cùng ngành hàng) chỉ
#   thêm hoặc bỏ điều kiện, như "dưới 15 triệu thôi", được tìm cùng mô tả của lượt trước (`search/follow_up.py`, chỉ
#   giữ trong bộ nhớ).

# %%
from assistant.smalltalk import small_talk
from assistant.knowledge import find_passages, is_question
from store import Store

show_code(small_talk, is_question, find_passages, Store.merge_constraints)

# %% [md]
# ### E2. Câu trả lời có bằng chứng
# Câu trả lời mẫu chỉ nêu **dữ kiện có trong bài đăng** và nói rõ điều gì không đạt hoặc chưa xác định, nên không
# bịa thông tin. Web có sẵn đường gọi mô hình ngôn ngữ (`LLMAnswerGenerator`), nhưng **đang tắt** vì không đặt khóa.
#
# Một giới hạn: câu lạc đề không phải lời chào vẫn bị đem đi tìm hàng.

# %%
ask("hôm nay trời mưa không", session="lac_de")

# %% [md]
# ### E3. Chat bằng ảnh
# Kênh "photo" đã giải thích ở mục D4b; dưới đây chạy qua trợ lý.
#
# #### E3.1. Chuẩn bị ảnh dùng để hỏi
# Mỗi sản phẩm mẫu có 3 ảnh, nhưng chỉ **2 ảnh đầu** đã lập chỉ mục. Ảnh thứ ba của cùng sản phẩm được dùng làm
# ảnh hỏi, nên hệ thống chưa từng thấy đúng tấm ảnh này.

# %%
import base64

QUERY_PHOTOS = WORK / "anh_hoi"
QUERY_PHOTOS.mkdir()


def query_photo(post_id):
    post = posts[post_id]
    links = PHOTO_LINKS[post["model"]][post["specs"]["color"]]
    if len(links) < 3:
        return None
    try:
        with urlopen(Request(links[2], headers={"User-Agent": "demo-notebook"}), timeout=30) as response:
            image = Image.open(BytesIO(response.read())).convert("RGB")
    except OSError as error:
        print("Không tải được ảnh hỏi của bài", post_id, "-", error)
        return None
    image.thumbnail((800, 800))
    file = QUERY_PHOTOS / f"{post_id}.jpg"
    image.save(file, "JPEG")
    return file


query_images = {post_id: file for post_id in posts if (file := query_photo(post_id))}
print(len(query_images), "ảnh hỏi:", sorted(query_images))


def chat_with_photo(file, message="", session="anh"):
    """Giống ask() ở phần E, nhưng kèm ảnh. Trả về kết quả xếp hạng và phần done."""
    body = {"userId": 1, "sessionId": session, "message": message,
            "image": base64.b64encode(file.read_bytes()).decode()}
    response = client.post("/v1/chat", json=body)
    response.raise_for_status()
    events = {}
    for block in response.text.strip().split("\n\n"):
        event, data = block.split("\n", 1)
        events.setdefault(event.removeprefix("event: "), []).append(json.loads(data.removeprefix("data: ")))
    return events["results"][0], events["done"][0]


def show_photo_search(post_id, message=""):
    results, done = chat_with_photo(query_images[post_id], message, session=f"anh{post_id}{len(message)}")
    print(f"Ảnh hỏi: ảnh thứ ba của #{post_id} {posts[post_id]['title']} | chữ kèm theo: {message!r}"
          f" | cảnh báo: {done['warnings']}")
    display(pd.DataFrame([{"hạng": n, "bài": name_of(r["postId"]), "giá": f"{posts[r['postId']]['price']:,}",
                           "hạng kênh ảnh gửi": r["channels"].get("photo"), "hạng chữ → ảnh": r["channels"]["image"],
                           "hạng chữ": r["channels"]["text"], "hạng từ khóa": r["channels"]["bm25"],
                           "điểm cuối": round(r["score"], 3)} for n, r in enumerate(results[:5], 1)]))
    figure, axes = plt.subplots(1, 6, figsize=(14, 2.6))
    for axis in axes:
        axis.axis("off")
    axes[0].imshow(Image.open(query_images[post_id]))
    axes[0].set_title("ẢNH HỎI", fontsize=8, color="crimson")
    for axis, (n, r) in zip(axes[1:], enumerate(results[:5], 1)):
        axis.imshow(photo(r["postId"]))
        axis.set_title(f"hạng {n}: #{r['postId']}", fontsize=8)
    plt.tight_layout()
    plt.show()
    return results

# %% [md]
# #### E3.2. Chỉ gửi ảnh, không kèm chữ
# Hai kênh chữ không có câu hỏi nên bỏ qua; kết quả chỉ dựa vào độ giống của ảnh. Ảnh hỏi là chiếc **iPhone 14 màu tím**.
#
# Nhìn kết quả: chiếc tím đúng bài đứng **hạng 3**, sau iPhone 14 màu xanh và iPhone 13 Pro. Ba máy này nhìn rất
# giống nhau nên mô hình nhầm màu và đời; cả ba đều là iPhone, và các kết quả tiếp theo thuộc hãng khác.

# %%
first = show_photo_search(1)

# %% [md]
# #### E3.3. Ảnh kèm chữ
# Cùng ảnh đó, thêm "dưới 8 triệu". Phần chữ được **tách điều kiện và chấm C1** như phần D: hai chiếc iPhone 14
# (8,5 và 9,9 triệu) vượt giá nên bị trừ điểm và rơi khỏi đầu bảng. Còn lại các bài hợp giá, và ảnh chỉ quyết định thứ
# tự giữa chúng.
#
# Vì "dưới 8 triệu" không nói ngành hàng, bảng vẫn lẫn cả laptop và tai nghe: ngành hàng chỉ là điều kiện cứng khi
# người mua nói ra ("điện thoại", "laptop"…).

# %%
second = show_photo_search(1, "dưới 8 triệu")

# %% [md]
# #### E3.4. Thử vài sản phẩm khác
# Mỗi lần hỏi bằng ảnh thứ ba của một sản phẩm; ta xem sản phẩm đó đứng hạng mấy.

# %%
rows = []
for post_id in sorted(query_images):
    results, _ = chat_with_photo(query_images[post_id], session=f"thu{post_id}")
    order = [r["postId"] for r in results]
    rows.append({"bài (ảnh hỏi)": name_of(post_id), "hạng đúng bài": order.index(post_id) + 1 if post_id in order else None,
                 "bài đứng đầu": name_of(order[0])})
table = pd.DataFrame(rows)
display(table)
hits = table["hạng đúng bài"]
print(f"Đúng ở hạng 1: {(hits == 1).sum()}/{len(table)} | trong 3 hạng đầu: {(hits <= 3).sum()}/{len(table)}")

# %% [md]
# **Đọc kết quả cho đúng:**
#
# - Đây chỉ là **phép thử nhỏ để xem kênh ảnh chạy**: 16 bài mẫu do nhóm soạn, ảnh hỏi cùng nguồn với ảnh trong
#   chỉ mục. Nó **không phải đánh giá chất lượng**; chưa đo trên dữ liệu thật của sàn.
# - CLIP tìm theo kiểu **"trông giống"**. Bảng trên cho thấy điều đó: các **laptop** hay bị nhầm với nhau (trong bảng trên, phần lớn
#   lần hỏi bằng ảnh laptop không ra đúng máy đó ở hạng 1), và cùng một dòng iPhone khác màu có thể lên trước đúng chiếc. Vì
#   vậy ảnh là một kênh trong nhiều kênh, không quyết định một mình, và thông số vẫn phải đối chiếu bằng điều kiện
#   ở phần D.
# - Trọng số kênh "photo" là **1,0 đặt tay**, chưa được chọn bằng thực nghiệm.

# %% [md]
# ## F. Gợi ý
# **File:** `recommend/recommender.py` (`ContentRecommender`), `recommend/interest.py`.
#
# Web ghi lại hành vi (xem, thả tim, lưu, nhắn người bán). Mỗi loại có trọng số; **vector sở thích** của người dùng
# là tổng có trọng số các vector bài họ quan tâm. Bài chưa xem được xếp theo độ gần với vector đó, cộng thêm phần
# trùng ngành hàng, cấu hình, giá và lần tìm gần đây.

# %%
weights = app.state.ranking.recommendation
print("Trọng số hành vi: xem", weights.view_weight, "| tim", weights.like_weight, "| lưu", weights.save_weight,
      "| nhắn", weights.message_weight)
USER = 7


def recommend():
    answer = client.get("/v1/recommendations", params={"userId": USER, "limit": 5}).json()
    display(pd.DataFrame([{"bài": name_of(r["postId"]), "điểm": round(r["score"], 3), "lý do": r["reason"]}
                          for r in answer["results"]]))


print("Người mới, chưa có hành vi:")
recommend()
for post_id, kind in ((1, "VIEW"), (2, "VIEW"), (2, "SAVE")):
    client.post("/v1/events", json={"userId": USER, "postId": post_id, "type": kind}).raise_for_status()
print("Sau khi xem bài #1, xem và lưu bài #2:")
show_photos([1, 2], columns=6)
recommend()

# %% [md]
# Các trọng số này nhóm **đặt tay**, chưa đo trên người dùng thật (trừ tỷ lệ chữ/ảnh 0,5 : 0,5 của vector bài, chọn trên
# tập validation của nghiên cứu). Trên web, bảng tin còn trộn gợi ý với bài theo
# thời gian; phần trộn nằm ở máy chủ Java nên không có trong notebook.

# %% [md]
# **Logic bên trong**
#
# 1. Mỗi bài có một vector gộp: vector chữ và vector ảnh, mỗi bên nhân `√0,5`, nối lại (896 số).
# 2. Mỗi bài đã quan tâm chỉ tính **tín hiệu mạnh nhất** (nhắn > lưu > tim > xem), lấy tối đa 50 bài gần nhất.
# 3. Vector sở thích = tổng (trọng số × vector bài). Sự kiện cũ nhẹ dần: trọng số giảm một nửa cho mỗi
#    `history_half_life` (20) sự kiện mới hơn.
# 4. `điểm = cosine(sở thích, bài) + 0,3 × phần cùng ngành + 0,4 × độ gần cấu hình và giá + 0,3 × khớp lần tìm gần đây`.
# 5. Bỏ bài đã xem và bài của chính mình; mỗi mẫu máy chỉ đưa một bài lên trước.
# 6. Đa dạng hóa (MMR, `diversity` = 0,7): chọn dần từng bài, bài quá giống bài đã chọn bị đẩy xuống. Bước này chỉ
#    đổi **thứ tự**, không đổi điểm ở bảng tính tay bên dưới.

# %%
from recommend.recommender import ContentRecommender, _content_vectors
from recommend.interest import Interest

show_code(ContentRecommender.recommend, Interest.alike)

_, history, all_vectors = store.recommendation_data(USER, app.state.embeddings.model_keys())
items = _content_vectors(all_vectors, weights.text_weight)
strength = {"VIEW": weights.view_weight, "LIKE": weights.like_weight, "SAVE": weights.save_weight,
            "MESSAGE": weights.message_weight}
print("Lịch sử (tín hiệu mạnh nhất mỗi bài):", history)
half_life, last = weights.history_half_life, len(history) - 1
fade = [0.5 ** ((last - position) / half_life) if half_life else 1.0 for position in range(len(history))]
profile = sum(strength[kind] * fade[position] * items[i] for position, (i, kind) in enumerate(history))
profile = profile / np.linalg.norm(profile)
interest = Interest([(posts_in_db[i], strength[kind] * fade[position]) for position, (i, kind) in enumerate(history)],
                    store.recent_searches(USER, 5))
rows = []
for i, post in posts_in_db.items():
    if i not in dict(history):
        parts = (float(profile @ items[i]), weights.category_weight * interest.category(post),
                 weights.spec_weight * interest.alike(post), weights.search_weight * interest.searched(post))
        rows.append({"bài": name_of(i), "cosine": parts[0], "ngành": parts[1], "cấu hình, giá": parts[2],
                     "lần tìm": parts[3], "tổng": sum(parts)})
print("Tính tay (thứ tự trên web có thể khác ở những chỗ MMR đẩy bài giống xuống):")
display(pd.DataFrame(rows).sort_values("tổng", ascending=False).head(5).round(3))

# %% [md]
# ## G. Hỗ trợ người bán
# ### G1. Gợi ý giá khi đăng bài
# **File:** `listing/listing_features.py` rút đặc trưng từ tiêu đề, mô tả, thông số; `listing/price.py` ước lượng.
# Giá viết trong chữ bị **xóa trước** để mô hình không "đọc trộm" đáp án.

# %%
from listing import listing_features

listing = {"category": "phone", "title": "iPhone 13 128GB bản VN/A, giá 9 triệu", "brand": "Apple",
           "model": "iPhone 13", "description": "Máy đẹp 98%, pin 86%, còn bảo hành 3 tháng", "condition": "used",
           "conditionPercent": 98, "specs": {"storageGb": 128, "batteryHealth": 86}}
print("Tiêu đề sau khi xóa giá:", listing_features.remove_prices(listing["title"]))
features = listing_features.extract(listing)
display(pd.Series({k: v for k, v in features.items() if v == v and v not in ("unknown", 0, 0.0)}, name="đặc trưng rút ra").to_frame())

# %% [md]
# Bộ mô hình giá học từ tin rao thu thập công khai nên **không đưa lên Kaggle**. Bảng dưới đây là kết quả đã chạy
# **trên máy của nhóm** bằng đúng `listing/price.py`, lưu lại để trình bày. Muốn chạy trực tiếp thì demo trên web.

# %%
saved_prices = json.loads((DATA / "gia_da_chay.json").read_text(encoding="utf-8"))
display(pd.DataFrame(saved_prices["ket_qua"]))
print(saved_prices["ghi_chu"])

# %% [md]
# Khi trình bày, nói rõ: **điện thoại** dùng trung vị giá của các tin tương tự (mô hình không hơn cách này nên giữ
# cách đơn giản); **laptop và tai nghe** dùng mô hình CatBoost. Sai số của tai nghe lớn, chỉ nên xem là tham khảo.

# %% [md]
# **Logic ước lượng giá**
#
# 1. Rút đặc trưng: hãng, dòng máy, RAM, bộ nhớ, chip, tình trạng, bảo hành, dấu hiệu hỏng…
# 2. Không nhận ra dòng máy và thiếu quá nhiều thông số thì **không đoán**.
# 3. Laptop, tai nghe: CatBoost (nhiều cây quyết định cộng lại) dự đoán **logarit** của giá, rồi đổi ngược.
# 4. Điện thoại: lấy trung vị của nhóm cụ thể nhất có dữ liệu (hãng + dòng + cấu hình, rồi rộng dần).
# 5. Khoảng giá lấy từ độ lệch trên dữ liệu kiểm tra; dưới 20 tin tương tự thì cảnh báo.

# %%
from listing.price import PriceEstimator

show_code(PriceEstimator.estimate, listing_features.baseline_keys)

# %% [md]
# ### G2. Cảnh báo bài đăng bất thường
# **File:** `listing/listing_warnings.py`. Luật kiểm tra mâu thuẫn giữa tiêu đề và thông số, và giá trị ngoài khoảng.

# %%
from listing.listing_warnings import listing_warnings

cases = {
    "Bài bình thường": posts[1],
    "Tiêu đề 256GB, ô thông số 128GB": {**posts[1], "title": "iPhone 14 256GB", "specs": {"storageGb": 128}},
    "Giá quá thấp": {**posts[1], "price": 20000},
    "Máy mới mà pin 70%": {**posts[1], "condition": "NEW", "specs": {"batteryHealth": 70}},
}
for label, post in cases.items():
    print(f"{label}: {[w['message'] for w in listing_warnings(post)] or 'không cảnh báo'}")

# %% [md]
# **Logic bên trong:** đọc dung lượng, cỡ màn hình, giá được viết trong tiêu đề và mẫu máy, so với ô thông số. Tiêu đề
# liệt kê nhiều lựa chọn ("128/256GB", "hoặc") thì bỏ qua để tránh báo nhầm. Cảnh báo chỉ để người mua kiểm tra lại,
# không chặn bài.

# %%
show_code(listing_warnings)

# %% [md]
# ## H. Tóm tắt
#
# | Tính năng | Cách làm | Có học máy? |
# |---|---|---|
# | Mã hóa ảnh, chữ | Mô hình có sẵn (CLIP, MiniLM) | Có, không tự huấn luyện |
# | Tìm từ khóa | BM25 | Không |
# | Tìm bằng ảnh người mua gửi | Vector CLIP của ảnh, thêm một kênh (photo) | Dùng mô hình có sẵn |
# | Hợp nhất | RRF có trọng số | Không |
# | Tách và chấm điều kiện (C1) | Luật, công thức | Không; hệ số chọn trên tập validation |
# | Trả lời của trợ lý | Mẫu câu, trích tài liệu | Không (mô hình ngôn ngữ đang tắt) |
# | Gợi ý | Vector nội dung và luật | Dùng vector có sẵn |
# | Gợi ý giá | Trung vị tin tương tự (điện thoại), CatBoost (laptop, tai nghe) | Một phần |
# | Cảnh báo | Luật | Không |
#
# **Giới hạn chính:** hiểu câu hỏi còn đơn giản; chưa đo chất lượng trên người dùng thật; gợi ý chưa được đánh giá
# trên sàn.

# %% [md]
# ### Câu hỏi thường gặp khi bảo vệ
#
# | Hỏi | Trả lời |
# |---|---|
# | Nhóm có huấn luyện mô hình mã hóa không? | Không. Dùng CLIP và MiniLM có sẵn, ghim phiên bản |
# | Vậy phần nhóm làm là gì? | Ghép các kênh, tách và chấm điều kiện (C1), luồng trợ lý, gợi ý, đưa vào web |
# | Sao dùng cả từ khóa và vector? | Từ khóa giỏi khớp tên máy chính xác; vector bắt được cách nói khác |
# | Sao không cộng thẳng điểm ba kênh? | Ba loại điểm khác thang đo, nên chỉ dùng thứ hạng |
# | Sao điều kiện không phải bộ lọc cứng? | Người bán hay bỏ trống thông số; lọc cứng làm mất bài tốt |
# | Có dùng mô hình ngôn ngữ không? | Web có đường gọi nhưng đang tắt; câu trả lời theo mẫu |
# | Vector lưu ở đâu? | Bảng `post_vectors` trong SQLite của dịch vụ AI; so lần lượt, đủ nhanh khi ít bài |
# | Nhiều bài thì sao? | Phải dùng chỉ mục tìm gần đúng (ví dụ HNSW); nhóm chưa làm |
# | Có tìm bằng ảnh người dùng gửi không? | Có: ảnh thành vector bằng CLIP, thành kênh "photo" rồi hợp nhất như các kênh khác (mục D4b). Ảnh không được lưu. Phép thử nhỏ: đúng hạng 1 ở 9/14 ảnh, chưa phải đánh giá |
