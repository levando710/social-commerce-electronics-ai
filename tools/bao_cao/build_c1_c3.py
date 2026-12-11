"""Condense Chapter 1, bring Chapter 3 and the conclusion in line with the current web platform.

Input is the report with the condensed Chapter 2 (a temporary file made by build_report.py). Edits work on elements captured
before any change, so the indices below are the ones printed by the element dump of the input file.
"""
import copy
import struct
import sys
from pathlib import Path

import docx
from docx.oxml.ns import qn

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_ch2 import W, add_runs, run_props, text_of, is_h1, set_paragraph_text  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SO_DO = ROOT / "docs/hinh/so_do"
DRAWIO = ROOT / "docs/hinh/bao_cao/chuong3/drawio"
WP = "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


def chapter(body, title):
    children = list(body)
    start = next(i for i, el in enumerate(children) if is_h1(el) and title in text_of(el).upper())
    end = next(i for i, el in enumerate(children) if i > start and is_h1(el))
    return children[start:end]


def set_text(p, text, subscripts=False):
    # Take the look of a plain run; labels are marked with **...** in the new text.
    plain = [r for r in p.findall(W + "r") if r.find(f"{W}rPr/{W}b") is None and r.find(f"{W}rPr/{W}vertAlign") is None]
    source = plain[0] if plain else p.find(W + "r")
    rpr = copy.deepcopy(source.find(W + "rPr")) if source is not None and source.find(W + "rPr") is not None else None
    if rpr is not None:
        for tag in ("b", "bCs", "vertAlign"):
            for el in rpr.findall(W + tag):
                rpr.remove(el)
    for child in list(p):
        if child.tag != W + "pPr":
            p.remove(child)
    add_runs(p, text.replace("\\_", ""), rpr, subscripts)


def replace(p, old, new):
    for t in p.iter(W + "t"):
        if t.text and old in t.text:
            t.text = t.text.replace(old, new)
            return
    sys.exit(f"not found in one run: {old!r} in {text_of(p)[:80]!r}")


def cell(tbl, row, col, text):
    tc = tbl.findall(W + "tr")[row].findall(W + "tc")[col]
    ps = tc.findall(W + "p")
    for extra in ps[1:]:
        tc.remove(extra)
    set_paragraph_text(ps[0], text)


def add_row(tbl, after, cells):
    trs = tbl.findall(W + "tr")
    tr = copy.deepcopy(trs[after if after > 0 else 1])
    for tc, value in zip(tr.findall(W + "tc"), cells):
        ps = tc.findall(W + "p")
        for extra in ps[1:]:
            tc.remove(extra)
        set_paragraph_text(ps[0], value)
    trs[after].addnext(tr)


def delete_rows(tbl, rows):
    trs = tbl.findall(W + "tr")
    for n in rows:
        tbl.remove(trs[n])


def png_size(path):
    data = Path(path).read_bytes()[:24]
    return struct.unpack(">II", data[16:24])


TEXT_WIDTH = None
MAX_HEIGHT = 7560000  # 21 cm in EMU


def fit(drawing_p, path, full_width=False):
    width, height = png_size(path)
    extent = drawing_p.find(f".//{WP}extent")
    cx = TEXT_WIDTH if full_width else int(extent.get("cx"))
    cy = int(cx * height / width)
    if cy > MAX_HEIGHT:  # tall figures keep to about two thirds of a page
        cx, cy = int(MAX_HEIGHT * width / height), MAX_HEIGHT
    extent.set("cx", str(cx))
    extent.set("cy", str(cy))
    for ext in drawing_p.iter(A + "ext"):
        if ext.get("cx") is not None:
            ext.set("cx", str(cx))
            ext.set("cy", str(cy))


def swap_image(doc, drawing_p, path):
    blip = drawing_p.find(f".//{A}blip")
    part = doc.part.related_parts[blip.get(R + "embed")]
    part._blob = Path(path).read_bytes()
    fit(drawing_p, path, full_width=True)


def new_image(doc, template_p, path, next_id):
    p = copy.deepcopy(template_p)
    rid, _ = doc.part.get_or_add_image(str(path))
    p.find(f".//{A}blip").set(R + "embed", rid)
    for doc_pr in p.iter(WP + "docPr"):
        doc_pr.set("id", str(next_id))
        doc_pr.set("name", f"Picture {next_id}")
    fit(p, path, full_width=True)
    return p


def new_caption(template, text):
    p = copy.deepcopy(template)
    for b in list(p.iter(W + "bookmarkStart")) + list(p.iter(W + "bookmarkEnd")):
        b.getparent().remove(b)
    for instr in p.iter(W + "instrText"):
        instr.text = (instr.text or "").replace("\\r 1 ", "")
    field = p.find(W + "fldSimple")
    if field is not None:
        field.set(W + "instr", field.get(W + "instr").replace("\\r 1 ", ""))
    texts = [t for t in p.iter(W + "t")]
    last = texts[-1]
    for t in texts:
        if t is not last and t.getparent().getparent() is p and t.text and not t.text.startswith(("Hình", "Bảng")) \
                and not t.text.strip().isdigit():
            t.getparent().getparent().remove(t.getparent())
    last.text = " " + text
    last.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    return p


def paragraph_like(template, text, subscripts=False):
    p = copy.deepcopy(template)
    set_text(p, text, subscripts)
    return p


def table_like(template, rows):
    tbl = copy.deepcopy(template)
    trs = tbl.findall(W + "tr")
    head, body = trs[0], trs[1]
    for tr in trs:
        tbl.remove(tr)
    for n, cells in enumerate(rows):
        tr = copy.deepcopy(head if n == 0 else body)
        for tc, value in zip(tr.findall(W + "tc"), cells):
            ps = tc.findall(W + "p")
            for extra in ps[1:]:
                tc.remove(extra)
            set_paragraph_text(ps[0], value)
        tbl.append(tr)
    return tbl


def insert_after(anchor, elements):
    for el in reversed(elements):
        anchor.addnext(el)


def remove(*elements):
    for el in elements:
        el.getparent().remove(el)


