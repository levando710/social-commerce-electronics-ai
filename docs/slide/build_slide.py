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
    ["RAG", "Tìm tài liệu **trước**, đưa cho mô hình ngôn ngữ làm căn cứ, **rồi** sinh câu trả lời; dùng **RAG nâng cao** (hiểu câu hỏi, tìm nhiều kênh, xếp hạng lại, kiểm câu trả lời) nhưng chỉ **một lượt tìm, một lượt sinh**"],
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
    "**Truy hồi:** từ khóa (BM25) và vector chữ, vector ảnh",
    "**RAG đa phương thức:** tìm tài liệu (chữ, ảnh) rồi mới sinh câu trả lời",
    "**Gợi ý đa phương thức:** gợi ý theo đồ thị và theo nội dung (chữ, ảnh)",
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
table(s, 0.5, 1.4, 12.3, ["Câu hỏi", "Hướng thử", "Cách đo"], [
    ["**RQ1** Làm sao kết quả thỏa điều kiện người mua mà vẫn tìm đúng?", "**C1:** chấm điểm điều kiện mềm sau khi gộp các kênh tìm; **C2:** thử học trọng số các kênh theo câu hỏi", "Tỷ lệ vị trí đầu thỏa yêu cầu"],
    ["**RQ2** Chữ và ảnh giúp gì cho gợi ý sản phẩm chưa có tương tác?", "**C3, C5:** thử mô hình đồ thị (nghiên cứu); kết quả không đạt nên web dùng hồ sơ nội dung", "Tỷ lệ gợi ý đúng"],
    ["**RQ3** Tích hợp thế nào để người dùng kiểm chứng được, giữ quyền xem bài, đáp ứng nhanh?", "Trả lời bằng thiết kế, kiểm thử chức năng và đo hiệu năng", "Thời gian, kiểm thử"],
], widths=[4.8, 5.5, 2.0], size=17, row_h=1.1)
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
    "Giao thức đánh giá **ghi trước**, so ghép cặp có kiểm định thống kê",
    "Một đề xuất đạt (**C1**); các kết quả âm kèm nguyên nhân",
    "Nền tảng chạy được tích hợp các thành phần",
    "Danh mục **189 mẫu máy** và **58 nhu cầu**",
], size=21)

