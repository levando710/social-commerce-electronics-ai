# -*- coding: utf-8 -*-
"""Vẽ sơ đồ pipeline các tính năng AI trên web: sinh SVG rồi chụp thành PNG bằng Chrome/Edge có sẵn.

Chạy:  python -X utf8 docs/hinh/so_do/ve_so_do.py
"""
import shutil
import subprocess
import tempfile
import textwrap
from html import escape
from pathlib import Path

OUT = Path(__file__).resolve().parent

# loại ô: (màu nền, màu viền, nét đứt)
KINDS = {
    "io": ("#ffffff", "#475569", False),      # người dùng / đầu vào, đầu ra
    "rule": ("#fef3c7", "#b45309", False),    # luật, công thức viết tay
    "model": ("#dbeafe", "#1d4ed8", False),   # mô hình có sẵn
    "train": ("#ede9fe", "#6d28d9", False),   # mô hình / số liệu nhóm tự huấn luyện
    "store": ("#dcfce7", "#15803d", False),   # lưu trữ
    "off": ("#f1f5f9", "#64748b", True),      # chưa bật / thử nghiệm
}
LEGEND = [("io", "Vào / ra"), ("rule", "Luật, công thức viết tay"), ("model", "Mô hình có sẵn"),
          ("train", "Nhóm tự huấn luyện"), ("store", "Lưu trữ"), ("off", "Chưa bật / thử nghiệm")]

MARGIN, FLOW_W, NOTE_W, GAP_X, GAP_Y = 40, 760, 380, 20, 38
TITLE_SIZE, BODY_SIZE, LINE_H = 17, 15, 21


def wrap(text, width_px, size):
    chars = max(10, int(width_px / (size * 0.53)))
    lines = []
    for part in text.split("\n"):
        lines += textwrap.wrap(part, chars, break_long_words=False) or [""]
    return lines


def text(x, y, content, size=BODY_SIZE, color="#0f172a", anchor="middle", weight="normal"):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}" '
            f'font-weight="{weight}">{escape(content)}</text>')


def arrow(points, dashed=False):
    path = "M" + " L".join(f"{x},{y}" for x, y in points)
    dash = ' stroke-dasharray="6 5"' if dashed else ""
    return f'<path d="{path}" fill="none" stroke="#334155" stroke-width="1.8" marker-end="url(#a)"{dash}/>'


def box(x, y, w, h, kind, lines):
    fill, stroke, dashed = KINDS[kind]
    dash = ' stroke-dasharray="7 5"' if dashed else ""
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" stroke="{stroke}" '
           f'stroke-width="1.8"{dash}/>']
    top = y + (h - len(lines) * LINE_H) / 2 + 15
    for i, (line, is_title) in enumerate(lines):
        out.append(text(x + w / 2, top + i * LINE_H, line, TITLE_SIZE if is_title else BODY_SIZE,
                        weight="bold" if is_title else "normal"))
    return out


def N(kind, title, body=""):
    return kind, title, body


def row(*nodes, note="", link=True):
    return {"nodes": nodes, "note": note, "link": link}


def head(label):
    return {"head": label}