# ---------------------------------------------------------------------------------------------- Chapter 1
C1_TEXT = {
    3: "Nền tảng mạng xã hội thương mại kết hợp khám phá nội dung, trao đổi trải nghiệm và mua bán. Với thiết bị "
       "điện tử, người mua thường nêu cùng lúc thông số, mục đích dùng và cảm nhận, ví dụ \"điện thoại chơi game, "
       "bộ nhớ 256GB, pin tốt\". Chỉ so khớp từ khóa thì khó xử lý đủ các yêu cầu này. Dữ liệu sản phẩm có hai lớp: "
       "thông số cứng (hard specs) như RAM, bộ nhớ, dung lượng pin, và trải nghiệm (soft experiences) như đánh giá, "
       "mô tả sử dụng. Hai lớp bổ sung cho nhau nhưng không thay thế nhau: lời khen \"máy chạy nhanh\" không cho biết "
       "RAM bao nhiêu, còn thông số người bán nhập có thể sai hoặc thiếu.",
    5: "Ảnh cho biết ngoại hình và màu sắc. Ảnh catalog chỉ mô tả mẫu máy chuẩn, ảnh bài đăng mới mô tả đúng chiếc "
       "máy được bán; không ảnh nào cho biết sức khỏe pin hay lịch sử sửa chữa. Vì vậy ảnh được dùng để tìm và minh "
       "họa, không dùng để xác minh thông số.",
    6: "Hệ thống còn phải hiểu người hỏi. Lịch sử tương tác phản ánh sở thích lâu dài, nhưng nhu cầu của lần hỏi hiện "
       "tại có thể khác: người hay xem máy cấu hình cao vẫn có thể tìm một máy rẻ cho người thân. Khi yêu cầu nói rõ "
       "mâu thuẫn với lịch sử, yêu cầu nói rõ được ưu tiên. Hệ gợi ý hội thoại cho người dùng nêu và sửa yêu cầu bằng "
       "lời qua nhiều lượt, nên nắm nhu cầu hiện tại tốt hơn gợi ý chỉ dựa trên lịch sử [1], [2].",
    7: "Từ đó, nền tảng cần ba khả năng: (1) tìm sản phẩm và bằng chứng liên quan; (2) xếp hạng hợp với người dùng và "
       "yêu cầu hiện tại; (3) trả lời có thể đối chiếu với nguồn. Mỗi khả năng được đo riêng, thay vì chỉ xem câu trả "
       "lời có trôi chảy hay không. Mục 1.2 viết ba khả năng này thành bài toán có đầu vào, đầu ra và mục tiêu đo.",
    19: "1. **Hiểu câu hỏi:** (q_t, H_t) → (C_t, P_t). Mô hình ngôn ngữ đọc câu hỏi trước, bộ luật làm dự phòng; nhu cầu "
        "quen thuộc như \"chơi game\" được đổi thành điều kiện thông số. Ràng buộc cộng dồn qua các lượt; lượt mới ghi "
        "đè ràng buộc cùng tên.",
    20: "2. **Truy hồi:** (q_t, D) → K_t bằng các kênh từ khóa, vector văn bản, vector ảnh và ảnh người mua gửi (khi có).",
    31: "**Ví dụ có số liệu.** Đây là một lượt chạy thật trên nền tảng với dữ liệu minh họa, dùng bộ hệ số trước thực nghiệm "
        "chọn hệ số (chi tiết ở mục 2.3.4; bộ hệ số hiện tại ở Bảng 2.17):",
    35: "Bài #81 \"iPhone 14 128GB tím, zin 100%\" đứng hạng 6, 4 và 5 ở ba kênh từ khóa, văn bản, ảnh. Điểm RRF "
        "(k_0 = 60, trọng số 1; 1; 0,5) là 1/66 + 1/64 + 0,5/65 = 0,038469; chia cho điểm tối đa 2,5/61 = 0,040984 "
        "được 0,9386. Cả ba ràng buộc thỏa (a = 0,2), nên điểm cuối là 0,9386 + 3 × 0,2 = 1,5386.",
    45: "Trong các thí nghiệm, bộ mã hóa văn bản, bộ mã hóa ảnh và mô hình ngôn ngữ dùng bản có sẵn, không huấn luyện "
        "lại. Phần được học hoặc chọn trên dữ liệu là mô hình gợi ý đồ thị (vector của người dùng, sản phẩm và thông "
        "số) và các hệ số xếp hạng. Nhờ đó, khi so các phương án, nền biểu diễn đầu vào không đổi.",
    49: "Sentence-BERT tạo vector cho câu để so khớp theo nghĩa [4]; nội dung và câu hỏi được mã hóa trước rồi so bằng "
        "cosine. Cách này bắt được các cách nói khác nhau, nhưng có thể coi hai cấu hình gần nghĩa là như nhau, ví dụ "
        "RAM 8GB và 16GB.",
    50: "CLIP học sự tương ứng giữa ảnh và chữ [5]. Câu hỏi được mã hóa bằng nhánh chữ của CLIP rồi so với vector ảnh "
        "trong cùng không gian. Cách này hợp với đặc điểm nhìn thấy được như màu, kiểu dáng; RAM hay sức khỏe pin vẫn "
        "phải lấy từ dữ liệu có cấu trúc.",
    52: "Một số hướng mới giữ nhiều vector cho mỗi ảnh trang tài liệu để không mất chi tiết bố cục, như ColPali [7], "
        "hoặc dùng mô hình đa phương thức sinh thêm trường chữ lúc lập chỉ mục rồi tìm bằng BM25F, như MIDR [8]. Các "
        "hướng này cần chỉ mục và cách tính điểm khác với danh mục sản phẩm, nên đồ án chỉ tham khảo, không dùng làm "
        "baseline.",
    56: "RAG đưa tài liệu tìm được vào ngữ cảnh để mô hình sinh câu trả lời dựa trên nguồn [10]. Trong RAG đa phương "
        "thức (MRAG), bằng chứng có thể là chữ, ảnh hoặc loại khác. Khảo sát của Mei và cộng sự chia MRAG thành các "
        "bước truy hồi, tổ chức ngữ cảnh, sinh và đánh giá [6]; cách chia này hợp với việc đo riêng chất lượng lấy "
        "bằng chứng và chất lượng dùng bằng chứng.",
    57: "VisRAG [11] và M3DocRAG [12] truy hồi trực tiếp trên ảnh trang tài liệu; VISOR [13] tìm lặp nhiều bước và dùng "
        "học tăng cường để chọn hành động. Các hướng này cho thấy đổi mọi thứ thành chữ có thể làm mất thông tin hình "
        "ảnh, nhưng chúng làm trên tài liệu, không phải tư vấn sản phẩm. Đồ án dùng cách đơn giản hơn: tìm một lần rồi "
        "sinh một câu trả lời.",
    63: "GRE-MC bù phương thức bị thiếu bằng cách tìm đồ thị con liên quan rồi kết hợp bằng graph transformer [19]. Đồ "
        "án chỉ đánh dấu ảnh thiếu bằng mặt nạ, chưa bù nội dung ảnh.",
    75: "Nếu nhãn liên quan được suy từ cùng quy tắc với bộ lọc của hệ thống, điểm cao chỉ phản ánh sự nhất quán với "
        "chính quy tắc đó. Hội thoại mô phỏng cũng có thể làm lộ sản phẩm đích nếu đưa mô tả mục tiêu hay các lượt sau "
        "vào đầu vào. Đồ án kiểm soát các rủi ro này bằng cách chia dữ liệu, giới hạn trường đầu vào và đối chiếu danh "
        "sách tệp. Với hệ gợi ý, chia theo thời gian của từng người dùng thay vì một mốc chung vẫn có thể để mô hình "
        "học từ tương tác xảy ra sau thời điểm dự đoán [21]. Khi dùng mô hình ngôn ngữ làm người chấm, thiên lệch của "
        "người chấm tự động là một rủi ro nữa [22].",
    91: "Thí nghiệm Co-Guiding và học kết hợp (mục 2.6) được giữ làm khảo sát nền, kể cả kết quả âm.",
    96: "**Dữ liệu:** Amazon Reviews 2023 (công khai) cho thực nghiệm; truy vấn và hội thoại mô phỏng do mô hình ngôn ngữ "
        "tạo. Nền tảng web chạy trên dữ liệu minh họa. Không có dữ liệu người dùng thật.",
    99: "Đồ án đề xuất và đánh giá bốn cải tiến: C1 chấm ràng buộc mềm, C2 trọng số hợp nhất theo câu hỏi, C3 ánh xạ "
        "nội dung sang vector đồ thị cho sản phẩm mới và C5 cổng trọng số phương thức theo ngành hàng (mục 2.7). Đồ án "
        "cũng xây dựng nền tảng mạng xã hội thương mại tích hợp truy hồi, kiểm ràng buộc, sinh câu trả lời và gợi ý "
        "(Chương 3).",
    100: "Đóng góp không chỉ là điểm số đạt được mà còn gồm các kết quả âm có phân tích nguyên nhân, giao thức đánh giá "
         "ghi trước và hiện vật để chạy lại. Mức ủng hộ từng giả thuyết được kết luận ở Chương 2.",
    107: "Chương 1 đã xác định bài toán tư vấn hội thoại đa phương thức: từ câu hỏi, lịch sử và dữ liệu bài đăng, hệ "
         "thống phải trả về danh sách bài, bằng chứng, câu trả lời và các điều chưa xác định. Khảo sát cho thấy truy "
         "hồi, gợi ý và sinh có bằng chứng mỗi phần giải quyết một khía cạnh và đều có giới hạn khi áp dụng cho đồ "
         "điện tử; Bảng 1.2 nối các giới hạn đó với bốn đề xuất. Chương 2 trình bày phương pháp và thực nghiệm để trả "
         "lời RQ1, RQ2; Chương 3 trả lời RQ3 bằng nền tảng web.",
}
C1_DELETE = [4, 14, 33, 36, 37, 40, 53, 58, 101]


