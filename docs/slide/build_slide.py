"""Dựng bản PowerPoint báo cáo đồ án từ kịch bản docs/reports/kich_ban_thuyet_trinh_toan_du_an.md.

Chữ trên slide là bản rút gọn; lời nói của từng slide nằm trong phần ghi chú (Notes) và được lấy từ kịch bản.
Chạy:  python -X utf8 docs/slide/build_slide.py   (cần python-pptx)  ->  docs/slide/bao_cao_do_an.pptx
"""
import re
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt
from PIL import Image
from lxml import etree

ROOT = Path(__file__).resolve().parents[2]
HINH = ROOT / "docs" / "hinh"
SCRIPT = ROOT / "docs" / "reports" / "kich_ban_thuyet_trinh_toan_du_an.md"
OUT = Path(__file__).resolve().parent / "bao_cao_do_an.pptx"

NAVY, TEAL, PURPLE = RGBColor(0x0F, 0x2A, 0x43), RGBColor(0x0F, 0x76, 0x6E), RGBColor(0x6D, 0x28, 0xD9)
INK, MUTED, LIGHT, WHITE = RGBColor(0x1E, 0x29, 0x3B), RGBColor(0x64, 0x74, 0x8B), RGBColor(0xF1, 0xF5, 0xF9), RGBColor(255, 255, 255)
RED, GREEN, AMBER = RGBColor(0xB9, 0x1C, 0x1C), RGBColor(0x15, 0x80, 0x3D), RGBColor(0xB4, 0x53, 0x09)
FONT = "Calibri"
W, H = 13.333, 7.5

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(W), Inches(H)
BLANK = prs.slide_layouts[6]
section_name = [""]


def read_notes():
    """Lời nói của từng slide trong kịch bản, theo số slide."""
    text = SCRIPT.read_text(encoding="utf-8")
    notes = {}
    for block in re.split(r"^### Slide ", text, flags=re.M)[1:]:
        number = int(re.match(r"(\d+)\.", block).group(1))
        found = re.search(r"\*\*Lời nói:\*\* \*(.+?)\*\s*$", block, flags=re.M | re.S)
        extra = re.search(r"\*\*Thành thật:\*\*(.+?)(?:\n\n|\Z)", block, flags=re.S)
        said = found.group(1).strip().strip('"“”') if found else ""
        if extra:
            said += ("\n\n" if said else "") + "Thành thật:" + extra.group(1).strip()
        notes[number] = said
    return notes


NOTES = read_notes()


def box(slide, x, y, w, h, fill=None, line=None, shape=MSO_SHAPE.RECTANGLE):
    item = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        item.fill.background()
    else:
        item.fill.solid()
        item.fill.fore_color.rgb = fill
    if line is None:
        item.line.fill.background()
    else:
        item.line.color.rgb = line
        item.line.width = Pt(1)
    item.shadow.inherit = False
    return item


def text(slide, x, y, w, h, content, size=18, bold=False, color=INK, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    frame = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = frame.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    paragraph = tf.paragraphs[0]
    paragraph.alignment = align
    run = paragraph.add_run()
    run.text = content
    run.font.size, run.font.bold, run.font.name = Pt(size), bold, FONT
    run.font.color.rgb = color
    return frame


def set_bullet(paragraph, level):
    pPr = paragraph._p.get_or_add_pPr()
    indent = 0.28 if level == 0 else 0.26
    pPr.set("marL", str(int(Inches(indent * (level + 1)))))
    pPr.set("indent", str(int(-Inches(0.24))))
    for child in list(pPr):
        if child.tag in (qn("a:buNone"), qn("a:buChar"), qn("a:buAutoNum")):
            pPr.remove(child)
    bullet = etree.SubElement(pPr, qn("a:buChar"))
    bullet.set("char", "•" if level == 0 else "–")


def bullets(slide, x, y, w, h, items, size=18, gap=6):
    """items: chuỗi, hoặc (chuỗi, cấp) ; **...** đầu dòng được in đậm."""
    frame = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = frame.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.05)
    first = True
    for item in items:
        content, level = (item, 0) if isinstance(item, str) else item
        paragraph = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        set_bullet(paragraph, level)
        paragraph.space_after = Pt(gap)
        parts = re.split(r"(\*\*.+?\*\*)", content)
        for part in parts:
            if not part:
                continue
            run = paragraph.add_run()
            strong = part.startswith("**") and part.endswith("**")
            run.text = part[2:-2] if strong else part
            run.font.name = FONT
            run.font.size = Pt(size if level == 0 else size - 2)
            run.font.bold = strong
            run.font.color.rgb = NAVY if strong else INK
    return frame


def picture(slide, path, x, y, w, h):
    """Chèn ảnh vừa khung (x, y, w, h), giữ tỷ lệ, căn giữa."""
    full = HINH / path if not Path(path).is_absolute() else Path(path)
    iw, ih = Image.open(full).size
    scale = min(w / iw, h / ih)
    pw, ph = iw * scale, ih * scale
    slide.shapes.add_picture(str(full), Inches(x + (w - pw) / 2), Inches(y + (h - ph) / 2), Inches(pw), Inches(ph))


def table(slide, x, y, w, header, rows, widths=None, size=13, header_size=None, row_h=0.36, bold_first=False):
    shape = slide.shapes.add_table(len(rows) + 1, len(header), Inches(x), Inches(y), Inches(w), Inches(row_h * (len(rows) + 1)))
    grid = shape.table
    total = sum(widths) if widths else len(header)
    for index in range(len(header)):
        grid.columns[index].width = Inches(w * ((widths[index] if widths else 1) / total))
    def fill(cell, value, bold, color, background, font_size):
        cell.margin_left = cell.margin_right = Inches(0.07)
        cell.margin_top = cell.margin_bottom = Inches(0.035)
        cell.fill.solid()
        cell.fill.fore_color.rgb = background
        tf = cell.text_frame
        tf.word_wrap = True
        paragraph = tf.paragraphs[0]
        for part in re.split(r"(\*\*.+?\*\*)", str(value)):
            if not part:
                continue
            run = paragraph.add_run()
            strong = part.startswith("**") and part.endswith("**")
            run.text = part[2:-2] if strong else part
            run.font.size, run.font.name = Pt(font_size), FONT
            run.font.bold = bold or strong
            run.font.color.rgb = color
    for column, value in enumerate(header):
        fill(grid.cell(0, column), value, True, WHITE, NAVY, header_size or size)
    for r, row in enumerate(rows, start=1):
        for column, value in enumerate(row):
            fill(grid.cell(r, column), value, bold_first and column == 0, INK, LIGHT if r % 2 == 0 else WHITE, size)
    return shape


def base(title, number=None, tag=None, notes=None):
    slide = prs.slides.add_slide(BLANK)
    label = tag if tag is not None else section_name[0]
    if label:
        text(slide, 0.6, 0.28, 8, 0.3, label.upper(), size=11, bold=True, color=TEAL)
    text(slide, 0.6, 0.55, 12.1, 0.8, title, size=28, bold=True, color=NAVY, anchor=MSO_ANCHOR.MIDDLE)
    text(slide, 12.2, 7.1, 0.6, 0.3, str(len(prs.slides)), size=10, color=MUTED, align=PP_ALIGN.RIGHT)
    said = notes if notes is not None else (NOTES.get(number, "") if number else "")
    if said:
        slide.notes_slide.notes_text_frame.text = said
    return slide


def divider(title, subtitle, number=None):
    slide = prs.slides.add_slide(BLANK)
    box(slide, 0, 0, W, H, fill=NAVY)
    text(slide, 0.9, 2.7, 11.5, 1.2, title, size=44, bold=True, color=WHITE)
    text(slide, 0.9, 4.0, 11.5, 1.0, subtitle, size=22, color=RGBColor(0xCB, 0xD5, 0xE1))
    section_name[0] = title.split(".")[0] if len(title) < 40 else ""
    return slide