# ------------------------------------------------------------------ CHƯƠNG 2
divider("Chương 2. Mô hình và thực nghiệm", "Kiến trúc, truy hồi, kiểm ràng buộc, gợi ý, kết quả C1 đến C5")
section_name[0] = "Chương 2"
s = base("Pipeline chatbox: từ câu hỏi đến câu trả lời", 30, notes="Đi theo thao tác của người mua: gõ câu hỏi (có thể kèm ảnh), mô hình đọc câu (Understanding), định tuyến hướng dẫn hay tìm hàng, bốn kênh truy hồi, RRF, chấm điều kiện C1 ra results, rồi mô hình viết câu trả lời và mã kiểm lại. Nét đứt là dự phòng. Tên thẻ là tên kỹ thuật, nhãn mũi tên là kiểu dữ liệu trả về.")
picture(s, "so_do/6a_pipeline_chatbox_ky_hieu.png", 0.3, 1.3, 7.2, 5.8)
bullets(s, 7.7, 1.5, 5.3, 5.4, [
    "**Lập chỉ mục (chạy riêng):** người bán đăng bài, quản trị thêm tài liệu → **Encoders** / tách đoạn → ghi vào **Store**; bài ẩn, đã bán, nhóm kín thì bị xóa",
    "**Hiểu câu hỏi:** **Small talk** (luật) → **Nạp bài đăng và vector** (đọc **Store** một lần) → **LLM Understanding** → **Intent router**",
    "**guide:** **Knowledge passages** trả lời từ tài liệu kèm nguồn; **search:** **Session context** gộp điều kiện, rồi bốn kênh truy hồi",
    "**Xếp hạng:** **RRF** rồi **C1** chấm mọi bài đúng loại hàng, ra **results** (10 bài kèm bằng chứng, cảnh báo)",
    "**Trả lời:** **LLM Generate** viết, **Answer validation** kiểm; lỗi thì câu mẫu. Thẻ bài hiện trước, câu trả lời hiện sau",
    "**Store** còn ghi phiên chat, lịch sử tìm (cho hệ gợi ý) và đếm lượt LLM",
], size=15, gap=7)
s = base("Pipeline gợi ý: gợi ý bài và gợi ý giá", None, notes="Hai luồng gợi ý, đều đi từ thao tác của người dùng. Gợi ý bài cho người mua: hành vi xem, thích, lưu, nhắn người bán và các lần tìm tạo Interest profile; chấm điểm bài chưa xem, đa dạng hóa, mỗi mẫu máy một bài trước, ra danh sách (post_id, score, reason). Gợi ý giá cho người bán: điền form, trích đặc trưng, kiểm đủ thông tin, mô hình giá ra PriceEstimate hoặc báo thiếu thông tin.")
picture(s, "so_do/6b_pipeline_goi_y_ky_hieu.png", 0.3, 1.3, 7.2, 5.8)
bullets(s, 7.7, 1.5, 5.3, 5.4, [
    "**Gợi ý bài (người mua) là content-based:** dựa trên nội dung bài đăng và hành vi của chính người dùng, không dùng hành vi người khác",
    "Sự kiện và lịch sử tìm ghi vào **Store**; khi người mua tải trang đầu của **bảng tin**, **Nạp dữ liệu** đọc một lần",
    "**Trọng số hành vi** → **Hồ sơ sở thích** (vector nội dung MiniLM, CLIP) → **Chấm điểm nội dung** → **MMR** → mỗi mẫu máy một bài → trộn vào bảng tin (mỗi trang 4 bài theo thời gian, 6 bài gợi ý)",
    "Bài mới có nội dung là được gợi ý ngay; người chưa có lịch sử thì xem bài mới nhất",
    "**Gợi ý giá (người bán):** form → trích đặc trưng → kiểm đủ thông tin → **Mô hình giá** đã huấn luyện sẵn; không qua Store",
], size=15, gap=7)
s = base("Luồng của trợ lý (RAG nâng cao) từ câu hỏi đến câu trả lời", None, notes="Tám bước: hiểu câu hỏi, định tuyến, nhu cầu thành điều kiện, bốn kênh, RRF, kiểm điều kiện C1 có danh mục mẫu máy, xếp hạng lấy 10 bài, mô hình viết câu trả lời rồi mã kiểm lại. Một lượt tìm, một lượt sinh, không vòng lặp tự quyết (không phải agentic RAG).")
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
s = base("Kiến trúc tổng quát: offline và phục vụ", 9)
bullets(s, 0.6, 1.5, 6.4, 5.3, [
    "**Chuẩn bị trước:** mã hóa chữ (384) và ảnh (512), lập chỉ mục; lập chỉ mục từ khóa",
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
picture(s, "so_do/1_lap_chi_muc.png", 6.8, 1.6, 6.3, 5.0)
s = base("Truy hồi lai và hợp nhất thứ hạng (RRF)", 12)
bullets(s, 0.6, 1.5, 12.1, 3.4, [
    "**Kênh từ khóa:** BM25 (k1 = 1,2; b = 0,75)",
    "**Kênh vector chữ:** MiniLM; **kênh vector ảnh:** CLIP từ câu chữ; **ảnh người dùng gửi:** CLIP",
    "Mỗi kênh cho một bảng xếp hạng riêng; **RRF** gộp lại, không cần đưa điểm về cùng thang",
    "Trọng số trên web: BM25 1, chữ 1, ảnh từ chữ 0,5, ảnh gửi 1",
], size=21)
callout(s, 0.6, 5.0, 12.1, 1.2, "Bài hạng càng cao trong một kênh thì điểm càng lớn; cộng điểm các kênh lại (kênh quan trọng hơn thì nhân nặng hơn)", size=20, color=NAVY)
s = base("Kiểm ràng buộc và đề xuất C1", 13)
bullets(s, 0.6, 1.5, 12.1, 3.6, [
    "**Ba trạng thái** mỗi cặp (ràng buộc, sản phẩm): **thỏa**, **vi phạm**, **chưa rõ**; thiếu trường thì chưa rõ, không coi là thỏa",
    "Trạng thái \"thỏa\" chỉ xác nhận nhất quán với nguồn dữ liệu, **không** xác lập sự thật độc lập về thiết bị",
    "Loại hàng là ràng buộc cứng; hãng, màu, giá, thông số là ràng buộc mềm",
], size=20)
callout(s, 0.6, 5.2, 12.1, 1.2, "C1: điểm cuối = điểm gộp kênh + thưởng nhỏ cho mỗi điều kiện thỏa − phạt nhẹ khi chưa rõ − phạt nặng khi vi phạm", size=20, color=NAVY)
text(s, 0.6, 6.5, 12.1, 0.5, "Bài thiếu thông tin không bị loại mà bị xếp thấp hơn; không đủ bằng chứng thì nói rõ giới hạn thay vì bịa.", size=15, color=MUTED)
s = base("Hiểu truy vấn: mô hình đọc, mã kiểm lại", None, notes="Câu hỏi được mô hình ngôn ngữ đọc trước thành JSON; mã kiểm lại từng trường (hãng, màu phải có trong câu, số trong giới hạn); lỗi hoặc quá giờ thì quay về luật. Trạng thái cập nhật khi đổi hãng, thay dung lượng, tìm lại.")
bullets(s, 0.6, 1.5, 12.1, 4.6, [
    "**Mô hình đọc câu** thành ý định (tìm hàng hay hướng dẫn), ràng buộc cứng (hãng, dung lượng, loại), nhu cầu mềm và cụm chữ để tìm",
    "**Mã kiểm lại từng trường:** hãng và màu phải có trong câu; số trong giới hạn; nhu cầu thuộc danh sách",
    "Mô hình lỗi, quá giờ hoặc hết hạn mức → **quay về luật** tách điều kiện",
    "**Phiên chat:** điều kiện cộng dồn; đổi hãng, thay dung lượng hoặc \"tôi đổi ý\" thì cập nhật",
], size=20, gap=10)
callout(s, 0.6, 6.0, 12.1, 0.9, "Mô hình chỉ đề xuất, mã quyết định giữ phần nào", size=20, color=PURPLE)
s = base("Sinh câu trả lời có kiểm tra", 14)
bullets(s, 0.6, 1.5, 12.1, 5.2, [
    "**Đầu vào:** câu hỏi và các bài đã xếp hạng, kèm bằng chứng đối chiếu từng điều kiện",
    "**Mô hình ngôn ngữ (DeepSeek)** viết câu trả lời dựa trên các bài này",
    "**Mã kiểm lại:** chỉ được nhắc bài đang hiển thị, không có đường dẫn",
    "Không qua kiểm tra hoặc nhà cung cấp lỗi → dùng **câu mẫu** từ dữ kiện của bài, kèm cảnh báo",
    "Đo 40 câu: **33/33** câu có kết quả đều qua kiểm tra; phép kiểm chưa đo câu chữ có đúng nghĩa với thông số",
], size=22, gap=12)
s = base("Dữ liệu cho thực nghiệm tìm kiếm (C1)", 16)
table(s, 0.6, 1.35, 7.2, ["Nguồn Amazon 2023", "Sản phẩm", "Có 4 sao+"], [
    ["Điện thoại", "7.609", "1.177"],
    ["Laptop", "32.945", "5.739"],
    ["Tai nghe", "56.048", "16.475"],
], widths=[2.8, 2.2, 2.2], size=14, row_h=0.42, bold_first=True)
table(s, 0.6, 3.3, 7.2, ["Thí nghiệm", "Dữ liệu dùng"], [
    ["So sánh các kênh tìm", "Electronics: 76 truy vấn của 38 người dùng; mỗi truy vấn có 1 bài đúng"],
    ["Đề xuất C1", "8.856 sản phẩm (980 điện thoại, 2.587 laptop, 5.289 tai nghe); 780 câu hỏi test, 4 loại bằng nhau (thông số, ngoại hình, thương hiệu, nhu cầu); chỉ số chính đo trên 200 câu"],
    ["Ngoài miền (VOGUE)", "36 sản phẩm thời trang, 60 hội thoại; chỉ để kiểm kênh ảnh"],
], widths=[2.2, 5.0], size=12, row_h=0.62, bold_first=True)
bullets(s, 0.6, 5.85, 7.2, 1.3, [
    "Ba nhóm gán theo đường dẫn danh mục; loại trùng trước khi chia",
    "Chia theo người dùng: hai tương tác cuối cho validation và test",
    "Dữ liệu tương tác chỉ dùng cho thử nghiệm gợi ý, không lên web",
], size=13, gap=3)
bullets(s, 8.1, 1.4, 4.8, 1.5, [
    "**Câu hỏi thử** do mô hình ngôn ngữ viết; mô hình chấm trước, rồi **hai thành viên chấm lại 100 câu** (1.306 cặp câu hỏi - sản phẩm)",
], size=15, gap=6)
table(s, 8.1, 3.0, 4.8, ["Cặp so sánh", "Kappa", "Đồng ý"], [
    ["A - B", "0,68", "71%"],
    ["A - mô hình", "0,65", "65%"],
    ["B - mô hình", "0,90", "88%"],
], widths=[2.2, 1.2, 1.4], size=14, row_h=0.45, bold_first=True)
bullets(s, 8.1, 4.8, 4.8, 2.3, [
    "A: Lê Trà My; B: Trương Nam Khánh; chấm riêng, độc lập",
    "Kappa theo từng yêu cầu của A - B: 0,62 (đồng ý 81%); 658 cặp bất đồng",
    "**Độ đo:** tỷ lệ tìm lại trong 10 bài đầu, NDCG, tỷ lệ vị trí thỏa yêu cầu",
], size=13, gap=4)
s = base("Quy tắc thực nghiệm: ghi trước, test một lần", None, notes="Điểm quan trọng nhất về phương pháp là giao thức ghi trước: giả thuyết, baseline, độ đo và tiêu chí thành công được ghi thành tệp trước khi chạy, test chỉ chấm một lần.")
bullets(s, 0.6, 1.5, 12.1, 5.3, [
    "Tập dữ liệu, độ đo chính, baseline, lưới tham số và tiêu chí thành công **ghi thành tệp trước khi chạy**",
    "Tham số **chỉ chọn trên validation**; test chấm **một lần**",
    "So hai phương pháp **trên cùng một nhóm người**, kèm khoảng tin cậy và kiểm định thống kê",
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
    "Hybrid nhỉnh hơn BM25 một chút, nhưng chỉ có 38 người nên **chưa đủ chắc để khẳng định** hybrid hơn",
    "**VOGUE (ngoài miền)**, tỷ lệ tìm lại: BM25 0,37; chữ 0,43; CLIP 0,45; hybrid 0,46",
    "Visual tags thô (màu, độ sáng) **không đổi** kết quả so với BM25",
], size=19, gap=8)
s = base("C1: tỷ lệ vị trí top-10 thỏa mọi yêu cầu", 18)
picture(s, "c1_ty_le_thoa.png", 0.5, 1.4, 7.4, 5.4)
bullets(s, 8.1, 1.5, 4.8, 5.4, [
    "8.856 sản phẩm Amazon; **780 câu test** do mô hình viết; chỉ số chính trên 200 câu",
    "Ba mức thưởng/phạt (0,2; 0,1; 0,8) **chọn trên tập validation**, không chọn trên test",
    "Hơn BM25 **+0,124** và hơn hybrid **+0,117**, có ý nghĩa thống kê",
    "Ngang lọc cứng chặt (chênh −0,004, không có ý nghĩa)",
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
s = base("Trọng số các kênh: học trọng số không hơn trọng số cố định", 19)
picture(s, "c2_tung_kenh.png", 0.5, 1.4, 6.4, 4.2)
bullets(s, 7.1, 1.5, 5.8, 5.4, [
    "Thử **học trọng số theo từng câu hỏi** (C2): kém hơn trọng số cố định (0,108 so với 0,123) → **không đạt**, dùng trọng số cố định",
    "Trên tập Amazon tiếng Anh, trọng số tốt nhất thiên hẳn về BM25 (2 : 0 : 0,25)",
    "Hệ số 60 của RRF ít nhạy: thử 10, 30, 60, 100 cho kết quả gần nhau (0,117 đến 0,123)",
    "**Cần nói thẳng:** web dùng 1 : 1 : 0,5 : 1 do nhóm đặt cho bài tiếng Việt; chưa đo riêng",
], size=16, gap=8)
s = base("Truy vấn tiếng Việt: điểm thấp hơn nhiều", None, notes="780 câu test được mô hình viết lại bằng tiếng Việt, báo cáo phụ, không dùng để chọn gì. Danh mục viết bằng tiếng Anh, bộ tách ràng buộc cũng viết cho tiếng Anh.")
picture(s, "tieng_viet_so_voi_tieng_anh.png", 0.5, 1.4, 7.0, 4.8)
bullets(s, 7.7, 1.5, 5.2, 5.0, [
    "780 câu test viết lại bằng tiếng Việt (báo cáo phụ)",
    "Recall@10 của C1: **0,235 (Anh) → 0,138 (Việt)**",
    "NDCG@10 của C1: 0,153 → 0,088",
    "Nguyên nhân: danh mục tiếng Anh; bộ tách và bộ kiểm viết cho tiếng Anh",
], size=17, gap=10)
s = base("Ví dụ xuyên suốt (1): thứ hạng ở ba kênh", 25)
text(s, 0.6, 1.3, 12.1, 0.6, "Truy vấn \"điện thoại màu tím dưới 20 triệu\": ngành = điện thoại (giữ 53 bài); màu = tím; giá ≤ 20.000.000 đ", size=17, bold=True, color=NAVY)
table(s, 0.5, 2.0, 12.3, ["Bài", "BM25: hạng (điểm)", "Chữ: hạng (cosine)", "Ảnh: hạng (cosine)", "RRF", "RRF/max"], [
    ["#81 iPhone 14 tím", "6 (1,930)", "4 (0,482)", "5 (0,262)", "0,038469", "0,9386"],
    ["#92 iPhone 14 tím", "3 (2,153)", "16 (0,432)", "1 (0,266)", "0,037228", "0,9084"],
    ["#91 iPhone 14 tím", "2 (2,181)", "19 (0,425)", "2 (0,264)", "0,036852", "0,8992"],
    ["#206 TCL 20 SE", "1 (3,794)", "1 (0,585)", "40 (0,237)", "0,037787", "0,9220"],
    ["#80 iPhone 14 xanh", "24 (0,020)", "7 (0,466)", "13 (0,253)", "0,033679", "0,8218"],
], widths=[2.8, 2.2, 2.2, 2.2, 1.6, 1.3], size=15, row_h=0.5)
text(s, 0.6, 5.3, 12.1, 1.5, "Ví dụ #81: hạng 6, 4, 5 ở ba kênh cho ba phần điểm; cộng lại rồi chia cho điểm cao nhất có thể (một bài đứng nhất cả ba kênh) để ra 0,9386.",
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
    ["Hệ số của RRF", "60", "Theo bài báo gốc của RRF", "Thử 10, 30, 60, 100: kết quả gần nhau"],
    ["Trọng số kênh trên web", "1; 1; 0,5; 1", "Nhóm đặt trước", "Chưa đo"],
    ["Thưởng/phạt của C1", "0,2; 0,1; 0,8", "Chọn trên validation (tập tổng hợp)", "Bỏ từng phần đều làm kết quả giảm; **cả ba ở mép lưới thử**"],
    ["Ngưỡng của 58 nhu cầu", "ví dụ pin trâu từ 5.000 mAh", "Nhóm đặt theo thông số thực tế", "Chưa đo"],
    ["Trọng số hành vi và giảm dần (gợi ý)", "xem 1, thích 2, lưu 3, nhắn 4; giảm nửa sau 20 sự kiện", "Nhóm đặt trước", "Đo cơ chế bằng người dùng giả lập"],
], widths=[3.2, 2.6, 3.4, 3.3], size=14, row_h=0.65)
text(s, 0.6, 5.6, 12.1, 0.8, "Những tham số ghi \"chưa đo\" là hạn chế: không kết luận được chúng có phải giá trị tốt.", size=16, color=AMBER, bold=True)
s = base("Tổng hợp: đề xuất nào lên web, đề xuất nào bỏ", 27)
table(s, 0.6, 1.4, 12.1, ["Đề xuất", "Kết quả theo tiêu chí đặt trước", "Trên web"], [
    ["**C1** chấm điều kiện mềm", "**Đạt** so với BM25 và hybrid; không hơn lọc cứng chặt", "**Có**"],
    ["**C2** học trọng số các kênh", "**Không đạt**", "Không (trọng số cố định)"],
    ["**C3** gợi ý sản phẩm mới bằng đồ thị", "**Không đạt**: hơn phổ biến, chưa hơn hồ sơ nội dung", "Không (hồ sơ nội dung)"],
    ["**C5** cổng theo ngành", "**Không đạt**", "Không"],
    ["**Co-Guiding** (gợi ý và RAG hỗ trợ nhau)", "Chưa có bằng chứng có ích", "Không"],
], widths=[3.9, 5.2, 3.0], size=16, row_h=0.6)
callout(s, 0.6, 4.6, 12.1, 0.8, "Yêu cầu \"ít nhất hai đề xuất vượt baseline mạnh nhất\" chưa đáp ứng", size=19, color=RED)
bullets(s, 0.6, 5.55, 12.1, 1.6, [
    "Nguyên nhân chính: dữ liệu Amazon rất thưa (trung bình 2 lượt mỗi sản phẩm), nhóm test nhỏ; **không chỉnh tham số trên test** để làm đẹp số",
    "Phần đồ thị và Co-Guiding chỉ là nghiên cứu thử, **web không dùng**; số liệu chi tiết nằm trong quyển báo cáo",
    "**Quyết định:** C1 lên web; hệ gợi ý trên web dùng hồ sơ nội dung",
], size=16, gap=4)

# ------------------------------------------------------------------ CHƯƠNG 3
divider("Chương 3. Hệ thống web", "Yêu cầu, kiến trúc, tích hợp, bảo mật, kiểm thử, demo")
section_name[0] = "Chương 3"
s = base("Chức năng của hệ thống", 28)
picture(s, "so_do/9_chuc_nang_he_thong.png", 0.5, 1.3, 7.3, 5.6)
bullets(s, 8.0, 1.5, 5.0, 5.4, [
    "**Mạng xã hội:** đăng ký OTP, theo dõi, nhóm, bình luận, thả tim, lưu",
    "**Thương mại:** đăng bài, ảnh, đánh dấu đã bán, nhắn tin thời gian thực",
    "**AI:** trợ lý, gợi ý bài trên bảng tin, gợi ý giá, cảnh báo tin",
    "**Quản trị:** khóa người dùng, báo cáo, danh mục, tài liệu tri thức, nhật ký",
], size=17, gap=10)
s = base("Ca sử dụng", None, notes="Ca sử dụng tổng quát và ca sử dụng của trợ lý. Phân tích tĩnh (lớp phân tích) và phân tích động (tuần tự hỏi trợ lý) có trong quyển báo cáo.")
picture(s, "bao_cao/chuong3/uc_tong_quat.png", 0.3, 1.3, 5.9, 5.5)
picture(s, "bao_cao/chuong3/uc_tro_ly.png", 6.3, 1.6, 6.8, 4.7)
text(s, 0.6, 6.95, 5.2, 0.4, "Ca sử dụng tổng quát", size=13, color=MUTED)
text(s, 6.3, 6.35, 6.8, 0.4, "Ca sử dụng của trợ lý", size=13, color=MUTED)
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
s = base("Cơ sở dữ liệu của hệ thống", 31, notes=NOTES.get(31, "") + " Sơ đồ rút gọn các bảng chính của PostgreSQL: users, posts, post_images, categories, brands, product_models, groups, comments, saved_posts, post_reactions, post_sales, knowledge_documents, ai_conversations, ai_turns.")
text(s, 0.4, 1.3, 8.2, 0.4, "Nghiệp vụ: PostgreSQL", size=16, bold=True, color=TEAL)
picture(s, "bao_cao/chuong3/csdl.png", 0.3, 1.8, 8.2, 4.5)
text(s, 8.8, 1.3, 4.2, 0.4, "Dịch vụ AI: SQLite", size=16, bold=True, color=TEAL)
bullets(s, 8.8, 1.8, 4.2, 5.0, [
    "**posts**: bài đăng và thông số",
    "**post_vectors**: vector chữ 384, vector ảnh 512",
    "**post_index_versions**: biết bài nào cần lập lại",
    "**documents**: tài liệu hướng dẫn (BM25)",
    "**events, searches**: hồ sơ sở thích",
    "**sessions**: nhớ điều kiện theo phiên chat",
    "**llm_daily_requests**: hạn mức 300 lượt mỗi ngày",
], size=15, gap=6)
s = base("Tích hợp (1): đồng bộ bài đăng sang dịch vụ AI", 33)
picture(s, "bao_cao/chuong3/tt_dong_bo_chi_muc.png", 0.3, 1.3, 8.4, 5.6)
bullets(s, 8.9, 1.4, 4.1, 5.5, [
    "Sau **commit** mới phát sự kiện; chạy **một luồng nền** (hàng đợi 1.000): đăng bài không chậm vì AI",
    "Bài ẩn, đã bán, nhóm kín, tác giả bị khóa → **xóa** khỏi chỉ mục",
    "Đọc và ghi tuần tự để bản dựng lại không ghi đè sự kiện mới",
    "Lập chỉ mục lại toàn bộ: quản trị viên, 3 lần mỗi giờ",
], size=15, gap=8)
s = base("Tích hợp web và dịch vụ AI: sự kiện, chat, bảng tin, khi AI lỗi", None, notes=NOTES.get(33, ""))
bullets(s, 0.6, 1.5, 12.1, 5.5, [
    "**Sự kiện hành vi:** xem, thích, lưu, nhắn → sau commit → POST /v1/events → hồ sơ sở thích",
    "**Chat:** backend /api/v1/ai/chat (10 lần mỗi phút), phát về từng đoạn; kết quả AI được **lọc lại theo quyền xem**; lưu lượt hội thoại",
    "**Bảng tin:** gọi AI với chờ 0,3 giây kết nối, 0,8 giây đọc; **lưu tạm 60 giây**; mẫu NCCNCCNCCN (4 theo thời gian, 6 gợi ý mỗi 10 bài)",
    "**AI lỗi:** bài vẫn đăng được; bảng tin chỉ còn bài theo thời gian; chat trả lời mẫu",
], size=19, gap=12)
s = base("Tìm kiếm và trợ lý trên web", 34, notes=NOTES.get(34, "") + " " + NOTES.get(36, ""))
bullets(s, 0.6, 1.4, 6.2, 5.6, [
    "**Đoạn chữ của bài:** tiêu đề, hãng, mẫu, dòng thông số, mô tả, ngành",
    "**Bốn kênh:** BM25, chữ, ảnh từ chữ, ảnh gửi",
    "**RRF:** cộng điểm theo hạng của từng kênh, kênh quan trọng hơn nhân nặng hơn",
    "**Phiên chat:** câu ngắn tìm cùng mô tả lượt trước; điều kiện cộng dồn, bỏ được từng nhóm",
    "Sơ đồ luồng: slide \"Luồng của trợ lý\" ở chương 2",
], size=16, gap=8)
callout(s, 7.1, 1.5, 5.8, 1.4, "Mô hình chỉ đề xuất, mã quyết định giữ phần nào", size=19, color=PURPLE)
bullets(s, 7.1, 3.1, 5.8, 2.2, [
    "**Mô hình đọc câu** trả JSON: ngành, hãng, màu, giá, nhu cầu, ý định",
    "**Mã kiểm lại từng trường**; lỗi hoặc quá giờ thì quay về luật",
], size=15, gap=6)
table(s, 7.1, 5.4, 5.8, ["Đọc hiểu 20 câu (300 ô)", "Đúng"], [["Luật viết tay", "288/300"], ["Mô hình đọc trước", "**297/300**"]], widths=[3.8, 2.0], size=14, row_h=0.45)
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
s = base("Hệ gợi ý trên web: sở thích lâu dài", 37)
picture(s, "so_do/4_goi_y_bai.png", 0.4, 1.2, 6.2, 5.9)
bullets(s, 6.8, 1.4, 6.2, 5.6, [
    "**Hồ sơ** = tổng có trọng số vector các bài đã tương tác (xem 1, thích 2, lưu 3, nhắn 4; thêm 5 lần tìm gần nhất)",
    "**Giảm dần:** cứ 20 sự kiện mới hơn thì trọng số giảm một nửa",
    "**Điểm** = độ giống hồ sơ + điểm cộng nhỏ khi cùng loại hàng, gần cấu hình và giá, khớp lần tìm gần đây",
    "**Đa dạng hóa** để danh sách không toàn bài giống nhau; mỗi mẫu máy một bài trước; kèm lý do",
    "Bảng tin mỗi 10 bài: 4 theo thời gian, 6 gợi ý",
], size=15, gap=6)
s = base("Định giá và cảnh báo tin đăng", 38, notes="Gợi ý không lưu vào bài, không tự điền giá; người bán tự quyết. Không đủ thông tin thì không đưa con số. Cảnh báo bằng luật viết tay, không đổi thứ hạng, không ẩn bài.")
picture(s, "so_do/5_goi_y_gia.png", 0.3, 1.3, 6.4, 5.7)
bullets(s, 6.9, 1.4, 6.0, 2.8, [
    "**CatBoost** cho laptop và tai nghe; **trung vị máy tương tự** cho điện thoại",
    "Trả giá, khoảng giá (phân vị 20% - 80% sai số), số tin cùng dòng",
    "Không nhận ra dòng máy hoặc thiếu thông số → **không đưa số**",
    "**Cảnh báo:** số trong tiêu đề ngoài khoảng thường gặp, khác ô thông số, giá lạ",
], size=15, gap=6)
picture(s, "so_do/3_canh_bao.png", 6.9, 4.2, 6.0, 3.0)
s = base("Quản trị", 39)
picture(s, "man_hinh/quan_tri_tai_lieu.png", 0.4, 1.3, 7.6, 5.7)
bullets(s, 8.2, 1.5, 4.8, 5.4, [
    "Khóa, mở khóa người dùng; khóa nhóm",
    "Xử lý hoặc từ chối **báo cáo vi phạm**",
    "Quản lý ngành hàng, hãng, dòng máy",
    "**Tài liệu tri thức** cho trợ lý; lập lại chỉ mục",
    "Thống kê; **nhật ký thao tác** quản trị",
], size=17, gap=10)
s = base("Bảo mật, triển khai và kiểm thử", 40, notes=NOTES.get(40, "") + " " + NOTES.get(41, ""))
text(s, 0.6, 1.3, 6.0, 0.4, "Bảo mật", size=18, bold=True, color=TEAL)
bullets(s, 0.6, 1.8, 6.0, 5.2, [
    "BCrypt; JWT 15 phút; refresh token xoay vòng",
    "OTP hết hạn 5 phút, tối đa 5 lần thử",
    "Giới hạn tốc độ từng thao tác (chat AI 10 lần mỗi phút)",
    "Ảnh: kiểm mã tệp, **bỏ EXIF và GPS**",
    "Dịch vụ AI chỉ nhận yêu cầu có khóa; kết quả AI **lọc lại theo quyền xem**",
    "**Chưa** kiểm thử xâm nhập độc lập",
], size=15, gap=7)
text(s, 6.9, 1.3, 6.0, 0.4, "Triển khai và kiểm thử", size=18, bold=True, color=TEAL)
text(s, 6.9, 1.8, 6.0, 0.9, "Windows 10, không GPU, Docker Desktop; docker compose up -d --build; dữ liệu demo 125 bài", size=13, color=MUTED)
table(s, 6.9, 2.8, 6.0, ["Phần", "Kết quả"], [
    ["Máy chủ nghiệp vụ (JUnit)", "**244 bài đạt**"],
    ["Dịch vụ AI (unittest)", "**157 bài đạt**"],
    ["Hệ thống đầu cuối", "**10/10 kịch bản**"],
    ["Giao diện", "Biên dịch được; chưa kiểm thử tự động"],
], widths=[3.2, 2.8], size=14, row_h=0.6)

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
text(s, 6.8, 6.4, 6.2, 0.7, "Bảng tin trộn bài gợi ý, gắn nhãn \"Gợi ý cho bạn\" kèm lý do", size=14, color=MUTED)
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
    "Câu hỏi thử là tổng hợp; nhãn người do hai thành viên nhóm chấm (kappa 0,68), chưa có người chấm ngoài nhóm",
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
    ["**RQ2** Gợi ý", "Mô hình đồ thị (C3, C5) **không đạt**; web dùng hồ sơ nội dung, mới đo cơ chế bằng người dùng giả lập; nguyên nhân chính là dữ liệu thưa"],
    ["**RQ3** Hệ thống", "Dịch vụ AI tách riêng; kết quả lọc lại theo quyền xem; ba trạng thái từng ràng buộc; 33/33 câu qua kiểm tra; tìm kiếm trung vị 0,17 - 0,25 giây"],
], widths=[2.4, 9.9], size=16, row_h=0.9)
callout(s, 0.5, 5.2, 12.3, 1.4, "Đóng góp: pipeline liền mạch và cách xử lý thiếu thông tin: không bịa, nói rõ giá trị lấy từ bài, từ danh mục hãng, hay chưa rõ", size=19, color=NAVY)
s = base("Hướng phát triển, tái lập và mã nguồn", 52, notes="Mã nguồn: https://github.com/levando710/social-commerce-electronics-ai (nhánh main). Notebook: docs/kaggle_demo. Hình: docs/hinh. Kết quả đo: webapp/docs/ket_qua. Lệnh chạy lại: webapp/docs/DANH_GIA_THUC_NGHIEM.md.")
text(s, 0.6, 1.45, 5.9, 0.4, "Hướng phát triển", size=20, bold=True, color=TEAL)
bullets(s, 0.6, 1.95, 5.9, 5.0, [
    "Người chấm **ngoài nhóm** và bộ câu hỏi lớn hơn",
    "Thêm mô hình chấm thứ hai của nhà cung cấp khác",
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


divider("Dự phòng", "Các slide chi tiết, chỉ mở khi cô hỏi")
section_name[0] = "Dự phòng"
s = base("Cấu trúc dự án", None, notes="Dự án có ba phần: web (frontend, backend, dịch vụ AI), mã nghiên cứu rag/ và mã định giá pricing/. Phần AI trên web dùng lại kết quả nghiên cứu: cùng bộ mã hóa, cùng công thức C1.")
table(s, 0.5, 1.4, 12.3, ["Thư mục", "Nội dung"], [
    ["webapp/frontend", "React 18 + Vite; trang Feed, Search, AiAssistant, PostForm, Messages, Groups, Admin"],
    ["webapp/backend", "Spring Boot: auth, user, social, group, post, feed, comment, messaging, notification, rating, report, ai, admin, catalog, upload, common"],
    ["webapp/ai-service", "search/, assistant/, recommend/, listing/, config/, main.py, store.py, settings.py"],
    ["rag/, pricing/", "Mã nghiên cứu (rag/src/phone_assistant) và mã định giá (pricing/src/phone_pricing)"],
    ["docs/", "Báo cáo, hình (docs/hinh), notebook Kaggle (docs/kaggle_demo), slide (docs/slide)"],
], widths=[2.8, 9.5], size=15, row_h=0.7, bold_first=True)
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
s = base("Tích hợp (3): tuần tự chat từ giao diện đến dịch vụ AI", None, notes="Tuần tự của luồng chat ở pha thiết kế: giao diện gọi backend, backend gọi dịch vụ AI qua API nội bộ có khóa, kết quả được lọc theo quyền xem, phát về từng đoạn và lưu lượt hội thoại.")
picture(s, "bao_cao/chuong3/tt_chat_thiet_ke.png", 0.4, 1.3, 12.5, 5.7)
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

# ---- tinh gọn: các slide chi tiết chuyển xuống cuối (phần dự phòng), đánh lại số trang
DU_PHONG = ["Từ tên đề tài suy ra", "Hướng tiếp cận liên quan", "Kiến trúc tổng quát: offline", "Chuẩn bị offline",
            "Quy tắc thực nghiệm", "C1: kết quả đầy đủ", "Trọng số các kênh", "Truy vấn tiếng Việt",
            "Luồng của trợ lý", "Ví dụ xuyên suốt (1)", "Ví dụ xuyên suốt (2)", "Tham số: chọn", "Phân tích động",
            "Cơ sở dữ liệu của hệ thống", "Tích hợp (1)", "Quản trị", "Demo (3)", "Hiểu câu hỏi: luật"]


def _title(slide):
    for sh in slide.shapes:
        if sh.has_text_frame and abs(sh.top - Inches(0.55)) < Inches(0.05):
            return sh.text_frame.text
    return ""


_ids = list(prs.slides._sldIdLst)
_moved = [i for i, sl in zip(_ids, prs.slides) if any(_title(sl).startswith(x) for x in DU_PHONG)]
for i in _moved:
    prs.slides._sldIdLst.remove(i)
    prs.slides._sldIdLst.append(i)
for n, sl in enumerate(prs.slides, start=1):
    for sh in sl.shapes:
        if sh.has_text_frame and abs(sh.left - Inches(12.2)) < Inches(0.05) and abs(sh.top - Inches(7.1)) < Inches(0.05):
            sh.text_frame.paragraphs[0].runs[0].text = str(n)

try:
    prs.save(OUT)
except PermissionError:  # tệp đang mở trong PowerPoint: lưu ra tệp bên cạnh
    OUT = OUT.with_name(OUT.stem + "_moi.pptx")
    prs.save(OUT)
print("đã lưu", OUT, len(prs.slides), "slide")