def chapter1(c1):
    for k, text in C1_TEXT.items():
        set_text(c1[k], text, subscripts=True)
    delete_rows(c1[104], [8, 9])  # "đóng băng", "tách gradient" are no longer used
    remove(*[c1[k] for k in C1_DELETE])


# ---------------------------------------------------------------------------------------------- Chapter 3
C3_TEXT = {
    77: "Hình 3.11 là pipeline của trợ lý. Lời chào, cảm ơn hoặc câu hỏi trợ lý làm được gì nhận câu trả lời cố định. "
        "Các tin nhắn còn lại được mô hình ngôn ngữ đọc trước; kết quả cho biết tin nhắn là câu hỏi cách làm (đi tra "
        "tài liệu hướng dẫn) hay yêu cầu tìm hàng (đi vào luồng tìm bài dưới đây).",
    80: "1. Hiểu câu hỏi. Khi có khóa, mô hình ngôn ngữ đóng gói câu hỏi thành điều kiện (ngành hàng, thương hiệu, giá, "
        "RAM, bộ nhớ, sức khỏe pin, cỡ màn hình, màu, kết nối, chống ồn), mã nhu cầu và một câu tìm ngắn. Mã kiểm lại "
        "từng trường: hãng và màu phải có trong câu hỏi, số phải hợp lý, mã nhu cầu phải có trong danh sách; trường "
        "không đạt bị bỏ. Khi mô hình tắt, lỗi, quá 6 giây hoặc hết hạn mức ngày, bộ luật đảm nhận việc này.",
    81: "2. Nhu cầu và mẫu máy. Tệp needs.json ghi 58 nhu cầu thường gặp (chơi game, pin trâu, chụp ảnh, chống ồn...) "
        "và điều kiện thông số tương ứng; điều kiện người mua tự nêu không bị ghi đè. Danh mục 189 mẫu máy (107 điện "
        "thoại, 38 laptop, 44 tai nghe) lưu thông số hãng công bố kèm nguồn; bài không ghi thông số thì lấy theo mẫu "
        "máy, và câu trả lời phải nói rõ \"theo thông số hãng\". Ngành hàng là điều kiện cứng; các điều kiện còn lại "
        "là mềm.",
    82: "3. Bốn kênh: BM25 trên văn bản bỏ dấu; vector văn bản; vector ảnh theo chữ; và ảnh người mua gửi, so với mọi "
        "ảnh bài đăng (chỉ khi có ảnh). Thông số người bán điền được ghép thành một dòng chữ để BM25 và bộ mã hóa đọc "
        "được.",
    83: "4. Hợp nhất bằng RRF theo công thức (2.1), rồi cộng trừ điểm theo trạng thái ràng buộc theo công thức (2.2) "
        "của đề xuất C1. Phiên bản xếp hạng 1.12.0 dùng k0 = 100; trọng số kênh 2 (BM25), 0,25 (văn bản), 0,25 (ảnh "
        "theo chữ) và 4 (ảnh người mua gửi); a = 0,8; b = 0,2; c = 3,2; BM25 với k1 = 1,2 và b = 0,9. Kênh ảnh theo "
        "chữ giúp câu hỏi chỉ có chữ vẫn xét được ảnh tin đăng, như màu hay ngoại hình, và có ảnh để trích dẫn.",
    85: "Các hệ số này được chọn bằng thực nghiệm web_coefficients_v1 (mục 2.8, Bảng 2.17): chọn trên validation gồm "
        "câu hỏi tiếng Việt, kiểm một lần trên test và hiệu chỉnh Holm. So với bộ cũ (k0 = 60; trọng số 1; 1; 0,5; "
        "a, b, c = 0,2; 0,1; 0,8), NDCG@10 trên 780 câu test tiếng Việt tăng từ 0,2031 lên 0,2272 (p Holm 0,0004). "
        "Tăng trọng số ảnh người mua gửi từ 1 lên 4 làm NDCG@10 trên 735 câu có ảnh tăng từ 0,3129 lên 0,3994 "
        "(p Holm < 0,0001). Riêng kênh ảnh theo chữ, thực nghiệm chọn 0; sàn giữ 0,25 vì phân tích bổ sung không "
        "thấy khác biệt có ý nghĩa (NDCG@10 test tiếng Việt 0,2272 → 0,2217, p 0,12).",
    86: "Câu hỏi và danh mục của thực nghiệm này được dịch từ dữ liệu Amazon sang tiếng Việt, không phải bài đăng thật "
        "của sàn. Vì vậy số đo trên cho biết bộ hệ số mới tốt hơn bộ cũ trên dữ liệu thử, chưa phải chất lượng trên sàn.",
    87: "**Ràng buộc qua các lượt hội thoại.** Lượt sau ghi đè ràng buộc cùng tên. Mô hình ngôn ngữ được xem các điều kiện "
        "đang áp dụng và cho biết người mua muốn bỏ hết (đổi ý) hay chỉ bỏ vài điều kiện, ví dụ \"bỏ tiêu chí chơi "
        "game\" mà vẫn giữ giá. Khi đổi sang ngành hàng khác, sàn giữ ngân sách và bỏ các ràng buộc còn lại. Câu ngắn chỉ "
        "thêm điều kiện, như \"dưới 15 triệu thôi\", được tìm cùng phần mô tả của câu trước.",
    89: "Quản trị viên nạp tài liệu hướng dẫn dạng văn bản (bộ kèm theo gồm 13 tài liệu). Dịch vụ AI cắt mỗi tài liệu "
        "theo đề mục thành đoạn không quá 900 ký tự và chọn đoạn bằng BM25. Khi mô hình ngôn ngữ xếp tin nhắn là câu "
        "hỏi cách làm, mô hình viết câu trả lời từ các đoạn tìm được và ghi tên tài liệu nguồn. Khi mô hình tắt, tin "
        "nhắn được xem là câu hỏi cách làm nếu có các cụm như \"cách\", \"hướng dẫn\", \"lưu ý\" và không nêu ngân "
        "sách; trợ lý trích nguyên đoạn tốt nhất. Danh sách từ và ngưỡng do nhóm đặt, chưa được đánh giá riêng.",
    93: "Hồ sơ người dùng là trung bình có trọng số vector nội dung (chữ và ảnh, tỉ lệ 0,5 và 0,5) của tối đa 50 bài "
        "đã quan tâm. Hành vi cũ nhẹ dần: trọng số giảm một nửa sau mỗi 20 sự kiện mới hơn. Độ gần cấu hình và giá so "
        "RAM, bộ nhớ, giá, bậc chip, kiểu kết nối và chống ồn. Bài đã xem, đã thả tim, đã lưu, đã nhắn và bài của chính "
        "người dùng bị loại. Sau khi chấm, danh sách được đa dạng hóa theo MMR: chọn dần từng bài, mỗi bài lấy 70% "
        "điểm theo độ phù hợp trừ 30% theo độ giống với các bài đã chọn; bài cùng mẫu máy chỉ giữ một ở đầu. Chưa có "
        "lịch sử và chưa tìm gì thì hiển thị bài mới nhất.",
    94: "Tỉ lệ chữ và ảnh 0,5 lấy từ thí nghiệm ở Chương 2. Thực nghiệm web_coefficients_v1 có thử một bộ hệ số gợi ý "
        "mới: bộ này hơn bộ cũ trên Amazon nhưng không hơn trên RetailRocket (p Holm = 1), nên sàn giữ bộ cũ. Các trọng "
        "số còn lại do nhóm đặt; cơ chế giảm dần và đa dạng hóa được kiểm bằng mô phỏng ở mục 3.5.3.",
    95: "**Trộn gợi ý vào bảng tin.** Với người đã đăng nhập, trang đầu gọi dịch vụ AI một lần và giữ tối đa 30 bài gợi ý "
        "hợp lệ. Một trang 10 mục theo mẫu N C C N C C N C C N, trong đó N là bài theo thời gian và C là bài gợi ý; hết "
        "gợi ý thì ô đó lấy bài thường (Hình 3.12). Hàng đợi được lưu trong con trỏ phân trang nên trang sau không gọi "
        "lại dịch vụ AI; mỗi bài xuất hiện đúng một lần và bài được gợi ý ghi rõ lý do. Dịch vụ AI chậm hoặc lỗi thì "
        "bảng tin trở về thứ tự thời gian.",
    107: "Tin phụ kiện, máy hỏng, cần mua, nghi hàng giả và giá bất thường bị loại và ghi lý do; các cụm ghi giá trong "
         "tiêu đề và mô tả được xóa để mô hình không đọc được nhãn. Đặc trưng chỉ lấy từ những gì biểu mẫu đăng bài "
         "có. Dữ liệu chia 70/15/15 theo nhóm tin gần trùng; tám cấu hình CatBoost được so với mốc trung vị giá của "
         "máy tương tự, chọn trên validation, test đọc một lần. Ngưỡng đưa vào sàn được ghi trước (price_listing_v1): "
         "sai số phần trăm trung vị trên test không quá 25% với laptop và điện thoại, 35% với tai nghe, và không thua "
         "mốc. Khoảng giá lấy từ sai số trên validation. Sàn luôn đưa giá, kèm danh sách thông số còn thiếu và cảnh báo "
         "độ tin cậy (mục 3.5.5 giải thích vì sao bỏ cổng từ chối của bản trước).",
    111: "**Gọi mô hình ngôn ngữ.** Sàn gọi một API tương thích OpenAI khi có khóa và tên mô hình trong biến môi trường; "
         "bản chạy thử đã cấu hình nhà cung cấp thật. Mỗi tin nhắn tốn tối đa hai lượt gọi: đọc câu hỏi và viết câu trả "
         "lời; hạn mức chung mặc định là 200 lượt mỗi ngày. Khi viết câu trả lời, mô hình chỉ nhận câu hỏi cùng bằng "
         "chứng, trạng thái ràng buộc và cảnh báo của tối đa ba bài; không gửi ảnh, mã người dùng hay lịch sử hội "
         "thoại. Nội dung bài và câu hỏi được coi là dữ liệu không tin cậy. Câu trả lời phải trích ít nhất một bài đã "
         "gửi, không chứa đường dẫn và được kiểm xong mới hiển thị; không đạt thì dùng câu trả lời theo mẫu. Câu hỏi "
         "của người mua được gửi tới nhà cung cấp bên ngoài.",
    117: "Mô hình gợi ý ở Chương 2 học trên người dùng và sản phẩm của Amazon Reviews, không phải trên người dùng và bài "
         "đăng của sàn, nên không dùng trực tiếp được vector đã học. Bản trước có thử suy vector bài đăng từ nội dung "
         "theo hướng C3 và dành 3 trong 10 ô bảng tin cho mô hình đồ thị. Đo trên validation của Amazon, cách ghép này "
         "cho HR@10 0,201%, thấp hơn hồ sơ nội dung (0,243%), vì lợi thế của mô hình nằm ở vector đã học cho từng "
         "người dùng và sản phẩm cũ. Vì vậy phần này đã được gỡ khỏi sàn.",
    125: "Thả tim (PostReaction) và tài liệu hướng dẫn (KnowledgeDocument) được bổ sung sau; như các lớp có ghi tên "
         "bảng khác, chúng được truy cập bằng câu lệnh SQL trên bảng post_reactions và knowledge_documents.",
    137:"Dữ liệu minh họa gồm 30 tài khoản và 150 bài do DemoDataSeeder tạo; ảnh được thay bằng ảnh sản phẩm bằng "
         "webapp/scripts/refresh_demo_photos.py (ảnh quảng cáo từ metadata Amazon Reviews 2023 và trang nhà sản xuất, "
         "chỉ dùng cho dữ liệu minh họa trên máy). Chỉ mục AI có 125 bài công khai đang bán (53 điện thoại, 48 laptop, "
         "24 tai nghe) và 13 tài liệu hướng dẫn.",
    143: "Chạy trên hệ thống thật với tài khoản demo bằng webapp/scripts/e2e_check.py. 10 ca trong bảng dưới được chạy "
         "qua API (phiên bản xếp hạng 1.11.0, có mô hình ngôn ngữ, ngày 11/12/2026) và đều đạt.",
    147: "Trong quá trình thử, các lỗi sau đã được phát hiện và sửa: yêu cầu màu không được hiểu nên bài sai màu vẫn "
         "được gắn \"đã xác minh\"; cảnh báo nhầm khi tiêu đề làm tròn cỡ màn hình; bảng tin tải trang đầu hai lần nên "
         "lặp bài; ngân sách viết \"5tr5\" hoặc \"15 củ\" bị bỏ qua; đổi ngành hàng trong hội thoại vẫn giữ RAM và hãng "
         "của ngành cũ; gợi ý lặp lại bài vừa xem; chữ \"chọn\" trong \"không cần chọn mấy máy đó nữa\" bị hiểu nhầm "
         "là câu hỏi hướng dẫn.",
    150: "Đánh giá gồm năm phần: hiệu năng đáp ứng; gợi ý cá nhân hóa (mô phỏng người dùng giả lập); hiểu câu hỏi và "
         "kiểm tra câu trả lời của mô hình ngôn ngữ; độ phủ của danh mục mẫu máy; sai số của gợi ý giá. Dữ liệu là kho "
         "minh họa 125 bài, nên kết quả cho thấy cơ chế hoạt động, chưa phải chất lượng với người dùng thật.",
    152: "Đo qua API của máy chủ nghiệp vụ ngày 11/12/2026 trên bản 1.11.0: 5 câu hỏi, mỗi câu 5 lượt tìm, chỉ mục 125 "
         "bài, sau khi mô hình đã nạp. Thời gian một lượt trò chuyện đầy đủ, gồm hai lần gọi mô hình ngôn ngữ, được đo "
         "riêng ngày 05/12/2026 trên 18 yêu cầu.",
    156: "Đây là số đo trên một máy với dữ liệu nhỏ, chưa phải kiểm thử tải. Thời gian tìm kiếm dao động giữa các lần "
         "đo vì máy chạy việc khác (các lần đo trước có trung vị từ 0,09 đến 0,25 giây). BM25 và so khớp vector đang "
         "quét toàn bộ chỉ mục, nên thời gian tăng gần tuyến tính theo số bài; dữ liệu lớn cần chỉ mục đảo và chỉ mục "
         "vector xấp xỉ. Thời gian trò chuyện phụ thuộc chủ yếu vào mạng và nhà cung cấp mô hình.",
    158: "Sàn chưa có người dùng thật, nên chưa đo được gợi ý có đúng ý người dùng hay không. Để kiểm hai cơ chế giảm "
         "dần hành vi cũ và đa dạng hóa, nhóm mô phỏng người dùng giả lập bằng webapp/scripts/simulate_recommendation.py "
         "trên bản sao kho 125 bài. Mỗi \"khẩu vị\" là một ngành hàng cộng một dải giá. Kịch bản ổn định: 9 hành vi "
         "cùng một khẩu vị và 1 hành vi nhiễu, cần tìm 4 bài khác của khẩu vị đó. Kịch bản đổi sở thích: 12 hành vi "
         "của khẩu vị A rồi 5 hành vi của khẩu vị B, cần tìm 4 bài của B. Mỗi kịch bản có 300 người (5 hạt ngẫu nhiên "
         "× 60 người). Chỉ số là Hit@10: tỷ lệ người có ít nhất một bài đúng trong 10 bài gợi ý.",
    159: "Khi sở thích đổi, giảm dần hành vi cũ làm Hit@10 tăng +0,067 (khoảng tin cậy 95% [+0,037; +0,097]); khi sở "
         "thích ổn định thì gần như không đổi (−0,003). Đa dạng hóa chỉ tăng độ đa dạng rất ít (+0,006) và không làm "
         "giảm Hit@10, vì danh sách vốn đã giữ mỗi mẫu máy một bài. Bản trên web hơn phương pháp phổ biến +0,64 (ổn "
         "định) và +0,16 (đổi sở thích). Hạn chế: khẩu vị được định nghĩa bằng ngành và giá, trùng với đặc trưng mà bộ "
         "gợi ý dùng, nên con số 0,94 thiên về có lợi; con số đáng tin hơn là chênh lệch giữa các cấu hình. Mô phỏng "
         "không thay cho đo với người dùng thật.",
    161: "**Hiểu câu hỏi.** Trên 20 câu hỏi do mô hình ngôn ngữ viết, mỗi câu 15 ô kiểm (300 ô), bộ luật đúng 288/300 ô, "
         "còn mô hình ngôn ngữ đọc trước đúng 297/300. Bộ câu không độc lập với mô hình đã viết nó và chưa có bộ câu "
         "do người thật gán nhãn, nên đây chỉ là kiểm tra ban đầu.",
    176: "Bước hiểu câu hỏi bằng mô hình ngôn ngữ mới thử trên 20 câu tự soạn; khi mô hình tắt, bộ luật chỉ hiểu các "
         "cách nói đã lường trước và chưa bỏ riêng từng điều kiện được.",
    182: "Hệ số tìm kiếm được chọn trên câu hỏi và danh mục dịch từ dữ liệu Amazon, chưa phải câu hỏi của người dùng sàn.",
    183: "Đoạn tài liệu được chọn bằng BM25 nên có thể lệch ý câu hỏi; việc phân luồng câu hỏi hướng dẫn chưa được đánh "
         "giá riêng.",
    184: "Câu hỏi của người mua được gửi tới nhà cung cấp mô hình bên ngoài; câu chữ của câu trả lời chưa được chấm đúng "
         "sai.",
    186: "Chương này đã xây dựng một nền tảng web chạy được, tích hợp hiểu câu hỏi bằng mô hình ngôn ngữ có luật dự "
         "phòng, truy hồi theo từ khóa, ngữ nghĩa và ảnh người mua gửi, kiểm ràng buộc ba trạng thái (C1), câu trả lời "
         "kèm bằng chứng được kiểm trước khi hiển thị, trả lời câu hỏi mua bán từ tài liệu, gợi ý theo nội dung trộn "
         "vào bảng tin, cảnh báo thông số, gợi ý giá khi đăng bài và lịch sử trò chuyện, đồng thời giữ đúng quyền xem "
         "của nền tảng mạng xã hội. Hệ số tìm kiếm và cổng gợi ý giá đã được chọn lại bằng thực nghiệm; gợi ý đồ thị đã "
         "gỡ vì không hơn gợi ý theo nội dung. Trên bản hiện tại, 10/10 ca kiểm thử đầu-cuối đạt. Phần còn lại gồm thu "
         "thập tương tác thật để đánh giá gợi ý, cho người chấm câu trả lời của mô hình ngôn ngữ và xây bộ câu hỏi do "
         "người thật gán nhãn.",
}


