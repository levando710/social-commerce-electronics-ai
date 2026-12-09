"""Render the actual Word-exported PDF for layout inspection; leave source figures/formulas editable."""
import json
from pathlib import Path
import sys

from phone_assistant.recommendation.recsys_data import ROOT, sha256

sys.path.insert(0, str(ROOT / 'artifacts/cache/report_tools'))
import pypdfium2 as pdfium
from PIL import Image, ImageDraw

SOURCE = ROOT / "docs/CHUONG_1_2.preview.pdf"
OUTPUT = ROOT / "docs/research_figures/chapter_preview"
RENDER_SCALE = 1.4
CONTACT_COLUMNS = 4
THUMBNAIL_WIDTH, THUMBNAIL_HEIGHT = 300, 430
TILE_WIDTH, TILE_HEIGHT = 320, 470
PAGE_IMAGE_TOP_MARGIN = 15
PAGE_LABEL_LEFT_MARGIN = 10
PAGE_LABEL_TOP = 450


def main():
    document_path = ROOT / "docs/CHUONG_1_2.docx"
    if SOURCE.stat().st_mtime_ns < document_path.stat().st_mtime_ns:
        raise ValueError("PDF is older than DOCX; export the preview again first")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    document = pdfium.PdfDocument(str(SOURCE))
    page_count, thumbnails, extracted_text = len(document), [], []
    try:
        for index in range(page_count):
            page = document[index]
            bitmap = page.render(scale=RENDER_SCALE)
            image = bitmap.to_pil()
            image.save(OUTPUT / f"page_{index + 1:02}.png")
            thumbnail = image.copy(); thumbnail.thumbnail((THUMBNAIL_WIDTH, THUMBNAIL_HEIGHT))
            tile = Image.new("RGB", (TILE_WIDTH, TILE_HEIGHT), "#d7d7d7")
            tile.paste(thumbnail, ((TILE_WIDTH - thumbnail.width) // 2, PAGE_IMAGE_TOP_MARGIN))
            ImageDraw.Draw(tile).text((PAGE_LABEL_LEFT_MARGIN, PAGE_LABEL_TOP), f"Page {index + 1}", fill="black")
            thumbnails.append(tile)
            text_page = page.get_textpage()
            extracted_text.append({"page": index + 1, "text": text_page.get_text_bounded()})
            text_page.close(); bitmap.close(); page.close()
        rows = (page_count + CONTACT_COLUMNS - 1) // CONTACT_COLUMNS
        sheet = Image.new("RGB", (CONTACT_COLUMNS * TILE_WIDTH, rows * TILE_HEIGHT), "white")
        for index, image in enumerate(thumbnails):
            sheet.paste(image, ((index % CONTACT_COLUMNS) * TILE_WIDTH, (index // CONTACT_COLUMNS) * TILE_HEIGHT))
        sheet.save(OUTPUT / "contact_sheet.jpg")
    finally:
        document.close()
    metadata = {"pdf_sha256": sha256(SOURCE), "docx_sha256": sha256(document_path), "source_sha256": sha256(Path(__file__)),
        "pages": page_count, "render_scale": RENDER_SCALE, "rendered": True,
        "scope": "Rendered pages require visual inspection; successful rendering alone is not a layout or institution-format approval."}
    (OUTPUT / "render.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    (OUTPUT / "page_text.json").write_text(json.dumps(extracted_text, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
