"""Build the complete report in one go.

1. docs/reports/ban_nop/baocao_ban_nop.docx (submitted version, never written) -> condensed Chapter 2 (build_ch2.py).
2. Word updates fields of that step, so element indices match the ones build_c1_c3.py expects.
3. Chapter 1 condensed, Chapter 3 and the conclusion updated, front matter and appendix fixed (build_c1_c3.py).
4. Word updates fields, tables of contents and lists, then exports the PDF.

Run with the rag virtual environment (python-docx) on Windows with Microsoft Word installed:
    .venvs/rag/Scripts/python.exe tools/bao_cao/build_report.py
"""
import subprocess
import tempfile
from pathlib import Path

import build_c1_c3
import build_ch2

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FINAL = ROOT / "docs/reports/ban_nop/baocao_hoan_chinh.docx"


def finalize(docx_path, pdf_path=None):
    command = ["cscript", "//nologo", str(HERE / "finalize_word.vbs"), str(docx_path)]
    if pdf_path:
        command.append(str(pdf_path))
    subprocess.run(command, check=True)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        step = Path(tmp) / "chuong2_gon.docx"
        build_ch2.main(step)
        finalize(step)
        build_c1_c3.main(step, FINAL)
    finalize(FINAL, FINAL.with_suffix(".pdf"))


if __name__ == "__main__":
    main()