def chapter3(doc, c3):
    for k, text in C3_TEXT.items():
        set_text(c3[k], text)
    body_tpl, caption_fig, caption_tbl = c3[49], c3[57], c3[66]

    # Table 3.2: functional requirements
    f = c3[8]
    cell(f, 8, 1, "Trợ lý mua sắm hội thoại: hiểu câu hỏi (mô hình ngôn ngữ, luật dự phòng), cộng dồn và bỏ điều kiện qua "
                  "các lượt, tìm bằng chữ hoặc ảnh, trả lời kèm bằng chứng; đáp lời chào; trả lời câu hỏi cách mua bán "
                  "từ tài liệu hướng dẫn")
    cell(f, 11, 1, "Gợi ý theo nội dung trộn vào bảng tin, dựa trên bài đã xem, thả tim, lưu, đã nhắn người bán và điều "
                   "kiện đã tìm; hành vi cũ nhẹ dần, danh sách được đa dạng hóa")
    cell(f, 14, 1, "Khi đăng bài, người bán xem được giá rao gợi ý và khoảng giá, kèm thông số còn thiếu và cảnh báo độ "
                   "tin cậy; giá không được tự điền")
    # Scenario tables
    cell(c3[27], 3, 1, "1. Nhập câu hỏi, có thể kèm ảnh. 2. Hệ thống hiển thị ràng buộc đã hiểu. 3. Hiển thị bài xếp hạng "
                       "kèm huy hiệu. 4. Hiển thị câu trả lời. 5. Người dùng mở bảng bằng chứng. 6. Hỏi tiếp; ràng buộc "
                       "cũ được giữ, ràng buộc cùng tên bị ghi đè; người mua có thể bỏ một điều kiện hoặc đổi ý bỏ hết; "
                       "đổi ngành hàng thì chỉ giữ ngân sách.")
    cell(c3[27], 4, 1, "a. Hỏi món sàn không bán (phụ kiện, máy tính bảng, đồng hồ): trả lời rằng sàn chỉ bán ba ngành hàng. "
                       "b. Không bài nào đáp ứng đủ: nói rõ và nêu bài gần nhất kèm điểm không đạt. c. Mô hình ngôn ngữ "
                       "lỗi: hiểu câu hỏi bằng luật, trả lời theo mẫu và ghi cảnh báo. d. Có bài người dùng không được "
                       "xem: bỏ bài đó và giữ lại câu trả lời. e. Câu chào hỏi, cảm ơn: trả lời cố định, không đổi ràng "
                       "buộc. f. Câu hỏi cách mua bán: trả lời từ tài liệu và ghi nguồn.")
    cell(c3[33], 2, 1, "1. Mở bảng tin. 2. Máy chủ nghiệp vụ lấy danh sách gợi ý theo nội dung từ dịch vụ AI. 3. Bỏ bài "
                       "của mình, đã lưu, đã thả tim, cũ hơn 30 ngày hoặc không được xem. 4. Trộn gợi ý vào trang theo "
                       "mẫu N C C N C C N C C N, mỗi bài chỉ xuất hiện một lần. 5. Bài được gợi ý hiển thị kèm lý do.")
    # Table 3.9: user interface
    cell(c3[61], 4, 1, "Ảnh của bài khớp với ảnh người mua gửi (khi tìm bằng ảnh); ghi rõ không dùng để xác minh thông số")
    add_row(c3[61], 1, ["Tên nhu cầu", "Điều kiện sinh ra từ nhu cầu (ví dụ \"chơi game\") hiện tên nhu cầu khi rê chuột"])
    cell(c3[67], 3, 1, "Hội thoại, có thể kèm ảnh, trả về luồng SSE")
    # Analysis and design figures redrawn in draw.io (UML/ERD notation, right-angle lines only).
    for k, name in ((20, "uc_tong_quat"), (22, "uc_tro_ly"), (36, "lop_phan_tich"), (40, "tt_hoi_tro_ly_phan_tich"),
                    (44, "kien_truc"), (73, "csdl"), (121, "thuc_the_thiet_ke_ban_hang"),
                    (123, "thuc_the_thiet_ke_xa_hoi_tu_van"), (128, "tt_chat_thiet_ke")):
        if c3[k].find(f".//{A}blip") is None:
            sys.exit(f"chapter 3 element {k} has no picture: {text_of(c3[k])[:60]!r}")
        swap_image(doc, c3[k], DRAWIO / f"{name}.png")
    # Figures 3.11 and 3.12 now show the current pipelines.
    swap_image(doc, c3[78], SO_DO / "6a_pipeline_chatbox_ky_hieu.png")
    replace(c3[79], "Phân luồng và xử lý một tin nhắn gửi trợ lý.",
            "Pipeline của trợ lý: phân luồng, hiểu câu hỏi, bốn kênh truy hồi, xếp hạng và trả lời.")
    swap_image(doc, c3[96], SO_DO / "6b_pipeline_goi_y_ky_hieu.png")
    replace(c3[97], "Cách lập một trang bảng tin có gợi ý.", "Pipeline gợi ý bài cho người mua và gợi ý giá cho người bán.")
    # Errors table
    add_row(c3[109], 3, ["Ảnh người mua gửi hỏng hoặc không mã hóa được", "Tìm chỉ bằng chữ, cảnh báo image_unavailable"])
    add_row(c3[109], 3, ["Mô hình ngôn ngữ lỗi hoặc quá 6 giây khi đọc câu hỏi", "Hiểu câu hỏi bằng bộ luật"])
    # Packaging table
    cell(c3[113], 1, 2, "Đã chạy; hệ số chọn lại trên dữ liệu tiếng Việt (web_coefficients_v1); phiên bản 1.12.0 giữ thêm kênh ảnh theo chữ")
    cell(c3[113], 3, 1, "Không còn trong mã nguồn web")
    cell(c3[113], 3, 2, "Đã gỡ: cách ghép vào sàn không hơn hồ sơ nội dung trên validation")
    # Tests
    cell(c3[140], 1, 2, "244/244 đạt (06/12/2026)")
    cell(c3[140], 2, 2, "162/162 đạt (11/12/2026)")
    # Performance
    perf = c3[154]
    cell(perf, 1, 1, "0,12 s")
    cell(perf, 2, 1, "0,85 s")
    cell(perf, 3, 1, "1,08 s")
    cell(perf, 4, 1, "0,02 s; 0,04 s")
    cell(perf, 5, 0, "Lập lại chỉ mục 125 bài và 13 tài liệu khi vector đã có sẵn (một lần đo)")
    cell(perf, 5, 1, "2,6 s")
    cell(perf, 6, 1, "khoảng 1,0 GB")
    add_row(perf, 6, ["Một lượt trò chuyện có mô hình ngôn ngữ: trung vị; phân vị 95 (18 yêu cầu)", "2,29 s; 6,18 s"])
    # Heading 3.5.4
    replace(c3[160], "Chất lượng phản hồi hội thoại", "Hiểu câu hỏi và kiểm tra câu trả lời")

    # New simulation figure after the setup paragraph of 3.5.3.
    figure = new_image(doc, c3[167], ROOT / "docs/hinh/goi_y_mo_phong.png", 9001)
    insert_after(c3[158], [figure, new_caption(caption_fig, "Hit@10 của gợi ý trên 300 người dùng giả lập ở hai kịch "
                                                            "bản (khoảng tin cậy 95%).")])
    rows = [["Chỉ số", "Giá trị"], ["Câu trả lời HTTP 200", "40/40"], ["Câu được mô hình ngôn ngữ đọc hiểu", "36"],
            ["Câu có kết quả tìm được", "33"], ["Trong đó câu trả lời do mô hình viết và qua kiểm tra", "33/33"],
            ["Quay về câu mẫu khi có kết quả", "0"],
            ["Câu mẫu vì hàng ngoài phạm vi (ốp lưng, bàn phím cơ, xe máy)", "3"],
            ["Câu hướng dẫn trả lời từ tài liệu", "3"], ["Lời chào", "1"]]
    insert_after(c3[161], [
        paragraph_like(body_tpl, "**Kiểm tra câu trả lời.** Script webapp/scripts/measure_answer_validation.py gửi 40 câu hỏi "
                                 "qua máy chủ nghiệp vụ như trình duyệt, mỗi câu một phiên mới: câu tìm hàng ở ba ngành "
                                 "(có câu cố ý khó hoặc ngoài phạm vi), câu hướng dẫn và lời chào. Bảng 3.16 tóm tắt kết "
                                 "quả đo ngày 05/12/2026."),
        new_caption(caption_tbl, "Kiểm tra câu trả lời của trợ lý trên 40 câu hỏi."),
        table_like(perf, rows),
        paragraph_like(body_tpl, "Bước kiểm tra chỉ chặn câu trả lời nhắc bài không hiển thị hoặc chứa đường dẫn; nó không "
                                 "đo câu chữ có đúng với thông số hay không. Việc chấm đúng sai cần hai người chấm tay "
                                 "hoặc thêm mô hình chấm thuộc nhà cung cấp khác, chưa làm."),
        paragraph_like(body_tpl, "**Độ phủ danh mục mẫu máy.** Script webapp/scripts/measure_catalog_coverage.py đếm bài khớp một "
                                 "mẫu trong danh mục: 25/53 điện thoại (47%), 17/48 laptop (35%), 0/24 tai nghe, tổng "
                                 "42/125 (34%). Nhờ danh mục, số bài có tần số quét tăng từ 0 lên 30, có dung lượng pin "
                                 "điện thoại từ 5 lên 25, có camera chính từ 0 lên 23. Tai nghe trong kho minh họa là "
                                 "mẫu chưa có trong danh mục; nhiều mẫu chưa đối chiếu với trang chính hãng."),
    ])
    insert_after(c3[173], [paragraph_like(
        body_tpl, "**Bỏ cổng từ chối.** Bản trước không đưa giá khi bài thiếu dòng máy, hãng hoặc thông số chính. Trên cùng tập "
                  "test, khi đưa giá cho mọi tin, sai số trung vị gộp là 14,00%, so với 12,87% của bản có cổng; nhưng bản "
                  "có cổng chỉ đưa giá cho 92,83% số tin. Cả hai đều thấp hơn nhiều mốc đoán bằng trung vị giá của loại "
                  "hàng (61,31% và 60,00%). Vì vậy sàn bỏ cổng và thay bằng cảnh báo.")])
    remove(c3[84], *c3[98:104])


