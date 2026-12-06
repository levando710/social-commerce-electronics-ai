"""Gói dữ liệu và dựng notebook trình diễn, rồi chạy thử tại máy.

Chạy: .venvs/notebook/Scripts/python.exe -X utf8 docs/kaggle_demo/dung_notebook.py [--khong-chay]
Gói đưa lên Kaggle nằm ở .cache/kaggle_demo/ (không có ảnh, không có mô hình giá, không có khóa).
"""
import json
import os
import re
import shutil
import sys
from pathlib import Path

import nbformat

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WEB = ROOT / "webapp"
OUT = ROOT / ".cache" / "kaggle_demo"
DATASET = OUT / "dataset"
KERNEL = OUT / "kernel"
NAME = "techswap-tinh-nang-ai"

cells, kind, lines = [], None, []


def flush():
    if kind:
        text = "\n".join(lines).strip("\n")
        if kind == "md":
            text = "\n".join(re.sub(r"^# ?", "", line) for line in text.split("\n"))
            cells.append(nbformat.v4.new_markdown_cell(text))
        else:
            cells.append(nbformat.v4.new_code_cell(text))


for line in (HERE / "notebook_nguon.py").read_text(encoding="utf-8").split("\n"):
    if line.startswith("# %%"):
        flush()
        kind, lines = ("md" if "[md]" in line else "code"), []
    else:
        lines.append(line)
flush()

shutil.rmtree(DATASET, ignore_errors=True)
(DATASET / "ai_service" / "config").mkdir(parents=True)
(DATASET / "knowledge").mkdir()
for path in (WEB / "ai-service").glob("*.py"):
    shutil.copy2(path, DATASET / "ai_service" / path.name)
for package in ("search", "assistant", "recommend", "listing"):
    shutil.copytree(WEB / "ai-service" / package, DATASET / "ai_service" / package,
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
for path in (WEB / "ai-service" / "config").iterdir():
    if path.is_dir():
        shutil.copytree(path, DATASET / "ai_service" / "config" / path.name)
    else:
        shutil.copy2(path, DATASET / "ai_service" / "config" / path.name)
for path in (WEB / "docs" / "knowledge").glob("*.md"):
    shutil.copy2(path, DATASET / "knowledge" / path.name)
shutil.copy2(WEB / "scripts" / "demo_photos.json", DATASET / "demo_photos.json")
shutil.copy2(HERE / "bai_dang.json", DATASET / "bai_dang.json")
shutil.copy2(HERE / "gia_da_chay.json", DATASET / "gia_da_chay.json")

notebook = nbformat.v4.new_notebook(cells=cells, metadata={
    "kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
    "language_info": {"name": "python"},
})
KERNEL.mkdir(parents=True, exist_ok=True)
nbformat.write(notebook, KERNEL / f"{NAME}.ipynb")
print(len(cells), "khối;", sum(c.cell_type == "code" for c in cells), "khối mã")

if "--khong-chay" not in sys.argv:
    from nbclient import NotebookClient

    os.environ["DEMO_DIR"] = str(DATASET)
    executed = nbformat.read(KERNEL / f"{NAME}.ipynb", as_version=4)
    try:
        NotebookClient(executed, timeout=900, resources={"metadata": {"path": str(OUT)}}).execute()
    finally:
        # bản đã chạy, giữ lại để trình chiếu khi không có mạng
        nbformat.write(executed, HERE / f"{NAME}_da_chay.ipynb")
    print("Chạy thử xong, không lỗi.")