def draw(name, title, items, foot=(), notes=True):
    legend_width = sum(40 + len(label) * 7.0 for _, label in LEGEND)
    width = max(MARGIN * 2 + FLOW_W + (NOTE_W + 30 if notes else 0), int(MARGIN * 2 + legend_width))
    body, y = [], 78
    body.append(text(MARGIN, 44, title, 25, anchor="start", weight="bold"))
    if notes:
        body.append(text(MARGIN + FLOW_W + 30, 66, "Ví dụ / ghi chú", 14, "#64748b", "start", "bold"))
    previous = None  # [(tâm x, đáy y, kind)]
    for item in items:
        if "head" in item:
            y += 6 if previous else 0
            body.append(f'<line x1="{MARGIN}" y1="{y}" x2="{width - MARGIN}" y2="{y}" stroke="#cbd5e1"/>')
            body.append(text(MARGIN, y + 24, item["head"], 18, "#1e293b", "start", "bold"))
            y += 40
            previous = None
            continue
        nodes = item["nodes"]
        w = (FLOW_W - GAP_X * (len(nodes) - 1)) / len(nodes)
        cells = []
        for kind, head_text, detail in nodes:
            lines = [(line, True) for line in wrap(head_text, w - 20, TITLE_SIZE)]
            if detail:
                lines += [(line, False) for line in wrap(detail, w - 20, BODY_SIZE)]
            cells.append((kind, lines))
        note_lines = wrap(item["note"], NOTE_W - 24, 14) if item["note"] else []
        h = max([len(lines) * LINE_H + 20 for _, lines in cells] + [len(note_lines) * 19 + 16])
        if previous and item["link"]:
            y += GAP_Y
        elif previous:
            y += 14
        current = []
        for i, (kind, lines) in enumerate(cells):
            x = MARGIN + i * (w + GAP_X)
            body += box(x, y, w, h, kind, lines)
            current.append((x + w / 2, y + h, kind))
        if previous and item["link"]:
            mid = y - GAP_Y / 2
            if len(previous) == len(current):
                for (px, py, _), (cx, _, kind) in zip(previous, current):
                    body.append(arrow([(px, py), (cx, y - 3)], kind == "off"))
            elif len(previous) == 1:
                px, py, _ = previous[0]
                for cx, _, kind in current:
                    body.append(arrow([(px, py), (px, mid), (cx, mid), (cx, y - 3)], kind == "off"))
            else:
                cx = current[0][0]
                for px, py, kind in previous:
                    body.append(arrow([(px, py), (px, mid), (cx, mid), (cx, y - 3)], kind == "off"))
        if note_lines:
            nx = MARGIN + FLOW_W + 30
            nh = len(note_lines) * 19 + 16
            ny = y + (h - nh) / 2
            body.append(f'<rect x="{nx}" y="{ny}" width="{NOTE_W}" height="{nh}" rx="6" fill="#f8fafc"/>')
            body.append(f'<rect x="{nx}" y="{ny}" width="3" height="{nh}" fill="#94a3b8"/>')
            for i, line in enumerate(note_lines):
                body.append(text(nx + 14, ny + 22 + i * 19, line, 14, "#334155", "start"))
        previous = current
        y += h

    y += 34
    for line in foot:
        for piece in wrap(line, width - 2 * MARGIN, 15):
            body.append(text(MARGIN, y, piece, 15, "#334155", "start"))
            y += 21
    y += 8
    x = MARGIN
    for kind, label in LEGEND:
        fill, stroke, dashed = KINDS[kind]
        dash = ' stroke-dasharray="4 3"' if dashed else ""
        body.append(f'<rect x="{x}" y="{y}" width="20" height="14" rx="3" fill="{fill}" stroke="{stroke}"{dash}/>')
        body.append(text(x + 26, y + 12, label, 13, "#475569", "start"))
        x += 40 + len(label) * 7.0
    height = int(y + 40)

    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
           f'viewBox="0 0 {width} {height}" font-family="Segoe UI, Arial, sans-serif">'
           '<defs><marker id="a" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" '
           'orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#334155"/></marker></defs>'
           f'<rect width="{width}" height="{height}" fill="#ffffff"/>' + "".join(body) + "</svg>")
    (OUT / f"{name}.svg").write_text(svg, encoding="utf-8")
    to_png(name, width, height)
    print(name, width, height)