# ---------------------------------------------------------------------------------------------- Conclusion
KL_TEXT = {
    1: "Đồ án đã xây dựng khung truy hồi đa phương thức có kiểm ràng buộc, thử nghiệm hệ gợi ý trên đồ thị dị thể và "
       "xây dựng một nền tảng mạng xã hội thương mại cho điện thoại, laptop và tai nghe. Ba câu hỏi nghiên cứu được trả "
       "lời như sau.",
    4: "**RQ3 (hệ thống): tích hợp các mô-đun thế nào để người dùng kiểm chứng được câu trả lời mà vẫn giữ quyền xem bài?** "
       "Dịch vụ AI tách riêng sau máy chủ nghiệp vụ; kết quả được lọc lại theo quyền xem; mỗi ràng buộc hiển thị một "
       "trong ba trạng thái; câu trả lời đi kèm trường dữ liệu và chỉ hiển thị khi qua bước kiểm tra, không qua thì trả "
       "lời theo mẫu. Hệ số tìm kiếm của sàn được chọn lại bằng thực nghiệm trên câu hỏi tiếng Việt (NDCG@10 từ 0,2031 "
       "lên 0,2272, p Holm 0,0004). Trên 125 bài minh họa, 10/10 ca kiểm thử đầu-cuối đạt, thời gian tìm kiếm trung vị "
       "0,12 giây, và 33/33 câu trả lời do mô hình viết qua bước kiểm tra. Ngoài ba câu hỏi nghiên cứu, nền tảng có gợi "
       "ý giá rao bán: sai số giữa trên test là 12,5% với laptop (mốc trung vị máy tương tự: 19,1%), 12,8% với điện "
       "thoại (chính là mốc này) và 32,9% với tai nghe (mốc: 34,7%), nên phần tai nghe còn yếu.",
    6: "**Hạn chế.** Mục tiêu có ít nhất hai đề xuất vượt baseline mạnh nhất chưa đạt. Truy vấn là tổng hợp. Độ đo chính "
       "của C1 do một mô hình ngôn ngữ chấm; hai thành viên nhóm đã chấm đối chiếu 100 câu nhưng chưa thống nhất xong "
       "các chỗ khác nhau nên chưa tính lại theo nhãn người. Dữ liệu là đánh giá sau mua trên Amazon, không phải hành vi "
       "trên nền tảng. Gợi ý trên nền tảng mới được kiểm bằng mô phỏng người dùng giả lập; câu chữ của câu trả lời do mô "
       "hình ngôn ngữ viết chưa được chấm đúng sai; bước hiểu câu hỏi chưa đo trên bộ câu độc lập. Mô hình giá học từ "
       "tin rao của một trang có tuyên bố không muốn nội dung bị dùng để huấn luyện, nên chỉ dùng trong đồ án.",
    7: "**Hướng phát triển** chỉ gồm những việc chưa làm: dựng tập đánh giá dày hơn từ cùng nguồn dữ liệu với người dùng "
       "kiểm định mới; thống nhất nhãn của hai người chấm rồi tính lại độ đo của C1; chấm tay câu trả lời bởi hai người, "
       "tính hệ số đồng thuận; thêm mô hình chấm thuộc nhà cung cấp khác; xây bộ câu hỏi tiếng Việt do người thật viết "
       "và gán nhãn để đánh giá bước hiểu câu hỏi và chọn lại hệ số; thu tương tác thật để đánh giá gợi ý; đưa tệp ảnh "
       "sang kho lưu trữ riêng; video và âm thanh.",
}