def callout(slide, x, y, w, h, content, color=TEAL, size=16):
    box(slide, x, y, w, h, fill=LIGHT, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    text(slide, x + 0.15, y, w - 0.3, h, content, size=size, bold=True, color=color, anchor=MSO_ANCHOR.MIDDLE)


# ------------------------------------------------------------------ 1. MỞ ĐẦU
slide = prs.slides.add_slide(BLANK)
box(slide, 0, 0, W, H, fill=NAVY)
text(slide, 0.9, 1.6, 11.5, 0.5, "BÁO CÁO ĐỒ ÁN TỐT NGHIỆP", size=16, bold=True, color=RGBColor(0x5E, 0xEA, 0xD4))
text(slide, 0.9, 2.2, 11.5, 2.6, "Nghiên cứu xây dựng nền tảng mạng xã hội thương mại cho đồ điện tử dựa trên công nghệ Multimodal RAG và hệ gợi ý",
     size=36, bold=True, color=WHITE)
text(slide, 0.9, 5.2, 11.5, 0.5, "Lê Văn Đô  ·  Báo cáo trước giảng viên hướng dẫn", size=20, color=RGBColor(0xCB, 0xD5, 0xE1))
text(slide, 0.9, 5.8, 11.5, 0.5, "TechSwap: sàn mua bán đồ điện tử cũ có AI giúp tìm, gợi ý và định giá", size=16, color=RGBColor(0x94, 0xA3, 0xB8))
slide.notes_slide.notes_text_frame.text = NOTES.get(1, "")

section_name[0] = "Mở đầu"
# 2
s = base("Phân tích tên đề tài", 2)
table(s, 0.6, 1.5, 12.1, ["Cụm từ", "Nghĩa trong đề tài này"], [
    ["Nghiên cứu xây dựng", "Vừa nghiên cứu phương pháp (có thực nghiệm đo), vừa dựng hệ thống chạy được"],
    ["Nền tảng mạng xã hội thương mại", "**Xã hội:** tài khoản, theo dõi, nhóm, bình luận, nhắn tin. **Thương mại:** đăng bán, lưu bài, đánh dấu đã bán, định giá"],
    ["Đồ điện tử", "Điện thoại, laptop, tai nghe (hàng cũ); mỗi bài có **chữ**, **bảng thông số** và **ảnh**"],
    ["Multimodal", "Xử lý nhiều loại dữ liệu cùng lúc: chữ, ảnh (và thông số dạng bảng)"],
    ["RAG", "Tìm tài liệu **trước**, đưa cho mô hình ngôn ngữ làm căn cứ, **rồi** sinh câu trả lời; dùng **simple RAG**: một lượt tìm, một lượt sinh"],
    ["Hệ gợi ý", "Chủ động đưa bài hợp **sở thích lâu dài**, không cần người dùng gõ câu hỏi"],
], widths=[2.6, 9.5], size=18, row_h=0.75, bold_first=True)
# 3
s = base("Từ tên đề tài suy ra xử lý và công nghệ", 3)
table(s, 0.5, 1.45, 12.3, ["Yêu cầu suy ra", "Công nghệ", "Module chính"], [
    ["Hiểu chữ theo nghĩa", "MiniLM đa ngữ (vector 384)", "search/encoders.py, embeddings.py"],
    ["Hiểu ảnh", "CLIP ViT-B/32 (vector 512)", "search/encoders.py, image_files.py"],
    ["Tìm theo từ khóa", "BM25", "search/retrieval.py"],
    ["Gộp nhiều bảng xếp hạng", "RRF", "search/ranking.py"],
    ["Kiểm yêu cầu người mua", "Mô hình ngôn ngữ + luật, 58 nhu cầu, danh mục mẫu máy", "llm_understanding.py, constraints.py, needs.py, catalog.py"],
    ["Sinh câu trả lời không bịa", "Mô hình ngôn ngữ (DeepSeek) + mã kiểm", "assistant/llm.py, answers.py"],
    ["Gợi ý theo sở thích lâu dài", "Hồ sơ sở thích từ vector các bài đã tương tác", "recommend/interest.py, recommender.py"],
    ["Hỗ trợ người bán", "CatBoost, luật", "listing/price.py, listing_warnings.py"],
], widths=[3.0, 5.0, 4.3], size=16, row_h=0.62, bold_first=True)
# 4
s = base("Vì sao ghép Multimodal RAG và hệ gợi ý", 4)
table(s, 0.6, 1.45, 12.1, ["", "Multimodal RAG (tìm kiếm, trợ lý)", "Hệ gợi ý"], [
    ["Kiểu", "**Kéo:** người dùng hỏi", "**Đẩy:** hệ thống chủ động"],
    ["Tín hiệu", "Câu hỏi hiện tại (nhu cầu ngắn hạn)", "Hành vi tích lũy (sở thích dài hạn)"],
    ["Cơ chế", "Vector chữ + ảnh + BM25 → RRF → kiểm điều kiện → sinh câu", "Hồ sơ vector, trọng số giảm dần → xếp theo độ giống → đa dạng hóa"],
    ["Mạnh", "Đúng ý lúc này, có bằng chứng", "Khám phá bài chưa nghĩ tới"],
    ["Yếu", "Phải biết hỏi gì", "Không biết nhu cầu tức thời"],
], widths=[1.4, 5.4, 5.3], size=18, row_h=0.7, bold_first=True)
callout(s, 0.6, 5.4, 12.1, 1.0, "Dùng chung: bộ mã hóa MiniLM và CLIP, kho vector post_vectors, bảng posts và events. Hợp nhất danh sách hai nhánh là việc làm tiếp (chưa làm).", size=16)

# ------------------------------------------------------------------ CHƯƠNG 1
divider("Chương 1. Bài toán", "Bối cảnh, phát biểu bài toán, câu hỏi nghiên cứu, phạm vi")
s = base("Bối cảnh và nhu cầu", 5)
text(s, 0.6, 1.4, 12.1, 0.8, "Chọn đồ điện tử liên quan cùng lúc đến phần cứng, mục đích dùng và trải nghiệm", size=22, bold=True, color=NAVY)
box(s, 0.6, 2.4, 5.9, 3.0, fill=LIGHT, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
text(s, 0.85, 2.55, 5.4, 0.5, "Thông số cứng (hard specs)", size=22, bold=True, color=TEAL)
bullets(s, 0.85, 3.15, 5.4, 2.2, ["RAM, bộ nhớ, CPU, pin, kết nối", "Có cấu trúc", "Có thể nhập sai hoặc thiếu đơn vị"], size=19)
box(s, 6.8, 2.4, 5.9, 3.0, fill=LIGHT, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
text(s, 7.05, 2.55, 5.4, 0.5, "Trải nghiệm (soft experiences)", size=22, bold=True, color=PURPLE)
bullets(s, 7.05, 3.15, 5.4, 2.2, ["Đánh giá, mô tả sử dụng, nhận xét", "Chủ quan", "Không thay cho thông số"], size=19)
text(s, 0.6, 5.7, 12.1, 1.2, "Chỉ so khớp từ khóa khó biểu diễn các quan hệ này. Ví dụ: \"điện thoại chơi game\" kéo theo điều kiện bộ nhớ, hãng, pin.", size=20, color=INK)
s = base("Phát biểu bài toán: tư vấn hội thoại đa phương thức", 6)
bullets(s, 0.6, 1.5, 6.9, 5.3, [
    "**Đầu vào mỗi lượt:** người dùng, câu hỏi, lịch sử hội thoại, tương tác đã có, dữ liệu sản phẩm (chữ, ảnh, thông số)",
    "**Đầu ra:** danh sách sản phẩm, tập bằng chứng, câu trả lời có viện dẫn",
    "**Ba mục tiêu đo riêng:** tìm lại mục tiêu liên quan; nâng thứ hạng gợi ý; câu trả lời có bằng chứng",
    "Thứ hạng tốt chưa chắc câu trả lời trung thực, nên đo riêng",
    "**Không huấn luyện lại** bộ mã hóa chữ, ảnh và mô hình ngôn ngữ",
], size=18)
picture(s, "bao_cao/chuong1/phat_bieu_bai_toan.png", 7.7, 1.4, 5.2, 5.4)
s = base("Hướng tiếp cận liên quan và năm thách thức", 7)
text(s, 0.6, 1.45, 5.8, 0.4, "Ba hướng liên quan", size=20, bold=True, color=TEAL)
bullets(s, 0.6, 1.95, 5.8, 4.8, [
    "**Truy hồi đa phương thức:** BM25, Sentence-BERT",
    "**RAG đa phương thức:** RAG, khung tách truy hồi - ngữ cảnh - sinh, VisRAG, M3DocRAG",
    "**Gợi ý đa phương thức:** LightGCN, VBPR, SGL, BM3",
], size=18)
text(s, 6.9, 1.45, 5.8, 0.4, "Năm thách thức", size=20, bold=True, color=TEAL)
bullets(s, 6.9, 1.95, 5.9, 4.8, [
    "Tương đồng ngữ nghĩa khác với **thỏa điều kiện**",
    "Mức tin cậy **khác nhau** giữa các nguồn",
    "Ý định tức thời **xung đột** sở thích dài hạn",
    "**Độ thưa** và giám sát hạn chế",
    "**Đánh giá vòng tròn** và rò rỉ dữ liệu",
], size=18)
s = base("Mục tiêu, câu hỏi nghiên cứu và giả thuyết", 8)
table(s, 0.5, 1.4, 12.3, ["Câu hỏi", "Giả thuyết", "Độ đo chính"], [
    ["**RQ1** Làm sao kết quả thỏa điều kiện mà không giảm khả năng tìm đúng?", "**H1 (C1):** chấm ràng buộc mềm cho tỷ lệ vị trí thỏa cao hơn BM25 và hybrid không kiểm, Recall@10 không giảm quá 0,03", "Tỷ lệ vị trí thỏa"],
    ["", "**H2 (C2):** trọng số hợp nhất theo đặc trưng câu hỏi hơn baseline mạnh nhất", "NDCG@10"],
    ["**RQ2** Chữ và ảnh giúp gì cho sản phẩm chưa có tương tác?", "**H3 (C3):** ánh xạ nội dung sang vector đồ thị hơn baseline trên sản phẩm mới, sản phẩm cũ không giảm quá 5%", "HR@10 sản phẩm mới"],
    ["", "**H4 (C5):** cổng trọng số theo ngành hơn đồ thị đa phương thức", "NDCG@10 theo ngành"],
    ["**RQ3** Tích hợp thế nào để người dùng kiểm chứng được, giữ quyền xem bài, đáp ứng nhanh?", "Trả lời bằng thiết kế, kiểm thử chức năng và đo hiệu năng", "Thời gian, kiểm thử"],
], widths=[4.3, 6.0, 2.0], size=16, row_h=0.95)
s = base("Phạm vi và đóng góp", None, notes="Phạm vi theo trao đổi với cô: bỏ máy tính bảng, thu hẹp về ba nhóm hàng. Dữ liệu Amazon Reviews 2023 và truy vấn mô phỏng, không có dữ liệu người dùng thật.")
text(s, 0.6, 1.45, 5.9, 0.4, "Phạm vi", size=20, bold=True, color=TEAL)
bullets(s, 0.6, 1.95, 5.9, 4.8, [
    "Chữ và ảnh",
    "Điện thoại, laptop, tai nghe (gán theo danh mục Amazon); **bỏ máy tính bảng** so với đề cương",
    "Dữ liệu: Amazon Reviews 2023, truy vấn mô phỏng; **không có người dùng thật**",
    "**Không làm:** thanh toán, vận chuyển, đánh giá tình trạng máy từ ảnh, video, âm thanh",
], size=21)
text(s, 6.9, 1.45, 5.9, 0.4, "Đóng góp", size=20, bold=True, color=TEAL)
bullets(s, 6.9, 1.95, 5.9, 4.8, [
    "Giao thức đánh giá **ghi trước**, so ghép cặp, hiệu chỉnh Holm",
    "Một đề xuất đạt (**C1**); các kết quả âm kèm nguyên nhân",
    "Nền tảng chạy được tích hợp các thành phần",
    "Danh mục **189 mẫu máy** và **58 nhu cầu**",
], size=21)

# ------------------------------------------------------------------ CHƯƠNG 2
divider("Chương 2. Mô hình và thực nghiệm", "Kiến trúc, truy hồi, kiểm ràng buộc, gợi ý, kết quả C1 đến C5")
section_name[0] = "Chương 2"
s = base("Kiến trúc tổng quát: offline và phục vụ", 9)
bullets(s, 0.6, 1.5, 6.4, 5.3, [
    "**Chuẩn bị trước:** mã hóa chữ (384) và ảnh (512), lập chỉ mục; (nghiên cứu) dựng đồ thị rồi học embedding",
    "**Một lượt phục vụ:** câu hỏi → ràng buộc → ba kênh truy hồi → hợp nhất, kiểm ràng buộc → bằng chứng → câu trả lời",
    "**Tách huấn luyện và suy luận:** lúc suy luận tham số cố định, truy vấn chỉ đổi ứng viên và thứ hạng",
    "Chỉ mục cập nhật khi danh mục đổi, không huấn luyện lại bộ mã hóa",
], size=18)
picture(s, "bao_cao/chuong2/kien_truc_tong_the.png", 7.2, 1.35, 5.7, 5.6)
s = base("Chuẩn bị offline: từng bước, input, output", 10)
table(s, 0.4, 1.4, 12.5, ["Bước", "Input", "Xử lý", "Output", "Ai làm"], [
    ["Dataset", "Amazon 2023; tin rao công khai; 125 bài giả lập", "Chọn 3 nhóm hàng, 4 sao trở lên, 5-core, chia theo thời gian", "Tập huấn luyện, validation, test", "Nhóm"],
    ["Build features", "Chữ, ảnh sản phẩm", "Mã hóa chữ (384) và ảnh (512)", "Tệp đặc trưng; 108.424 ảnh (Kaggle GPU)", "Nhóm chạy mô hình có sẵn"],
    ["Encoders", "encoders.json", "Ghim tên và phiên bản 3 mô hình", "Bộ mã hóa dùng chung offline và web", "**Không huấn luyện**"],
    ["Huấn luyện nghiên cứu", "Đặc trưng, tương tác", "Mô hình gợi ý, 3 seed, chọn trên validation", "Checkpoint, kết quả", "Nhóm; **không lên web**"],
    ["price_model", "Tin rao đã làm sạch", "Rút đặc trưng, xóa chữ giá, 8 cấu hình CatBoost", "Mô hình giá từng ngành", "Nhóm; **lên web**"],
], widths=[1.7, 2.7, 3.6, 2.8, 1.7], size=15, row_h=0.95)
s = base("Biểu diễn tri thức: chữ, ảnh, thông số", 11)
bullets(s, 0.6, 1.5, 6.1, 5.3, [
    "**Chữ:** tiêu đề, hãng, mô tả, thông số; chia đoạn **80 từ, chồng lấn 16** → trung bình → **vector 384** (MiniLM)",
    "**Ảnh:** ảnh thật (không phải mô tả do mô hình tạo) → CLIP ViT-B/32 → **vector 512**; bài không ảnh thì vector 0",
    "**Tìm ảnh bằng chữ:** dùng bộ mã hóa chữ của CLIP đa ngữ, cùng không gian với ảnh",
    "**Thông số:** ba tầng (nhóm, thuộc tính, giá trị); trên web thành **dòng thông số** đặt trước mô tả vì MiniLM chỉ đọc khoảng 128 từ đầu",
], size=17)
picture(s, "so_do/1_lap_chi_muc.png", 6.9, 1.9, 6.1, 3.2)
s = base("Truy hồi lai và hợp nhất thứ hạng (RRF)", 12)
bullets(s, 0.6, 1.5, 12.1, 3.4, [
    "**Kênh từ khóa:** BM25 (k1 = 1,2; b = 0,75)",
    "**Kênh vector chữ:** MiniLM; **kênh vector ảnh:** CLIP từ câu chữ; **ảnh người dùng gửi:** CLIP",
    "Mỗi kênh cho một bảng xếp hạng riêng; **RRF** gộp lại, không cần đưa điểm về cùng thang",
    "Trọng số trên web: BM25 1, chữ 1, ảnh từ chữ 0,5, ảnh gửi 1",
], size=21)
callout(s, 0.6, 5.0, 12.1, 1.2, "điểm(i) = Σ trọng số kênh / (60 + hạng kênh(i))", size=26, color=NAVY)
s = base("Hiểu truy vấn, kiểm ràng buộc và đề xuất C1", 13)
bullets(s, 0.6, 1.5, 12.1, 3.6, [
    "**Hiểu truy vấn:** câu hỏi thành ý định, ràng buộc cứng (hãng, dung lượng, loại), nhu cầu mềm, câu truy vấn viết lại; trạng thái cập nhật khi đổi hãng, thay dung lượng, tìm lại",
    "**Ba trạng thái** mỗi cặp (ràng buộc, sản phẩm): **thỏa**, **vi phạm**, **chưa rõ**; thiếu trường thì chưa rõ, không coi là thỏa",
    "Trạng thái \"thỏa\" chỉ xác nhận nhất quán với nguồn dữ liệu, **không** xác lập sự thật độc lập về thiết bị",
], size=18)
callout(s, 0.6, 5.2, 12.1, 1.2, "C1:  điểm = RRF/RRFmax + 0,2 × (thỏa) − 0,1 × (chưa rõ) − 0,8 × (vi phạm)", size=22, color=NAVY)
text(s, 0.6, 6.5, 12.1, 0.5, "Bài thiếu thông tin không bị loại mà bị xếp thấp hơn; không đủ bằng chứng thì nói rõ giới hạn thay vì bịa.", size=15, color=MUTED)
s = base("Luồng của trợ lý (simple RAG) từ câu hỏi đến câu trả lời", None, notes="Tám bước: hiểu câu hỏi, định tuyến, nhu cầu thành điều kiện, bốn kênh, RRF, kiểm điều kiện C1 có danh mục mẫu máy, xếp hạng lấy 10 bài, mô hình viết câu trả lời rồi mã kiểm lại. Một lượt tìm, một lượt sinh, không vòng lặp tự quyết.")
picture(s, "so_do/2_tro_ly.png", 0.4, 1.2, 7.4, 5.9)
bullets(s, 8.0, 1.5, 5.0, 5.4, [
    "**1** Mô hình đọc câu, mã kiểm lại (luật dự phòng)",
    "**2** Định tuyến: chào hỏi, hướng dẫn, tìm hàng",
    "**3** Nhu cầu thành điều kiện; giữ đúng loại hàng",
    "**4** Bốn kênh xếp hạng riêng",
    "**5** RRF gộp thứ hạng",
    "**6** Kiểm điều kiện (C1) + danh mục mẫu máy",
    "**7** Xếp hạng, lấy 10 bài kèm bằng chứng",
    "**8** Mô hình viết câu trả lời, mã kiểm lại",
], size=17, gap=8)
s = base("Sinh câu trả lời có viện dẫn", 14)
bullets(s, 0.6, 1.5, 12.1, 5.2, [
    "**Đầu vào bộ sinh:** câu hỏi, lịch sử liên quan, đoạn metadata, thông số có trạng thái xác minh, ảnh chọn",
    "**Luồng:** lập ngữ cảnh → mô hình sinh → lưu câu gốc → chuẩn hóa trích dẫn → kiểm mã nguồn",
    "Kiểm citation chỉ xác nhận mã thuộc nguồn được phép; hỗ trợ ngữ nghĩa đánh giá riêng",
    "**Thí nghiệm sinh (nghiên cứu):** Gemini 2.5 Flash, temperature 0, giới hạn 1.024 token",
    "**Trên web:** DeepSeek; chỉ nhắc bài đang hiển thị, không có đường dẫn; không đạt thì **câu mẫu** và cảnh báo",
], size=22, gap=12)
s = base("Hệ gợi ý nghiên cứu và Co-Guiding (đã thử, không đưa lên web)", 15, tag="Chương 2 · nghiên cứu")
bullets(s, 0.6, 1.5, 12.1, 5.3, [
    "**Đồ thị dị thể:** nút là người dùng, sản phẩm, chữ, ảnh, giá trị, thuộc tính, nhóm thông số; chỉ cạnh người dùng - sản phẩm huấn luyện mang giám sát",
    "**Lan truyền kiểu LightGCN**, điểm là tích vô hướng, huấn luyện BPR, kèm học tương phản (GCL)",
    "**Co-Guiding hai chiều:** RAG → RecSys thưởng ứng viên theo bằng chứng (0,03); RecSys → RAG đưa tối đa 40 sản phẩm gợi ý vào ứng viên (η = 0,2)",
    "**Baseline:** Popularity, LightGCN, VBPR, BM3",
    "**Quyết định:** bỏ khỏi web vì sàn đồ cũ mỗi món bán một lần và đo không hơn rõ ràng; web dùng hồ sơ nội dung",
], size=21, gap=10)
s = base("Dữ liệu và thiết lập thực nghiệm", 16)
table(s, 0.6, 1.4, 7.2, ["Nhóm", "Sản phẩm", "Có 4 sao+", "Lượt tích cực", "Người dùng"], [
    ["Điện thoại", "7.609", "1.177", "18.987", "15.585"],
    ["Laptop", "32.945", "5.739", "90.526", "79.997"],
    ["Tai nghe", "56.048", "16.475", "632.779", "440.833"],
], widths=[1.6, 1.4, 1.4, 1.6, 1.4], size=16, row_h=0.55, bold_first=True)
bullets(s, 0.6, 3.4, 7.2, 3.6, [
    "Nguồn: Amazon Reviews 2023; hội thoại mô phỏng (SWAP/UNIBA); VOGUE ngoài miền; Baby_Products, MIND-small",
    "Ba nhóm gán theo đường dẫn danh mục, không theo tiêu đề",
    "Chia leave-last-out theo người dùng; loại trùng; 380 người dùng nguồn hội thoại bị loại khỏi tương tác bổ sung",
], size=17, gap=6)
bullets(s, 8.1, 1.4, 4.8, 5.5, [
    "**Huấn luyện:** 3 seed (42, 43, 44), 100 epoch, chiều 16",
    "**Độ đo:** Precision, Recall, MRR, NDCG@10, HR@10, bao phủ",
    "**Người chấm là mô hình ngôn ngữ**; cần hai người chấm đối chiếu 100 câu (chưa xong)",
], size=18, gap=10)
s = base("Quy tắc thực nghiệm: ghi trước, test một lần", None, notes="Điểm quan trọng nhất về phương pháp là giao thức ghi trước: giả thuyết, baseline, độ đo và tiêu chí thành công được ghi thành tệp trước khi chạy, test chỉ chấm một lần.")
bullets(s, 0.6, 1.5, 12.1, 5.3, [
    "Tập dữ liệu, độ đo chính, baseline, lưới tham số và tiêu chí thành công **ghi thành tệp trước khi chạy**",
    "Tham số **chỉ chọn trên validation**; test chấm **một lần**",
    "Chênh lệch **ghép cặp** theo đơn vị quan sát; bootstrap 95% (10.000 lần); kiểm định hoán vị (100.000 lần); hiệu chỉnh **Holm**",
    "Mô hình tinh chỉnh với **cùng ngân sách**, vì nhiều tiến bộ công bố thua phương pháp đơn giản được tinh chỉnh tốt",
    "**Một đề xuất không đạt vẫn được báo cáo**",
    "Nhãn do mô hình ngôn ngữ chấm được ghi rõ; cần người chấm đối chiếu",
], size=22, gap=10)
s = base("Kết quả truy hồi trên Electronics (76 truy vấn, 38 người dùng)", 17)
table(s, 0.6, 1.4, 12.1, ["Phương pháp", "P@10", "R@10", "NDCG@10", "MRR@10", "Coverage@10"], [
    ["BM25", "0,0276", "0,2763", "0,2401", "0,2289", "0,0697"],
    ["Dense text (MiniLM)", "0,0276", "0,2763", "0,1776", "0,1474", "0,0841"],
    ["Dense CLIP", "0,0132", "0,1316", "0,0675", "0,0483", "0,1025"],
    ["**Hybrid**", "0,0355", "0,3553", "0,2659", "0,2367", "0,0899"],
], widths=[3.2, 1.7, 1.7, 1.9, 1.8, 2.0], size=18, row_h=0.58, bold_first=False)
bullets(s, 0.6, 4.2, 12.1, 2.8, [
    "Hybrid hơn BM25 về số quan sát, nhưng NDCG@10 chênh +0,0257, khoảng 95% **[−0,0325; 0,0928] chứa 0**: **chưa xác nhận ưu thế** (chỉ 38 người)",
    "**VOGUE (ngoài miền)** Recall@10: BM25 0,3667; chữ 0,4333; CLIP 0,4528; hybrid 0,4556",
    "Visual tags thô (màu, độ sáng) **không đổi** kết quả so với BM25",
], size=19, gap=8)
s = base("C1: tỷ lệ vị trí top-10 thỏa mọi yêu cầu", 18)
picture(s, "c1_ty_le_thoa.png", 0.5, 1.4, 7.4, 5.4)
bullets(s, 8.1, 1.5, 4.8, 5.4, [
    "8.856 sản phẩm Amazon; **780 câu test** do mô hình viết; chỉ số chính trên 200 câu",
    "a = 0,2; b = 0,1; c = 0,8 chọn trên validation",
    "**C1 − BM25 = +0,124** [0,098; 0,151], p < 0,001",
    "**C1 − hybrid = +0,117** [0,091; 0,144], p < 0,001",
    "C1 − lọc cứng chặt = −0,004 [−0,013; 0,004], p = 0,41",
], size=16, gap=8)
s = base("C1: kết quả đầy đủ và kết luận được phép nói", None, notes="C1 đạt tiêu chí đặt trước. Theo giao thức, em không được nói C1 hơn baseline mạnh nhất (lọc cứng chặt). Giá trị của C1 là không bỏ trống vị trí nào.")
table(s, 0.5, 1.4, 12.3, ["Hệ", "Thỏa mọi yêu cầu", "Vi phạm", "Bỏ trống", "Recall@10", "NDCG@10"], [
    ["BM25", "0,403", "0,492", "0,000", "0,177", "0,112"],
    ["Hybrid không kiểm", "0,410", "0,481", "0,000", "0,187", "0,112"],
    ["Lọc cứng, bỏ bài vi phạm", "0,483", "0,345", "0,037", "0,218", "0,136"],
    ["Lọc cứng, bỏ cả bài chưa rõ", "**0,530**", "0,290", "0,086", "**0,236**", "**0,154**"],
    ["**C1**", "0,526", "0,356", "0,000", "0,235", "0,153"],
], widths=[3.6, 2.2, 1.6, 1.6, 1.7, 1.6], size=17, row_h=0.52)
callout(s, 0.5, 4.7, 12.3, 0.8, "C1 đạt tiêu chí đặt trước: hơn BM25 và hybrid, không làm giảm Recall (+0,047, đạt)", size=20, color=GREEN)
bullets(s, 0.5, 5.7, 12.3, 1.5, [
    "**Không** chứng minh hơn lọc cứng chặt; nhưng C1 luôn trả đủ 10 vị trí, bộ lọc kia bỏ trống 8,6%",
    "**Hạn chế:** câu hỏi tổng hợp tiếng Anh; một mô hình ngôn ngữ chấm; chưa có nhãn người; ba hệ số ở mép lưới",
], size=16, gap=4)
s = base("C1 theo ngành, loại câu hỏi và bỏ từng thành phần", None, notes="Câu hỏi theo nhu cầu được lợi ít nhất (0,360). Thay bộ tách ràng buộc bằng yêu cầu đúng của bộ sinh truy vấn được 0,156, nên bộ tách không phải điểm nghẽn chính.")
picture(s, "bao_cao/thuc_nghiem/c1_loai_cau.png", 0.5, 1.4, 7.4, 3.8)
bullets(s, 8.1, 1.5, 4.8, 5.3, [
    "**Theo ngành:** điện thoại 0,384; laptop 0,609; tai nghe 0,588",
    "**Theo loại câu:** thông số 0,571; ngoại hình 0,584; thương hiệu 0,590; **nhu cầu 0,360** (lợi ít nhất)",
    "**Bỏ từng thành phần (NDCG@10):** đầy đủ 0,153; bỏ a 0,148; bỏ b 0,151; bỏ c 0,146; không kiểm 0,112",
    "Bộ tách ràng buộc **không phải điểm nghẽn** (0,156 khi dùng yêu cầu đúng)",
], size=15, gap=8)
s = base("C2: hợp nhất thích ứng không đạt; từng kênh đứng riêng", 19)
picture(s, "c2_tung_kenh.png", 0.5, 1.4, 6.4, 4.2)
bullets(s, 7.1, 1.5, 5.8, 5.4, [
    "Bộ chọn trọng số học được **0,108** NDCG@10 validation, thấp hơn trọng số cố định **0,123** → dùng trọng số cố định; **C2 không đạt**",
    "Trọng số cố định tốt nhất: BM25 : chữ : ảnh = **2 : 0 : 0,25**",
    "Nhạy với k0: 10, 30, 60, 100 cho 0,119; 0,121; 0,123; 0,117",
    "**Cần nói thẳng:** web dùng 1 : 1 : 0,5 : 1 do nhóm đặt cho bài tiếng Việt, khác tập Amazon tiếng Anh; chưa đo riêng",
], size=15, gap=8)
s = base("Truy vấn tiếng Việt: điểm thấp hơn nhiều", None, notes="780 câu test được mô hình viết lại bằng tiếng Việt, báo cáo phụ, không dùng để chọn gì. Danh mục viết bằng tiếng Anh, bộ tách ràng buộc cũng viết cho tiếng Anh.")
picture(s, "tieng_viet_so_voi_tieng_anh.png", 0.5, 1.4, 7.0, 4.8)
bullets(s, 7.7, 1.5, 5.2, 5.0, [
    "780 câu test viết lại bằng tiếng Việt (báo cáo phụ)",
    "Recall@10 của C1: **0,235 (Anh) → 0,138 (Việt)**",
    "NDCG@10 của C1: 0,153 → 0,088",
    "Nguyên nhân: danh mục tiếng Anh; bộ tách và bộ kiểm viết cho tiếng Anh",
], size=17, gap=10)
s = base("Kết quả gợi ý trên Electronics (3 seed, trung bình)", 20)
table(s, 0.6, 1.4, 6.3, ["Mô hình", "HR@10", "NDCG@10"], [
    ["Popularity", "0,0466", "0,0205"], ["LightGCN", "0,0540", "0,0235"], ["VBPR", "0,0355", "0,0169"],
    ["BM3", "0,0468", "0,0198"], ["Đồ thị chỉ chữ", "0,0561", "0,0246"], ["Đồ thị đa phương thức", "0,0538", "0,0233"],
    ["Đa phương thức + GCL", "0,0466", "0,0248"],
], widths=[3.2, 1.5, 1.6], size=14, row_h=0.42)
bullets(s, 7.2, 1.4, 5.7, 5.5, [
    "Thêm ảnh: HR@10 −0,0023 [−0,0057; 0,0011]; thêm GCL: −0,0072 [−0,0159; 0,0008]: khoảng chứa 0, **chưa xác nhận cải thiện**",
    "VBPR kém LightGCN 0,0185",
    "**Tập điện thoại:** Popularity 0,184; LightGCN 0,116; VBPR 0,230; BM3 0,254; đồ thị + GCL 0,158: thứ hạng khác hẳn Electronics",
    "Lợi ích **phụ thuộc cấu trúc từng ngành**, không chuyển ngành này sang ngành khác",
], size=15, gap=8)
s = base("C3: gợi ý sản phẩm chưa có tương tác (không đạt)", None, notes="C3 hơn phương pháp phổ biến, vốn bằng 0 với sản phẩm mới theo cấu trúc, nhưng chưa hơn hồ sơ nội dung, nên theo tiêu chí ghi trước C3 không đạt.")
picture(s, "bao_cao/thuc_nghiem/c3_hr.png", 0.5, 1.4, 7.4, 4.3)
bullets(s, 8.1, 1.5, 4.8, 5.4, [
    "11.916 người dùng, 108.438 sản phẩm, 200.596 tương tác huấn luyện, 5 seed",
    "HR@10 trên sản phẩm mới: **0,27%**",
    "C3 − phổ biến = **+0,27** [0,17; 0,39], p < 0,001",
    "C3 − hồ sơ nội dung = **+0,08** [−0,09; 0,25], p = 1,00",
    "NDCG@10 sản phẩm cũ giảm −4,9%: chưa chứng minh không kém hơn 5%",
], size=15, gap=8)
s = base("C5, làm thưa và độ thưa của dữ liệu", 21)
picture(s, "bao_cao/thuc_nghiem/c5_chenh_lech.png", 0.4, 1.4, 6.2, 3.1)
picture(s, "bao_cao/thuc_nghiem/do_thua.png", 6.8, 1.4, 6.2, 3.1)
table(s, 0.5, 4.7, 5.2, ["Giữ tương tác mục tiêu", "GCL − MM (HR@10)", "Khoảng 95%"], [
    ["25%", "**+0,0061**", "[+0,0025; +0,0100]"], ["50%", "+0,0029", "[−0,0028; +0,0083]"], ["75%", "−0,0078", "[−0,0157; −0,0007]"],
], widths=[1.8, 1.9, 2.1], size=13, row_h=0.4)
bullets(s, 6.0, 4.6, 7.0, 2.6, [
    "**C5 không đạt:** không ngành nào hơn baseline có ý nghĩa",
    "GCL **chỉ giúp khi dữ liệu thưa**, còn có hại khi dữ liệu đủ",
    "Mỗi sản phẩm trung bình **2 lượt**; 67.378 / 99.900 sản phẩm chỉ có 1 lượt; test điện thoại 185, laptop 126 người",
], size=14, gap=4)
s = base("Co-Guiding và nghiên cứu triệt tiêu", 22)
bullets(s, 0.6, 1.5, 12.1, 5.4, [
    "**Lúc suy luận (không kiểm ràng buộc):** RAG → RecSys nâng HR@10 danh sách gợi ý theo truy vấn từ 0 lên **0,289**; RecSys → RAG làm NDCG@10 truy hồi **giảm** 0,266 → 0,250",
    "Bật kiểm ràng buộc: Recall@10 giảm 0,355 → 0,276 (đánh đổi giữa kiểm soát và giữ đủ mục tiêu)",
    "**Lúc huấn luyện kết hợp:** ba cấu hình đầu **học thuộc** tập huấn luyện (HR@10 test gần 0); biến thể giữ nền chưa vượt văn bản cố định (0,193 - 0,254 so với 0,276)",
    "Chưa có bằng chứng tối ưu đồng thời truy hồi và gợi ý",
    "**Cảnh báo vòng tròn:** pilot theo luật HR@10 ≈ 0,8728 nhưng 294/304 câu đánh giá trùng văn bản huấn luyện, **không dùng** để kết luận",
], size=18)
s = base("Hiểu truy vấn và xếp hạng lại trên điện thoại; độ trễ nghiên cứu", 23)
bullets(s, 0.6, 1.5, 6.0, 5.4, [
    "**P@10 điện thoại:** BM25 0,428; hybrid 0,569; viết lại + kiểm ràng buộc **0,928**",
    "**Cảnh báo:** nhãn và bộ kiểm cùng nguồn metadata, nên chủ yếu đo **tính nhất quán**; một số chỉnh sửa làm sau khi xem test → kết quả phát triển, không phải xác nhận độc lập",
    "Kiểm tra trạng thái hội thoại: đổi hãng, đổi dung lượng, phủ định, đặt lại, tham chiếu danh sách",
], size=16, gap=8)
text(s, 7.0, 1.5, 5.8, 0.4, "Độ trễ từng pha (CPU 2 luồng, trung vị)", size=18, bold=True, color=TEAL)
table(s, 7.0, 2.1, 5.8, ["Pha", "Thời gian"], [
    ["Tìm kiếm (vector truy vấn có sẵn)", "41,4 ms"], ["Mã hóa chữ", "33,8 ms"], ["Mã hóa ảnh", "54,8 ms"], ["Xếp hạng có nền", "2,9 ms"],
], widths=[4.0, 1.8], size=15, row_h=0.5)
text(s, 7.0, 4.8, 5.8, 1.0, "Các pha đo riêng, không cộng thành thời gian đầu - cuối.", size=14, color=MUTED)
s = base("Ví dụ xuyên suốt (1): thứ hạng ở ba kênh", 25)
text(s, 0.6, 1.3, 12.1, 0.6, "Truy vấn \"điện thoại màu tím dưới 20 triệu\": ngành = điện thoại (giữ 53 bài); màu = tím; giá ≤ 20.000.000 đ", size=17, bold=True, color=NAVY)
table(s, 0.5, 2.0, 12.3, ["Bài", "BM25: hạng (điểm)", "Chữ: hạng (cosine)", "Ảnh: hạng (cosine)", "RRF", "RRF/max"], [
    ["#81 iPhone 14 tím", "6 (1,930)", "4 (0,482)", "5 (0,262)", "0,038469", "0,9386"],
    ["#92 iPhone 14 tím", "3 (2,153)", "16 (0,432)", "1 (0,266)", "0,037228", "0,9084"],
    ["#91 iPhone 14 tím", "2 (2,181)", "19 (0,425)", "2 (0,264)", "0,036852", "0,8992"],
    ["#206 TCL 20 SE", "1 (3,794)", "1 (0,585)", "40 (0,237)", "0,037787", "0,9220"],
    ["#80 iPhone 14 xanh", "24 (0,020)", "7 (0,466)", "13 (0,253)", "0,033679", "0,8218"],
], widths=[2.8, 2.2, 2.2, 2.2, 1.6, 1.3], size=15, row_h=0.5)
text(s, 0.6, 5.3, 12.1, 1.5, "Ví dụ #81:  1/(60+6) + 1/(60+4) + 0,5/(60+5) = 0,038469.   RRF lớn nhất = 2,5/61 = 0,040984.   Tham số: k0 = 60; trọng số 1; 1; 0,5; a = 0,2; b = 0,1; c = 0,8.",
     size=16, color=INK)
s = base("Ví dụ xuyên suốt (2): kiểm ràng buộc và điểm cuối", None, notes=NOTES.get(25, ""))
table(s, 0.5, 1.4, 12.3, ["Bài", "Ngành", "Màu tím", "Giá", "Điểm cuối", "Hạng"], [
    ["#81", "thỏa", "thỏa", "thỏa", "0,9386 + 3×0,2 = 1,5386", "1"],
    ["#92", "thỏa", "thỏa", "thỏa", "0,9084 + 3×0,2 = 1,5084", "2"],
    ["#91", "thỏa", "thỏa", "thỏa", "0,8992 + 3×0,2 = 1,4992", "3"],
    ["#206", "thỏa", "**chưa rõ** (không ghi màu)", "thỏa", "0,9220 + 2×0,2 − 0,1 = 1,2220", "6"],
    ["#80", "thỏa", "**vi phạm** (máy xanh)", "thỏa", "0,8218 + 2×0,2 − 0,8 = 0,4218", "29"],
], widths=[1.0, 1.2, 3.3, 1.0, 4.6, 1.2], size=15, row_h=0.5)
bullets(s, 0.6, 4.3, 12.1, 2.6, [
    "Trong 53 bài: **5** thỏa mọi điều kiện, **23** còn điều chưa rõ, **25** vi phạm",
    "**#206** đứng đầu hai kênh nhưng xuống hạng 6 vì không xác nhận được màu",
    "**#80** sai màu xuống hạng 29 **mà không bị loại**: khác với lọc cứng, bài thiếu dữ liệu vẫn được thấy kèm nhãn",
    "Chạy lại ví dụ này trên Kaggle: notebook mục D5 và D6",
], size=17, gap=6)
s = base("Tham số: chọn bằng dữ liệu hay đặt trước", 26)
table(s, 0.4, 1.4, 12.5, ["Tham số", "Giá trị", "Cách chọn", "Độ nhạy đã đo"], [
    ["k0 của RRF", "60", "Theo tài liệu", "k0 = 10, 30, 60, 100: NDCG@10 0,119; 0,121; 0,123; 0,117"],
    ["Trọng số kênh (2.6)", "1; 1; 0,5", "Đặt trước", "Chưa đo"],
    ["Trọng số kênh (2.7)", "2; 0; 0,25", "Validation, lưới {0; 0,25; 0,5; 1; 2}", "Recall từng kênh"],
    ["k1, b của BM25 (2.7)", "1,5; 0,9", "Validation, 20 cấu hình", "Chưa trình bày"],
    ["a, b, c của C1", "0,2; 0,1; 0,8", "Validation", "Triệt tiêu ở 2.7.2; **cả ba ở mép lưới**"],
    ["η (prior gợi ý vào truy hồi)", "0,2", "Đặt trước", "Chưa đo"],
    ["Nhiệt độ GCL, dropout, λ", "0,2; 0,2; 0,05", "Đặt trước", "Chưa đo"],
], widths=[3.2, 1.6, 3.6, 4.1], size=14, row_h=0.55)
text(s, 0.6, 5.9, 12.1, 0.8, "Những tham số ghi \"chưa đo\" là hạn chế: không kết luận được chúng có phải giá trị tốt.", size=16, color=AMBER, bold=True)
s = base("Tổng hợp C1 đến C5 và quyết định giữ, bỏ", 27)
table(s, 0.6, 1.4, 12.1, ["Đề xuất", "Kết quả theo tiêu chí đặt trước", "Trên web"], [
    ["**C1** chấm ràng buộc mềm", "**Đạt** so với BM25 và hybrid; không hơn lọc cứng chặt", "**Có**"],
    ["**C2** hợp nhất thích ứng", "**Không đạt**", "Không (dùng trọng số cố định)"],
    ["**C3** sản phẩm mới", "**Không đạt** (hơn phổ biến, chưa hơn hồ sơ nội dung)", "Không"],
    ["**C5** cổng theo ngành", "**Không đạt**", "Không"],
], widths=[3.2, 6.0, 2.9], size=16, row_h=0.6)
callout(s, 0.6, 4.3, 12.1, 0.9, "Yêu cầu \"ít nhất hai đề xuất vượt baseline mạnh nhất\" chưa đáp ứng", size=19, color=RED)
bullets(s, 0.6, 5.4, 12.1, 1.6, [
    "Nguyên nhân: dữ liệu thưa, test nhỏ, mô hình học chỉ ngang phổ biến; **không chỉnh tham số trên test** để làm đẹp số",
    "**Quyết định:** C1 lên web; mô hình đồ thị bỏ khỏi web; web dùng hồ sơ nội dung",
], size=16, gap=4)

# ------------------------------------------------------------------ CHƯƠNG 3
divider("Chương 3. Hệ thống web", "Yêu cầu, kiến trúc, tích hợp, bảo mật, kiểm thử, demo")
section_name[0] = "Chương 3"
s = base("Chức năng của hệ thống", 28)
picture(s, "so_do/9_chuc_nang_he_thong.png", 0.5, 1.3, 7.3, 5.6)
bullets(s, 8.0, 1.5, 5.0, 5.4, [
    "**Mạng xã hội:** đăng ký OTP, theo dõi, nhóm, bình luận, thả tim, lưu",
    "**Thương mại:** đăng bài, ảnh, đánh dấu đã bán, nhắn tin thời gian thực",
    "**AI:** trợ lý, \"Gợi ý cho bạn\", gợi ý giá, cảnh báo tin",
    "**Quản trị:** khóa người dùng, báo cáo, danh mục, tài liệu tri thức, nhật ký",
], size=17, gap=10)
s = base("Ca sử dụng", None, notes="Ca sử dụng tổng quát và ca sử dụng của trợ lý. Phân tích tĩnh (lớp phân tích) và phân tích động (tuần tự hỏi trợ lý) có trong quyển báo cáo.")
picture(s, "bao_cao/chuong3/uc_tong_quat.png", 0.6, 1.3, 5.2, 5.7)
picture(s, "bao_cao/chuong3/uc_tro_ly.png", 6.2, 1.3, 6.7, 5.0)
text(s, 0.6, 6.95, 5.2, 0.4, "Ca sử dụng tổng quát", size=13, color=MUTED)
text(s, 6.2, 6.4, 6.7, 0.4, "Ca sử dụng của trợ lý", size=13, color=MUTED)
s = base("Phân tích động: tuần tự hỏi trợ lý", None, notes="Sơ đồ tuần tự của luồng hỏi trợ lý ở pha phân tích.")
picture(s, "bao_cao/chuong3/tt_hoi_tro_ly_phan_tich.png", 0.4, 1.3, 12.5, 5.7)
s = base("Kiến trúc hệ thống và công nghệ", 29)
picture(s, "so_do/7_kien_truc_he_thong.png", 0.4, 1.3, 8.0, 4.0)
bullets(s, 8.6, 1.4, 4.4, 5.5, [
    "**Frontend:** React 18, Vite",
    "**Backend:** Spring Boot 3.5, Java 21, PostgreSQL 16, Flyway (14 bản di trú)",
    "**Dịch vụ AI:** FastAPI + SQLite + mô hình cục bộ; gọi DeepSeek",
    "Gọi nội bộ có khóa **X-AI-Token**; AI lỗi thì web vẫn chạy",
    "**Docker Compose:** postgres, mailpit, ai-service, app",
], size=15, gap=6)
text(s, 0.6, 5.5, 8.0, 1.2, "API nội bộ của dịch vụ AI: /v1/documents/retain, /v1/events, /v1/searches, /v1/search, /v1/recommendations, /v1/price-estimate, /v1/chat, /health", size=13, color=MUTED)
s = base("Cấu trúc dự án", None, notes="Dự án có ba phần: web (frontend, backend, dịch vụ AI), mã nghiên cứu rag/ và mã định giá pricing/. Phần AI trên web dùng lại kết quả nghiên cứu: cùng bộ mã hóa, cùng công thức C1.")
table(s, 0.5, 1.4, 12.3, ["Thư mục", "Nội dung"], [
    ["webapp/frontend", "React 18 + Vite; trang Feed, Search, AiAssistant, PostForm, Messages, Groups, Admin"],
    ["webapp/backend", "Spring Boot: auth, user, social, group, post, feed, comment, messaging, notification, rating, report, ai, admin, catalog, upload, common"],
    ["webapp/ai-service", "search/, assistant/, recommend/, listing/, config/, main.py, store.py, settings.py"],
    ["rag/, pricing/", "Mã nghiên cứu (rag/src/phone_assistant) và mã định giá (pricing/src/phone_pricing)"],
    ["docs/", "Báo cáo, hình (docs/hinh), notebook Kaggle (docs/kaggle_demo), slide (docs/slide)"],
], widths=[2.8, 9.5], size=15, row_h=0.7, bold_first=True)
s = base("Pipeline duy nhất của hệ thống", 30)
picture(s, "so_do/6_pipeline_tong_the.png", 0.2, 1.05, 12.9, 6.35)
s = base("Cơ sở dữ liệu nội bộ của dịch vụ AI (SQLite)", 31)
table(s, 0.5, 1.4, 12.3, ["Dạng dữ liệu", "Bảng", "Dùng cho"], [
    ["Bản ghi bài đăng (JSON, thông số)", "posts", "Kiểm điều kiện, trả lời"],
    ["**Vector** chữ 384, vector ảnh 512", "post_vectors", "Kênh vector, gợi ý"],
    ["Phiên bản lập chỉ mục", "post_index_versions", "Biết bài nào cần lập lại"],
    ["Văn bản (chỉ mục BM25)", "documents, document_passages", "Tài liệu hướng dẫn"],
    ["Chuỗi sự kiện", "events, searches", "Hồ sơ sở thích"],
    ["Điều kiện theo phiên chat", "sessions", "Nhớ điều kiện"],
    ["Hạn mức gọi mô hình", "llm_daily_requests", "300 lượt mỗi ngày"],
], widths=[4.5, 4.0, 3.8], size=16, row_h=0.55)
text(s, 0.6, 6.0, 12.1, 0.8, "Nghiệp vụ nằm ở PostgreSQL (xem sơ đồ kế tiếp). Phần đồ thị đã thảo luận với cô và bỏ.", size=15, color=MUTED)
s = base("Cơ sở dữ liệu nghiệp vụ (PostgreSQL)", None, notes="Sơ đồ rút gọn các bảng chính: users, posts, post_images, categories, brands, product_models, groups, comments, saved_posts, post_reactions, post_sales, knowledge_documents, ai_conversations, ai_turns.")
picture(s, "bao_cao/chuong3/csdl.png", 0.6, 1.3, 12.1, 5.6)
s = base("Nhiều mô hình, đầu ra khác nhau, gộp ở đâu", 32)
table(s, 0.3, 1.4, 12.7, ["Mô hình", "Dữ liệu vào", "Đầu ra", "Gộp ở"], [
    ["MiniLM paraphrase-multilingual-L12-v2", "Chữ của bài, câu hỏi", "Vector 384", "Bảng \"vector chữ\""],
    ["CLIP clip-ViT-B-32", "Ảnh bài (tối đa 4), ảnh người dùng gửi", "Vector 512", "Bảng \"ảnh người dùng\""],
    ["CLIP đa ngữ", "Câu hỏi chữ", "Vector 512 (cùng không gian ảnh)", "Bảng \"vector ảnh\""],
    ["BM25 (tự cài)", "Chữ + dòng thông số", "Điểm từ khóa", "Bảng \"BM25\""],
    ["DeepSeek (hiểu câu)", "Câu hỏi + điều kiện trước", "JSON: ngành, hãng, giá, nhu cầu, ý định", "Bước hiểu câu hỏi"],
    ["DeepSeek (viết câu)", "Kết quả đã xếp", "Câu trả lời", "Bước tạo câu trả lời"],
    ["CatBoost (mỗi ngành một mô hình)", "Đặc trưng tin đăng", "Giá, khoảng giá", "Form đăng bài"],
], widths=[3.6, 3.4, 3.4, 2.3], size=14, row_h=0.6)
s = base("Tích hợp (1): đồng bộ bài đăng sang dịch vụ AI", 33)
picture(s, "bao_cao/chuong3/tt_dong_bo_chi_muc.png", 0.3, 1.3, 8.4, 5.6)
bullets(s, 8.9, 1.4, 4.1, 5.5, [
    "Sau **commit** mới phát sự kiện; chạy **một luồng nền** (hàng đợi 1.000): đăng bài không chậm vì AI",
    "Bài ẩn, đã bán, nhóm kín, tác giả bị khóa → **xóa** khỏi chỉ mục",
    "Đọc và ghi tuần tự để bản dựng lại không ghi đè sự kiện mới",
    "Lập chỉ mục lại toàn bộ: quản trị viên, 3 lần mỗi giờ",
], size=15, gap=8)
s = base("Tích hợp (2): sự kiện, chat, bảng tin, khi AI lỗi", None, notes=NOTES.get(33, ""))
bullets(s, 0.6, 1.5, 12.1, 5.5, [
    "**Sự kiện hành vi:** xem, thích, lưu, nhắn → sau commit → POST /v1/events → hồ sơ sở thích",
    "**Chat:** backend /api/v1/ai/chat (10 lần mỗi phút), phát về từng đoạn; kết quả AI được **lọc lại theo quyền xem**; lưu lượt hội thoại",
    "**Bảng tin:** gọi AI với chờ 0,3 giây kết nối, 0,8 giây đọc; **lưu tạm 60 giây**; mẫu NCCNCCNCCN (4 theo thời gian, 6 gợi ý mỗi 10 bài)",
    "**AI lỗi:** bài vẫn đăng được; bảng tin chỉ còn bài theo thời gian; chat trả lời mẫu",
], size=19, gap=12)
s = base("Tích hợp (3): tuần tự chat từ giao diện đến dịch vụ AI", None, notes="Tuần tự của luồng chat ở pha thiết kế: giao diện gọi backend, backend gọi dịch vụ AI qua API nội bộ có khóa, kết quả được lọc theo quyền xem, phát về từng đoạn và lưu lượt hội thoại.")
picture(s, "bao_cao/chuong3/tt_chat_thiet_ke.png", 0.4, 1.3, 12.5, 5.7)
s = base("Tìm kiếm và trợ lý trên web", 34, notes="Mô-đun: search/embeddings.py (document_text), search/retrieval.py (bốn kênh), search/ranking.py (RRF), search/follow_up.py và store.py (phiên chat: câu ngắn được tìm cùng văn bản mô tả lượt trước, điều kiện cộng dồn và bỏ được từng nhóm).")
bullets(s, 0.6, 1.5, 12.1, 5.4, [
    "**Đoạn chữ của bài:** tiêu đề, hãng, mẫu, dòng thông số, mô tả, ngành; 92% mô tả được đọc",
    "**Bốn kênh:** BM25, chữ, ảnh từ chữ, ảnh gửi; sâu kênh 100",
    "**RRF:** Σ trọng số / (60 + hạng)",
    "**Phiên chat:** câu ngắn tìm cùng mô tả lượt trước; điều kiện cộng dồn, bỏ được từng nhóm",
    "Sơ đồ luồng: xem slide \"Luồng của trợ lý\" ở chương 2",
], size=21, gap=12)
s = base("58 nhu cầu và danh mục 189 mẫu máy", 35)
bullets(s, 0.6, 1.4, 6.6, 5.6, [
    "**58 nhu cầu** (needs.json): mỗi nhu cầu đổi thành điều kiện thông số, có mức kiểm chứng",
    "Ví dụ: \"màn hình đẹp\" → OLED; \"pin trâu\" → từ 5.000 mAh; \"chơi game\" laptop → RAM ≥ 16 GB, chip bậc 4, card rời",
    "**Danh mục:** 107 điện thoại, 38 laptop, 44 tai nghe; mỗi mẫu có đường dẫn nguồn và ngày tra",
    "Biến thể Pro, Max, Ultra **không bị nhầm** với mẫu cơ bản",
    "Thiếu thông số thì lấy từ danh mục, đánh dấu \"theo thông số hãng\"; người bán ghi luôn được ưu tiên",
    "Giá trị không có nguồn thì **để trống**",
], size=15, gap=6)
picture(s, "danh_muc_do_phu.png", 7.2, 1.6, 5.8, 2.2)
text(s, 7.2, 4.0, 5.8, 1.6, "Nguồn: Wikipedia, trang thông số Apple, Microsoft, ASUS, và trang cửa hàng (Thế Giới Di Động, CellphoneS); chưa đối chiếu hết với trang hãng.", size=14, color=MUTED)
s = base("Trợ lý: mô hình đọc trước, mã kiểm lại", 36, notes="Trước đây luật chạy trước; nếu luật sai thì mất thông tin ngay từ đầu. Nay mô hình ngôn ngữ đọc câu trước, mã kiểm lại từng trường; lỗi hoặc quá giờ thì quay về luật. Chỉ chat dùng bước này; /v1/search và /v1/searches dùng luật.")
bullets(s, 0.6, 1.5, 6.4, 5.4, [
    "**Mô hình đọc câu:** trả JSON gồm ngành, hãng (và loại trừ), màu, giá, RAM, bộ nhớ, nhu cầu, ý định (tìm hàng hay hướng dẫn)",
    "**Mã kiểm lại từng trường:** hãng và màu phải có trong câu; số trong giới hạn; mã nhu cầu thuộc bảng",
    "Lỗi, hết hạn mức, quá giờ → **quay về luật**",
    "**Phiên:** \"bỏ tiêu chí chơi game, vẫn giữ giá\" chỉ bỏ nhóm game; \"tôi đổi ý\" bỏ hết",
], size=16, gap=8)
callout(s, 7.3, 1.7, 5.6, 1.8, "Mô hình chỉ đề xuất, mã quyết định giữ phần nào", size=20, color=PURPLE)
table(s, 7.3, 3.9, 5.6, ["Đọc hiểu 20 câu (300 ô)", "Đúng"], [["Luật viết tay", "288/300"], ["Mô hình đọc trước", "**297/300**"]], widths=[3.6, 2.0], size=15, row_h=0.5)
s = base("Hệ gợi ý trên web: sở thích lâu dài", 37)
picture(s, "so_do/4_goi_y_bai.png", 0.4, 1.2, 6.2, 5.9)
bullets(s, 6.8, 1.4, 6.2, 5.6, [
    "**Hồ sơ** = tổng có trọng số vector các bài đã tương tác (xem 1, thích 2, lưu 3, nhắn 4; thêm 5 lần tìm gần nhất)",
    "**Giảm dần:** cứ 20 sự kiện mới hơn thì trọng số giảm một nửa",
    "Điểm = độ giống hồ sơ + 0,3 × loại hàng + 0,4 × gần cấu hình, giá + 0,3 × khớp lần tìm",
    "**Đa dạng hóa MMR** (0,7); mỗi mẫu máy một bài trước; kèm lý do",
    "Bảng tin mỗi 10 bài: 4 theo thời gian, 6 gợi ý",
], size=15, gap=6)
s = base("Định giá và cảnh báo tin đăng", 38, notes="Gợi ý không lưu vào bài, không tự điền giá; người bán tự quyết. Không đủ thông tin thì không đưa con số. Cảnh báo bằng luật viết tay, không đổi thứ hạng, không ẩn bài.")
picture(s, "so_do/5_goi_y_gia.png", 0.4, 1.2, 5.0, 5.9)
bullets(s, 5.7, 1.4, 7.3, 3.0, [
    "**CatBoost** cho laptop và tai nghe; **trung vị máy tương tự** cho điện thoại",
    "Trả giá, khoảng giá (phân vị 20% - 80% sai số), số tin cùng dòng",
    "Không nhận ra dòng máy hoặc thiếu thông số → **không đưa số**",
    "**Cảnh báo:** số trong tiêu đề ngoài khoảng thường gặp, khác ô thông số, giá lạ",
], size=15, gap=6)
picture(s, "so_do/3_canh_bao.png", 5.7, 4.5, 7.3, 2.5)
s = base("Quản trị", 39)
picture(s, "man_hinh/quan_tri_tai_lieu.png", 0.4, 1.3, 7.6, 5.7)
bullets(s, 8.2, 1.5, 4.8, 5.4, [
    "Khóa, mở khóa người dùng; khóa nhóm",
    "Xử lý hoặc từ chối **báo cáo vi phạm**",
    "Quản lý ngành hàng, hãng, dòng máy",
    "**Tài liệu tri thức** cho trợ lý; lập lại chỉ mục",
    "Thống kê; **nhật ký thao tác** quản trị",
], size=17, gap=10)
s = base("Bảo mật và các cơ chế liên quan", 40)
picture(s, "so_do/8_bao_mat.png", 0.3, 1.2, 8.2, 5.9)
bullets(s, 8.7, 1.4, 4.3, 5.6, [
    "BCrypt; JWT 15 phút; refresh token xoay vòng, lưu mã băm",
    "OTP lưu HMAC, hết hạn 5 phút, tối đa 5 lần thử",
    "Giới hạn tốc độ từng thao tác (chat AI 10 lần mỗi phút)",
    "Ảnh: kiểm mã tệp, chống ảnh bom, **bỏ EXIF và GPS**",
    "Dịch vụ AI chỉ nhận yêu cầu có khóa; kết quả AI **lọc lại theo quyền xem**",
    "**Chưa** kiểm thử xâm nhập độc lập",
], size=14, gap=5)
s = base("Triển khai và kiểm thử", 41)
text(s, 0.6, 1.3, 12.1, 0.6, "Windows 10, 4 luồng, không GPU, Docker Desktop. Chạy: docker compose up -d --build (backend); npm run dev (frontend, cổng 3000)", size=15, color=MUTED)
table(s, 0.5, 2.1, 12.3, ["Phần", "Công cụ", "Kết quả"], [
    ["Máy chủ nghiệp vụ", "JUnit 5, Testcontainers", "**244 bài đạt, 0 lỗi** (06/12/2026)"],
    ["Dịch vụ AI", "unittest, mô hình giả", "**157 bài đạt** (05/12/2026)"],
    ["Hệ thống đầu cuối", "webapp/scripts/e2e_check.py", "**10/10 kịch bản đạt**"],
    ["Giao diện", "vite build", "Biên dịch được; chưa có kiểm thử tự động"],
], widths=[3.0, 4.0, 5.3], size=16, row_h=0.6)
text(s, 0.6, 5.2, 12.1, 1.4, "Dữ liệu demo: DemoDataSeeder tạo tài khoản và bài mẫu; thêm 72 bài có ảnh thật từ Amazon Reviews 2023 (ghi rõ là bài minh họa); chỉ mục có 125 bài.", size=15, color=INK)
s = base("Notebook Kaggle: từng bước, input và output", 42)
table(s, 0.3, 1.35, 12.7, ["Mục", "Hàm chính", "Giải thích"], [
    ["A", "download_models, main.create_app(), TestClient", "Ghim phiên bản 3 mô hình, bật dịch vụ ngay trong notebook"],
    ["B", "open_image, embed_image, document_text, embed_document", "Ảnh → 512 số; bài → đoạn chữ → 384 số; độ giống cosine"],
    ["C", "PostPayload.is_indexable, Embeddings.put_post", "Lập chỉ mục khi đăng bài"],
    ["D", "parse_constraints, BM25Retriever, VectorRetriever, rank_posts, check_constraint", "Ba kênh, RRF và C1: ví dụ xuyên suốt tính tay"],
    ["E", "small_talk, find_passages, Store.merge_constraints, /v1/chat", "Định tuyến và phiên chat"],
    ["**E0**", "llm_understanding.build", "**Mô hình đọc, mã kiểm lại:** JSON sai cố ý bị loại bỏ"],
    ["**E1**", "needs, catalog.match, check_constraint", "58 nhu cầu và danh mục mẫu máy"],
    ["E2, F, G, H", "embed_photo, ContentRecommender, PriceEstimator, listing_warnings", "Tìm bằng ảnh; gợi ý; giá; cảnh báo"],
], widths=[1.0, 5.6, 6.1], size=12, row_h=0.55)
text(s, 0.3, 6.35, 12.7, 0.7, "Mang đúng mã ai_service của web lên Kaggle (bộ dữ liệu techswap-demo-ai); 16 bài mẫu nhóm soạn; chưa có khóa mô hình nên chat trả lời theo mẫu. Tệp: docs/kaggle_demo/", size=13, color=MUTED)

# ---- demo
section_name[0] = "Demo"
s = base("Demo (1): trợ lý hiểu nhu cầu \"màn hình đẹp\"", 43)
picture(s, "man_hinh/tro_ly_man_hinh_dep.png", 0.4, 1.25, 8.6, 5.7)
bullets(s, 9.2, 1.5, 3.8, 5.4, [
    "Câu hỏi: **\"điện thoại màn hình đẹp\"**",
    "Thẻ điều kiện: Danh mục = Điện thoại; **Loại màn hình = OLED**",
    "Trả lời **theo thông số hãng** của mẫu máy (danh mục), không bịa",
    "Mỗi bài có nhãn \"Đã xác minh\" và bảng chứng đối chiếu",
], size=15, gap=8)
s = base("Demo (2): chơi game, bằng chứng đối chiếu", None, notes="Nhu cầu \"chơi game\" được đổi thành điều kiện RAM, chip, card rời; rê chuột vào thẻ thấy tên nhu cầu. Bằng chứng đối chiếu cho thấy từng điều kiện thỏa, chưa rõ hay vi phạm.")
picture(s, "man_hinh/tro_ly_choi_game.png", 0.4, 1.25, 8.6, 5.7)
bullets(s, 9.2, 1.5, 3.8, 5.4, [
    "Câu hỏi: **\"máy chơi game khỏe dưới 20 triệu\"**",
    "Điều kiện sinh ra: laptop, giá, RAM, chip, card rời",
    "Mở **bằng chứng đối chiếu**: trạng thái từng điều kiện",
    "Nói tiếp \"bỏ tiêu chí chơi game, vẫn giữ giá\": chỉ bỏ nhóm game",
], size=15, gap=8)
s = base("Demo (3): câu hỏi hướng dẫn và bảng tin gợi ý", None, notes="Câu hướng dẫn được trả lời từ tài liệu tri thức, có ghi nguồn, không đi tìm hàng. Bảng tin trộn 4 bài theo thời gian với 6 bài gợi ý; bài gợi ý ghi lý do.")
picture(s, "man_hinh/tro_ly_huong_dan.png", 0.3, 1.3, 6.3, 5.0)
picture(s, "man_hinh/bang_tin.png", 6.8, 1.3, 6.2, 5.0)
text(s, 0.3, 6.4, 6.3, 0.7, "\"mua máy cũ cần lưu ý gì\": trả lời từ tài liệu hướng dẫn", size=14, color=MUTED)
text(s, 6.8, 6.4, 6.2, 0.7, "Bảng tin có mục \"Gợi ý cho bạn\" kèm lý do", size=14, color=MUTED)
s = base("Demo (4): gợi ý giá khi đăng bài", None, notes="Người bán điền hãng, tiêu đề, bấm Gợi ý giá: nhận giá, khoảng giá và giải thích (6.559 tin công khai, sai số giữa 13%, khoảng chứa giá thật 57%). Gợi ý chỉ để tham khảo, không tự điền giá.")
picture(s, "man_hinh/dang_bai_goi_y_gia.png", 0.4, 1.25, 8.4, 5.7)
bullets(s, 9.0, 1.5, 4.0, 5.4, [
    "Form đăng bài laptop, bấm **Gợi ý giá**",
    "Ví dụ: **10,8 triệu**, khoảng 9,3 - 12,5 triệu",
    "Giải thích: 6.559 tin rao, sai số giữa 13%, khoảng chứa giá thật 57%",
    "Chỉ tham khảo; người bán tự quyết",
], size=15, gap=8)

# ------------------------------------------------------------------ ĐÁNH GIÁ HỆ THỐNG
divider("Đánh giá hệ thống", "Các phép đo trên web (kho demo 125 bài)")
section_name[0] = "Đánh giá hệ thống"
s = base("Hiệu năng và kiểm thử hệ thống", 44)
bullets(s, 0.6, 1.5, 6.6, 5.5, [
    "**Kiểm thử hệ thống: 10/10 kịch bản đạt** (tìm theo màu, RAM, giá; từ chối hàng ngoài phạm vi; nhớ điều kiện; chào hỏi; hướng dẫn; 404 hội thoại người khác; thả tim; bảng tin; gợi ý giá)",
    "**Thời gian tìm** (25 lần, qua backend): trung vị **0,17 - 0,25 giây**; p95 0,24 - 0,39 giây (hai lần đo)",
    "**Chat đầy đủ** (gồm hai lần gọi mô hình ngôn ngữ): trung vị **2,29 giây**, p95 6,18 giây",
    "Gợi ý giá: trung vị 0,03 - 0,05 giây",
], size=16, gap=8)
bullets(s, 7.4, 1.5, 5.5, 5.5, [
    "Bộ nhớ dịch vụ AI khoảng 1,2 - 1,8 GB",
    "**Hạn chế:** một máy, kho nhỏ; quét toàn bộ chỉ mục nên thời gian tăng gần tuyến tính theo số bài; chưa đo tải nhiều người dùng",
    "Quyển báo cáo ghi 0,13 giây (đo trước); cần cập nhật",
], size=16, gap=8)
s = base("Độ phủ danh mục mẫu máy trên 125 bài", 45)
picture(s, "danh_muc_do_phu.png", 0.4, 1.4, 12.5, 3.9)
bullets(s, 0.6, 5.4, 12.1, 1.7, [
    "Khớp **42/125 bài (34%)**: điện thoại 47%, laptop 35%, tai nghe **0%** (mẫu lạ chưa có trong danh mục)",
    "Thông số điền thêm: loại màn hình và tần số quét 0 → 30 bài; pin 5 → 25; công suất sạc 0 → 18; camera 0 → 23",
], size=15, gap=4)
s = base("Gợi ý: mô phỏng 300 người dùng giả lập", 46)
picture(s, "goi_y_mo_phong.png", 0.3, 1.3, 12.7, 4.1)
bullets(s, 0.6, 5.5, 12.1, 1.6, [
    "Khi sở thích **đổi giữa chừng**, giảm dần giúp: Hit@10 0,400 → **0,467**, chênh **+0,067** [+0,037; +0,097]; không hại khi ổn định",
    "Đa dạng hóa tăng đa dạng rất ít, không làm giảm Hit@10",
    "**Hạn chế:** khẩu vị giả lập trùng đặc trưng bộ gợi ý (ngành, giá) nên điểm 0,94 thiên về có lợi; đáng tin là **chênh lệch giữa các cấu hình**",
], size=14, gap=3)
s = base("Kiểm tra câu trả lời của trợ lý (40 câu)", 47)
table(s, 0.6, 1.4, 7.2, ["Chỉ số", "Giá trị"], [
    ["Câu có kết quả tìm được", "33"],
    ["Câu trả lời mô hình viết và **qua kiểm tra**", "**33/33**"],
    ["Quay về câu mẫu khi có kết quả", "**0**"],
    ["Câu mẫu vì ngoài phạm vi (ốp lưng, bàn phím cơ, xe máy)", "3 (đúng thiết kế)"],
    ["Câu mô hình ngôn ngữ đọc hiểu", "36"],
], widths=[5.2, 2.0], size=16, row_h=0.6)
bullets(s, 8.1, 1.4, 4.8, 5.5, [
    "40 câu qua backend, mỗi câu một phiên mới",
    "Kiểm tra: chỉ nhắc bài đang hiển thị, không có đường dẫn",
    "**Hạn chế:** chưa đo câu chữ có đúng nghĩa thông số; 40 câu do nhóm viết, không độc lập",
], size=15, gap=8)
s = base("Hiểu câu hỏi: luật và mô hình ngôn ngữ", 48, notes="20 câu, mỗi câu 15 ô kiểm: luật 288/300, mô hình 297/300. Ví dụ đã kiểm trực tiếp: máy chơi game khỏe dưới 20 triệu; bỏ tiêu chí chơi game vẫn giữ giá; tôi đổi ý rồi; câu hướng dẫn không bị tìm hàng.")
bullets(s, 0.6, 1.5, 12.1, 5.3, [
    "20 câu hỏi, mỗi câu 15 ô kiểm (300 ô)",
    "**Luật viết tay đúng 288/300**; **mô hình đọc trước đúng 297/300**",
    "Đã kiểm trực tiếp: \"máy chơi game khỏe dưới 20 triệu\" → laptop, giá, RAM ≥ 16, chip bậc 4; \"bỏ tiêu chí chơi game, vẫn giữ giá\"; \"tôi đổi ý rồi\"",
    "**Hạn chế:** câu hỏi do mô hình viết, không độc lập; chưa có bộ câu hỏi người thật gán nhãn",
], size=20)
s = base("Định giá: sai số", 49)
picture(s, "dinh_gia_sai_so.png", 0.4, 1.3, 5.9, 3.4)
table(s, 6.5, 1.4, 6.4, ["Ngành", "Train / val / test", "Chọn", "Sai số giữa", "Mốc"], [
    ["Laptop", "6.559 / 1.435 / 1.393", "CatBoost", "**12,5%**", "19,1%"],
    ["Điện thoại", "8.486 / 1.786 / 1.761", "Trung vị", "12,8%", "12,8%"],
    ["Tai nghe", "1.952 / 391 / 402", "CatBoost", "32,9% (yếu)", "34,7%"],
], widths=[1.3, 2.3, 1.2, 1.5, 1.0], size=12, row_h=0.55)
bullets(s, 0.6, 4.9, 12.1, 2.2, [
    "Tin rao công khai (nguồn ghi ai-train=no: chỉ dùng trong đồ án); chia 70/15/15 theo nhóm tin gần trùng; **xóa cụm giá khỏi tiêu đề và mô tả**",
    "8 cấu hình CatBoost so với mốc trung vị; chọn trên validation, test đọc một lần; khoảng giá chứa giá thật 56,6% / 60,8% / 64,9%",
    "**Hạn chế:** giá rao, không phải giá bán; một nguồn dữ liệu",
], size=14, gap=3)

# ------------------------------------------------------------------ KẾT
divider("Kết", "Hạn chế, kết luận, hướng phát triển")
section_name[0] = "Kết"
s = base("Hạn chế", 50)
bullets(s, 0.5, 1.4, 6.2, 5.6, [
    "Tham số đặt tay chưa đo trên người dùng thật (ngưỡng nhu cầu, trọng số hành vi, trọng số kênh web)",
    "Câu hỏi thử là tổng hợp, chưa có nhãn người và độ đồng thuận kappa",
    "Kiểm ràng buộc dựa trên dữ liệu người bán nhập; thiếu thì \"chưa rõ\"",
    "Ảnh chỉ để tìm và minh họa, **không** xác minh thông số",
    "Bộ mã hóa có sẵn, chưa huấn luyện lại cho tiếng Việt",
], size=15, gap=6)
bullets(s, 6.9, 1.4, 6.0, 5.6, [
    "Danh mục phủ 34% bài demo, tai nghe 0%; chưa đối chiếu hết trang hãng",
    "Hệ gợi ý web: chỉ đo cơ chế bằng người dùng giả lập; trên Amazon chưa hơn phổ biến",
    "Dữ liệu web giả lập; chưa thử với người dùng thật",
    "Định giá từ một nguồn tin rao, tai nghe yếu",
    "Một máy chủ; ảnh lưu trên ổ đĩa; chưa kiểm thử xâm nhập và tải",
    "Chưa làm: hợp nhất ứng viên tìm kiếm và gợi ý",
], size=15, gap=6)
s = base("Kết luận: trả lời ba câu hỏi nghiên cứu", 51)
table(s, 0.5, 1.4, 12.3, ["Câu hỏi", "Trả lời"], [
    ["**RQ1** Truy hồi", "**C1 đạt:** tỷ lệ vị trí thỏa 0,526, hơn BM25 +0,124, hơn hybrid +0,117; ngang lọc cứng chặt nhưng không bỏ trống vị trí. C2 không hơn trọng số cố định"],
    ["**RQ2** Gợi ý", "**C3 và C5 không đạt**; chưa có bằng chứng ảnh giúp gợi ý ở một ngành cụ thể; nguyên nhân chính là dữ liệu thưa"],
    ["**RQ3** Hệ thống", "Dịch vụ AI tách riêng; kết quả lọc lại theo quyền xem; ba trạng thái từng ràng buộc; 33/33 câu qua kiểm tra; tìm kiếm trung vị 0,17 - 0,25 giây"],
], widths=[2.4, 9.9], size=16, row_h=0.9)
callout(s, 0.5, 5.2, 12.3, 1.4, "Đóng góp: pipeline liền mạch và cách xử lý thiếu thông tin: không bịa, nói rõ giá trị lấy từ bài, từ danh mục hãng, hay chưa rõ", size=19, color=NAVY)
s = base("Hướng phát triển, tái lập và mã nguồn", 52, notes="Mã nguồn: https://github.com/levando710/social-commerce-electronics-ai (nhánh main). Notebook: docs/kaggle_demo. Hình: docs/hinh. Kết quả đo: webapp/docs/ket_qua. Lệnh chạy lại: webapp/docs/DANH_GIA_THUC_NGHIEM.md.")
text(s, 0.6, 1.45, 5.9, 0.4, "Hướng phát triển", size=20, bold=True, color=TEAL)
bullets(s, 0.6, 1.95, 5.9, 5.0, [
    "Bộ câu hỏi có **người gán nhãn** và độ đồng thuận",
    "Mô hình chấm thứ hai; chấm tay 100 câu",
    "Mở rộng danh mục, đối chiếu trang hãng",
    "Đo lại các ngưỡng; thử với người dùng thật",
    "Hợp nhất ứng viên tìm kiếm và gợi ý",
    "Chỉ mục đảo và vector xấp xỉ khi dữ liệu lớn",
], size=17, gap=6)
text(s, 6.9, 1.45, 5.9, 0.4, "Tái lập", size=20, bold=True, color=TEAL)
bullets(s, 6.9, 1.95, 5.9, 5.0, [
    "Mã: github.com/levando710/social-commerce-electronics-ai (nhánh main)",
    "Notebook Kaggle: docs/kaggle_demo",
    "Hình: docs/hinh; slide: docs/slide",
    "Kết quả đo: webapp/docs/ket_qua; lệnh chạy lại: webapp/docs/DANH_GIA_THUC_NGHIEM.md",
], size=16, gap=6)
slide = prs.slides.add_slide(BLANK)
box(slide, 0, 0, W, H, fill=NAVY)
text(slide, 0.9, 2.8, 11.5, 1.2, "Xin cảm ơn cô", size=48, bold=True, color=WHITE)
text(slide, 0.9, 4.2, 11.5, 0.8, "Rất mong nhận được góp ý", size=24, color=RGBColor(0xCB, 0xD5, 0xE1))

prs.save(OUT)
print("đã lưu", OUT, len(prs.slides), "slide")