def browser():
    for path in (r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                 r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"):
        if Path(path).exists():
            return path
    return shutil.which("chrome") or shutil.which("msedge")


def to_png(name, width, height):
    exe = browser()
    if not exe:
        print("Không thấy Chrome/Edge, chỉ có file SVG.")
        return
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        subprocess.run([exe, "--headless", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=2",
                        f"--user-data-dir={profile}", f"--window-size={width},{height}",
                        f"--screenshot={OUT / (name + '.png')}", (OUT / f"{name}.svg").as_uri()],
                       check=True, capture_output=True, timeout=90)


draw("0_tong_quan", "Tổng quan các tính năng AI trên web", [
    row(N("io", "Đăng / sửa bài"), N("io", "Hỏi trợ lý"), N("io", "Xem, thích, lưu, nhắn, tìm"),
        N("io", "Bấm “Gợi ý giá”")),
    row(N("model", "Lập chỉ mục", "MiniLM (chữ) + CLIP (ảnh)"),
        N("rule", "Trợ lý mua sắm", "mô hình ngôn ngữ đọc câu, 4 kênh tìm, kiểm ràng buộc, danh mục mẫu máy"),
        N("rule", "Gợi ý bài", "hồ sơ sở thích giảm dần theo thời gian, đa dạng hóa"),
        N("train", "Gợi ý giá", "CatBoost hoặc trung vị")),
    row(N("store", "Chỉ mục AI", "vector và dữ liệu bài (SQLite)"),
        N("io", "Bài phù hợp", "kèm bằng chứng, cảnh báo"),
        N("io", "Khung “Gợi ý cho bạn”", "trên bảng tin"),
        N("io", "Giá và khoảng giá", "trong form đăng bài")),
], foot=[
    "Trợ lý và gợi ý bài cùng đọc chỉ mục AI. Gợi ý giá dùng mô hình riêng, không đọc chỉ mục.",
    "Trang tìm kiếm thường KHÔNG dùng AI để tìm (chỉ ghi lại câu tìm để phục vụ gợi ý).",
    "Trợ lý KHÔNG dùng lịch sử xem / lưu của người hỏi.",
], notes=False)

draw("1_lap_chi_muc", "1. Lập chỉ mục bài đăng", [
    row(N("io", "Người bán đăng hoặc sửa bài"), note="“iPhone 13 128GB màu hồng” kèm 3 ảnh"),
    row(N("store", "Lưu vào PostgreSQL", "bài hiện ngay trên sàn")),
    row(N("rule", "Chạy nền: gửi sang dịch vụ AI", "bài không còn hiển thị được thì xóa khỏi chỉ mục"),
        note="Dịch vụ AI tắt thì bài vẫn đăng được; quản trị viên lập lại chỉ mục sau"),
    row(N("model", "Chữ → MiniLM", "1 vector 384 số"), N("model", "Tối đa 4 ảnh → CLIP", "mỗi ảnh 1 vector 512 số"),
        note="Hai máy gần giống nhau thì vector gần nhau, không trùng hẳn"),
    row(N("store", "Lưu vào SQLite của dịch vụ AI", "dữ liệu bài + vector"),
        note="Vài giây sau trợ lý mới tìm thấy bài mới"),
])

draw("2_tro_ly", "2. Trợ lý mua sắm (simple RAG; đề xuất C1 nằm ở bước 6)", [
    row(N("io", "Người mua gõ câu hỏi"), note="“điện thoại màn hình đẹp dưới 10 triệu”"),
    row(N("model", "1. Hiểu câu hỏi: mô hình ngôn ngữ đọc trước", "nhận cả điều kiện của các lượt trước; mã kiểm lại từng trường"),
        N("rule", "Luật dự phòng", "khi mô hình lỗi hoặc quá giờ"),
        note="search/llm_understanding.py, search/constraints.py. Hãng phải có trong câu, số phải trong giới hạn"),
    row(N("rule", "2. Định tuyến", "chào hỏi, câu hỏi hướng dẫn, hay tìm hàng"),
        note="Hướng dẫn thì trích tài liệu (BM25 trên đoạn tài liệu), không tìm bài"),
    row(N("rule", "3. Nhu cầu thành điều kiện", "58 nhu cầu: chơi game, màn hình đẹp, pin trâu..."),
        N("rule", "Giữ đúng loại hàng", "điều kiện duy nhất loại bài ra hẳn"),
        note="search/needs.py, config/needs.json. “màn hình đẹp” thành loại màn hình OLED"),
    row(N("rule", "BM25", "khớp từ khóa"), N("model", "Vector chữ", "MiniLM"),
        N("model", "Vector ảnh", "CLIP từ câu chữ"), N("model", "Ảnh người dùng gửi", "CLIP"),
        note="4. Bốn kênh xếp hạng riêng (kênh ảnh gửi chỉ có khi người dùng gửi ảnh)"),
    row(N("rule", "5. Gộp thứ hạng (RRF)", "trọng số 1 / 1 / 0,5 / 1; hằng số 60"),
        note="search/ranking.py"),
    row(N("rule", "6. Kiểm từng điều kiện rồi cộng, trừ điểm (C1)",
          "điểm = RRF + 0,2 × số thỏa − 0,1 × số chưa rõ − 0,8 × số vi phạm"),
        N("store", "Danh mục mẫu máy", "189 mẫu; bài thiếu thông số thì lấy từ mẫu, đánh dấu nguồn"),
        note="search/constraints.py, search/catalog.py. Bài thiếu thông tin vẫn hiện, có nhãn “chưa rõ”"),
    row(N("rule", "7. Xếp hạng, lấy 10 bài", "gắn bằng chứng, nhãn điều kiện, cảnh báo thông số")),
    row(N("model", "8. Mô hình ngôn ngữ viết câu trả lời", "chỉ nhận các bài đã chọn"),
        N("rule", "Kiểm câu trả lời", "chỉ nhắc bài đang hiện, không có đường dẫn; sai thì dùng câu mẫu"),
        note="assistant/llm.py, assistant/answers.py"),
    row(N("io", "Hiện thẻ bài và câu trả lời")),
])

draw("3_canh_bao", "3. Cảnh báo thông số nghi vấn (luật, không phải mô hình AI)", [
    row(N("io", "Một bài trong kết quả của trợ lý")),
    row(N("rule", "Đọc số ghi trong tiêu đề và tên mẫu máy", "tiêu đề ghi nhiều lựa chọn thì bỏ qua phần đối chiếu này"),
        note="“Laptop 16GB/512GB”"),
    row(N("rule", "Ngoài khoảng thường gặp?", "RAM, bộ nhớ, màn hình, pin"),
        N("rule", "Khác ô đã nhập?", "tiêu đề so với ô thông số"),
        N("rule", "Giá lạ?", "quá thấp, hoặc khác giá ghi trong tiêu đề"),
        note="Tiêu đề ghi 128GB, ô bộ nhớ ghi 64GB. Hoặc máy “mới” mà pin dưới 95%"),
    row(N("io", "Hiện dòng “cần kiểm tra lại” trên thẻ bài", "không đổi thứ hạng, không ẩn bài")),
])

draw("4_goi_y_bai", "4. Gợi ý bài đăng (theo sở thích lâu dài)", [
    row(N("io", "Hành vi của người dùng", "xem, thích, lưu, nhắn người bán, tìm kiếm"),
        note="Bạn xem 3 laptop mạnh và lưu 1 chiếc"),
    row(N("rule", "Gán trọng số", "xem 1; thích 2; lưu 3; nhắn 4; dùng thêm 5 lần tìm gần nhất"),
        note="Trọng số đặt tay, chưa đo với người dùng thật"),
    row(N("rule", "Giảm dần theo thời gian", "cứ 20 sự kiện mới hơn thì trọng số giảm một nửa"),
        note="recommender.py, history_half_life = 20. Sở thích mới lấn dần sở thích cũ"),
    row(N("rule", "Hồ sơ sở thích", "tổng có trọng số của vector các bài đã quan tâm (chữ 0,5 + ảnh 0,5)"),
        note="interest.py"),
    row(N("rule", "Chấm điểm bài chưa xem",
          "độ giống hồ sơ + 0,3 × loại hàng + 0,4 × gần cấu hình, giá + 0,3 × khớp lần tìm"),
        note="Bỏ bài đã xem và bài của chính bạn"),
    row(N("rule", "Đa dạng hóa (MMR)", "bài quá giống bài đã chọn thì bị đẩy xuống; diversity = 0,7"),
        N("rule", "Mỗi mẫu máy đưa lên một bài trước", "kèm lý do gợi ý"),
        note="“Cấu hình và giá gần với món bạn đã quan tâm.”"),
    row(N("io", "Khung “Gợi ý cho bạn” trên bảng tin", "mỗi trang 10 bài: 4 bài theo thời gian, 6 bài gợi ý"),
        note="Chưa có lịch sử thì hiện bài mới nhất. Gợi ý được lưu tạm khoảng 60 giây"),
])

draw("5_goi_y_gia", "5. Gợi ý giá rao bán", [
    head("A. Huấn luyện (làm trước, không chạy trên web)"),
    row(N("io", "Tin rao thu thập được"), note="Giá RAO, không phải giá bán được"),
    row(N("rule", "Lọc rác, XÓA chữ ghi giá, tách đặc trưng", "hãng, dòng máy, CPU, RAM, ổ cứng, tình trạng…"),
        note="Phải xóa giá trong chữ, nếu không mô hình “chép đáp án”"),
    row(N("train", "Chia 70 / 15 / 15, chọn cách tốt nhất trên validation", "tập test chỉ đọc một lần"),
        note="Sai số giữa trên test: laptop 12,5%; điện thoại 12,8%; tai nghe 32,9%"),
    row(N("store", "Xuất mô hình từng ngành hàng"),
        note="Laptop và tai nghe: CatBoost. Điện thoại: trung vị máy tương tự"),
    head("B. Phục vụ trên web"),
    row(N("io", "Người bán điền form, bấm “Gợi ý giá”"), note="Laptop: hãng, CPU, RAM, ổ cứng, tình trạng"),
    row(N("rule", "Tách đặc trưng giống hệt lúc huấn luyện")),
    row(N("rule", "Đủ thông tin để đoán không?", "không nhận ra dòng máy và thiếu hãng hoặc phần lớn thông số → không đưa số"),
        note="Khi đó chỉ báo cần điền thêm thông số nào"),
    row(N("train", "CatBoost", "laptop, tai nghe"), N("train", "Trung vị máy tương tự", "điện thoại")),
    row(N("io", "Giá, khoảng giá, sai số đã đo, số tin cùng dòng, cảnh báo độ tin cậy"),
        note="Chỉ để tham khảo; người bán tự quyết giá"),
])


def rowx(*nodes, note=""):
    """A row with no arrow from the one above: these diagrams list parts, not steps."""
    return row(*nodes, note=note, link=False)


draw("7_kien_truc_he_thong", "7. Kiến trúc hệ thống TechSwap", [
    head("Người dùng"),
    rowx(N("io", "Trình duyệt: React 18, Vite", "trang Chợ, Trợ lý, Bảng tin, Hồ sơ, Nhóm, Tin nhắn, Quản trị"),
        note="HTTPS cho API; WebSocket (STOMP) cho tin nhắn và thông báo thời gian thực"),
    head("Máy chủ nghiệp vụ"),
    rowx(N("rule", "Backend Spring Boot 3.5, Java 21", "tài khoản, bài đăng, bảng tin, nhóm, nhắn tin, đánh giá, báo cáo, quản trị"),
        N("store", "PostgreSQL 16", "bảng nghiệp vụ; 14 bản di trú Flyway"),
        note="Cổng 8080 (API), cổng 8081 (giám sát). Ảnh tải lên lưu ở ổ đĩa, phục vụ qua /files"),
    head("Dịch vụ AI (gọi bằng API nội bộ có khóa X-AI-Token)"),
    rowx(N("rule", "Dịch vụ AI FastAPI", "lập chỉ mục, tìm kiếm, trợ lý, gợi ý, định giá"),
        N("store", "SQLite của dịch vụ AI", "bài, vector, sự kiện, phiên chat, tài liệu hướng dẫn"),
        N("model", "Mô hình mã hóa", "MiniLM, CLIP (chạy cục bộ)"),
        note="Cổng 8001, chỉ backend gọi được. Backend gọi với thời gian chờ ngắn; AI lỗi thì web vẫn chạy"),
    rowx(N("model", "Mô hình ngôn ngữ ngoài (DeepSeek)", "đọc câu hỏi, viết câu trả lời; giới hạn 300 lượt mỗi ngày"),
        N("io", "Mailpit", "thư xác thực OTP (môi trường thử)"),
        note="Toàn bộ chạy bằng Docker Compose: postgres, mailpit, ai-service, app"),
], notes=True)

draw("8_bao_mat", "8. Cơ chế bảo mật và các cơ chế liên quan", [
    head("Xác thực và phiên"),
    rowx(N("rule", "Mật khẩu: BCrypt (hệ số 10)"), N("rule", "JWT truy cập 15 phút", "refresh token 7 ngày, lưu mã băm SHA-256, xoay vòng; dùng lại token cũ thì thu hồi mọi phiên"),
        note="Phiên không trạng thái (stateless). Cookie refresh_token đặt Secure"),
    rowx(N("rule", "Đăng ký có OTP 6 số", "lưu HMAC-SHA256, hết hạn 5 phút, tối đa 5 lần thử, gửi lại sau 60 giây"),
        N("rule", "Khóa tài khoản", "sai mật khẩu 5 lần thì khóa 15 phút"),
        note="Chống dò mật khẩu và dò mã OTP"),
    head("Phân quyền và chống lạm dụng"),
    rowx(N("rule", "Phân quyền theo vai trò", "đường dẫn /admin chỉ cho ADMIN; người dùng chỉ sửa dữ liệu của mình"),
        N("rule", "Giới hạn tốc độ", "đăng nhập 10 lần mỗi phút; mỗi thao tác một hạn mức (chat AI 10 lần mỗi phút; đăng bài 20 lần mỗi giờ)"),
        note="Trả mã 429 kèm Retry-After. CORS chỉ cho nguồn cấu hình; CSRF tắt vì dùng token"),
    rowx(N("rule", "Quyền riêng tư hội thoại", "người khác mở cuộc trò chuyện của bạn nhận 404"),
        N("rule", "Chặn người dùng, báo cáo vi phạm", "quản trị viên xử lý, ghi nhật ký thao tác"),
        note="Nhật ký thao tác của quản trị nằm ở bảng admin_audit_logs"),
    head("Dữ liệu và tệp"),
    rowx(N("rule", "Ảnh tải lên", "chỉ JPEG, PNG, WEBP; tối đa 5 MB; kiểm tra mã nhận dạng tệp; chống ảnh bom điểm ảnh"),
        N("rule", "Mã hóa lại ảnh", "xoay theo EXIF, thu nhỏ, bỏ toàn bộ siêu dữ liệu (EXIF, GPS), không giữ tệp gốc"),
        note="Ảnh người dùng gửi cho trợ lý không được lưu"),
    rowx(N("rule", "Chặn khởi động cấu hình dev ở môi trường prod", "secret JWT, OTP, mật khẩu admin mặc định, cookie không Secure, token AI mặc định"),
        N("rule", "Dịch vụ AI chỉ nhận yêu cầu có khóa", "so sánh khóa theo thời gian không đổi (compare_digest)"),
        note="Khóa API ngoài lấy từ biến môi trường, không nằm trong mã"),
], notes=True)

draw("9_chuc_nang_he_thong", "9. Các chức năng của hệ thống", [
    head("Mạng xã hội"),
    rowx(N("io", "Tài khoản, hồ sơ", "đăng ký OTP, đăng nhập, đổi mật khẩu"), N("io", "Quan hệ", "theo dõi, bạn bè, chặn, đánh giá sao"),
        N("io", "Nhóm", "tạo, xin vào, quản lý thành viên, cấm"), N("io", "Tương tác", "bình luận, thả tim, lưu, chia sẻ")),
    head("Thương mại"),
    rowx(N("io", "Bài đăng", "đăng, sửa, xóa, ảnh, đánh dấu đã bán"), N("io", "Danh mục", "ngành hàng, hãng, dòng máy"),
        N("io", "Tin nhắn", "trò chuyện thời gian thực"), N("io", "Thông báo", "trong ứng dụng và thư")),
    head("AI (phần nghiên cứu của đề tài)"),
    rowx(N("rule", "Trợ lý mua sắm", "hỏi bằng lời thường, tìm bằng ảnh, trích dẫn tài liệu hướng dẫn"),
        N("rule", "Hệ gợi ý", "mục “Gợi ý cho bạn” trộn vào bảng tin"),
        N("train", "Gợi ý giá", "giá và khoảng giá khi đăng bài"), N("rule", "Cảnh báo tin", "pin, giá, thông số bất thường")),
    head("Quản trị"),
    rowx(N("io", "Quản trị người dùng và nhóm", "khóa, mở khóa tài khoản, khóa nhóm"), N("io", "Xử lý báo cáo", "báo cáo vi phạm: xử lý hoặc từ chối; quản lý ngành hàng, hãng, dòng máy"),
        N("io", "Tài liệu tri thức", "thêm, sửa tài liệu cho trợ lý; lập lại chỉ mục"), N("io", "Thống kê, nhật ký", "số liệu và nhật ký thao tác")),
], notes=False)