# ---------------------------------------------------------------------------------------------- Front matter, appendix
ABSTRACT_WEB = ("Nền tảng web có trợ lý hiểu câu hỏi bằng mô hình ngôn ngữ (có luật dự phòng), tìm kiếm bốn kênh với trạng "
                "thái ràng buộc, câu trả lời kèm bằng chứng được kiểm trước khi hiển thị, trả lời câu hỏi mua bán từ tài liệu "
                "hướng dẫn, gợi ý bài theo nội dung và gợi ý giá rao bán; hệ số tìm kiếm được chọn lại bằng thực nghiệm trên "
                "câu hỏi tiếng Việt. Hạn chế: truy vấn tổng hợp; độ đo chính do mô hình ngôn ngữ chấm (hai người chấm đối "
                "chiếu đạt kappa 0,68 nhưng chưa thống nhất nhãn); chưa có người dùng thật; câu chữ của câu trả lời trên nền "
                "tảng chưa được chấm đúng sai.")
SOURCE_NOTE = ("Kết quả thí nghiệm của Chương 2 và mô hình giá dùng tag bao-cao-2026-11-28 (commit c38b9b9); nền tảng web mô tả "
               "ở Chương 3 là commit 682dd1e của nhánh main. Mã nghiên cứu (rag/src) ở commit này không đổi so với tag; các "
               "commit sau tag chỉ thêm kết quả đánh giá và thực nghiệm chọn hệ số web_coefficients_v1. Mã băm của giao thức "
               "và các tệp huấn luyện, đánh giá được ghi trong kết quả thí nghiệm C1, C2, C3, C5 đã đối chiếu khớp với tệp "
               "trong tag. Dữ liệu, trọng số, mô hình giá và kết quả trung gian không nằm trong kho. Phần mạng xã hội của nền "
               "tảng phát triển từ mã TechMarket (github.com/mjcpj1811/techmarket), lịch sử commit gốc được giữ nguyên; phần tư "
               "vấn, gợi ý và gợi ý giá được thêm trong đồ án.")
ABBREVIATIONS_ADD = [  # (insert after the row whose first cell is this, new row)
    ("RRF", ["BM25", "Okapi Best Matching 25", "Hàm xếp hạng theo từ khóa"]),
    ("BM25", ["CLIP", "Contrastive Language–Image Pre-training", "Mô hình mã hóa ảnh và chữ vào cùng một không gian"]),
    ("MRR", ["LLM", "Large Language Model", "Mô hình ngôn ngữ lớn"]),
    ("LLM", ["MMR", "Maximal Marginal Relevance", "Chọn kết quả vừa phù hợp vừa khác các kết quả đã chọn"]),
    ("MMR", ["SSE", "Server-Sent Events", "Máy chủ gửi dữ liệu dần về trình duyệt"]),
    ("SSE", ["API", "Application Programming Interface", "Giao diện lập trình ứng dụng"]),
]
ABBREVIATIONS_DROP = {"C-MMRec", "CE", "KL", "JS", "RSS"}  # not used anywhere in the chapters


def first_cell(tr):
    return text_of(tr.find(W + "tc")).strip()


def front_and_appendix(body):
    paragraphs = [el for el in body if el.tag == W + "p"]
    tables = [el for el in body if el.tag == W + "tbl"]

    def find(items, start):
        found = [el for el in items if text_of(el).startswith(start)]
        if len(found) != 1:
            sys.exit(f"expected one element starting {start!r}, found {len(found)}")
        return found[0]

    set_text(find(paragraphs, "Nền tảng web có tìm kiếm"), ABSTRACT_WEB)
    set_text(find(paragraphs, "Kết quả thí nghiệm của Chương 2 và mô hình giá"), SOURCE_NOTE)
    abbreviations = find(tables, "Ký hiệuThuật ngữ")
    for tr in abbreviations.findall(W + "tr"):
        if first_cell(tr) in ABBREVIATIONS_DROP:
            abbreviations.remove(tr)
    for after, cells in ABBREVIATIONS_ADD:
        rows = abbreviations.findall(W + "tr")
        index = next(n for n, tr in enumerate(rows) if first_cell(tr) == after)
        add_row(abbreviations, index, cells)
    code_table = find(tables, "PhầnGiao thức và tệp mã")
    add_row(code_table, len(code_table.findall(W + "tr")) - 1,
            ["Hệ số nền tảng web (2.8)", "config/experiments/web_coefficients_v1.json; tools/web_coefficients/search/run.py; "
             "tools/web_coefficients/recommend/run.py; tools/web_coefficients/price_gate/run_price_gate.py"])


def main(source, target):
    global TEXT_WIDTH
    doc = docx.Document(source)
    section = doc.sections[-1]
    TEXT_WIDTH = int(section.page_width - section.left_margin - section.right_margin)
    body = doc.element.body
    c1, c3, kl = chapter(body, "CHƯƠNG 1"), chapter(body, "CHƯƠNG 3"), chapter(body, "KẾT LUẬN")
    expect = {(1, 104): "Dùng trong báo cáo", (3, 84): "điểm = RRF", (3, 98): "Gợi ý bằng mô hình đồ thị",
              (3, 103): "Cách ghép của sàn", (3, 160): "3.5.4.", (3, 173): "Giới hạn:", (3, 186): "Chương này"}
    for (n, k), start in expect.items():
        got = text_of((c1 if n == 1 else c3)[k])
        if not got.startswith(start):
            sys.exit(f"chapter {n} element {k} is {got[:60]!r}, expected {start!r}")
    chapter1(c1)
    chapter3(doc, c3)
    for k, text in KL_TEXT.items():
        set_text(kl[k], text)
    front_and_appendix(body)
    doc.save(target)
    print("saved", target)


if __name__ == "__main__":
    sys.exit("Run tools/bao_cao/build_report.py; this module is one step of it.")
