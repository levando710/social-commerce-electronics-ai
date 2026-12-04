"""Write docs/knowledge/nhu-cau-pho-bien.md from ai-service/config/needs.json, so the guide the assistant quotes and
the criteria it searches with can never disagree.

Run:  python -X utf8 webapp/scripts/build_needs_doc.py   (then scripts/load_knowledge.py --replace to upload it)
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ai-service"))
from search.catalog import FIELD_LABELS as CATALOG_LABELS  # noqa: E402

NEEDS = ROOT / "ai-service" / "config" / "needs.json"
OUT = ROOT / "docs" / "knowledge" / "nhu-cau-pho-bien.md"
DEVICES = {"laptop": "Laptop", "dien-thoai": "Điện thoại", "tai-nghe": "Tai nghe", "default": "Khi chưa nói loại máy"}
LABELS = {
    "ramGb": "RAM (GB)", "storageGb": "Bộ nhớ trong (GB)", "screenInch": "Kích thước màn hình (inch)",
    "batteryHealth": "Sức khỏe pin (%)", "chipTier": "Bậc chip (1 đến 5, trợ lý tự đoán từ tên chip)",
    "noiseCancelling": "Chống ồn chủ động", "connectivity": "Kết nối", **CATALOG_LABELS,
}
VALUES = {"wireless": "không dây", "wired": "có dây", "over-ear": "chụp tai", "in-ear": "nhét tai"}


def phrase(name, operator, value):
    label = LABELS[name]
    number = f"{value:g}" if isinstance(value, (int, float)) and not isinstance(value, bool) else value
    if isinstance(value, bool):
        return f"{label}: có"
    if operator == "gte":
        return f"{label} từ {number}"
    if operator == "lte":
        return f"{label} không quá {number}"
    return f"{label} là {VALUES.get(value, value)}"


def main():
    document = json.loads(NEEDS.read_text(encoding="utf-8"))
    lines = [
        "# Nhu cầu phổ biến và thông số tương ứng trên TechSwap",
        "",
        "Trợ lý dùng bảng này để đổi nhu cầu thành điều kiện kiểm tra. Thông số lấy từ bài đăng, và khi người bán không ghi "
        "thì lấy từ thông số hãng công bố cho đúng mẫu máy nếu nhóm đã tra (có đánh dấu nguồn). Các ngưỡng do nhóm đặt, chỉ là "
        "gợi ý chung, chưa đo bằng số; máy nào không có thông số thì trợ lý báo là chưa kiểm chứng được.",
        "",
    ]
    for need in document["needs"]:
        lines += [f"## Cần {need['name']} thì xem thông số nào", f"Ý chính: {need['means']}."]
        for device, rows in need["criteria"].items():
            lines.append(f"- {DEVICES[device]}: " + "; ".join(phrase(*row) for row in rows) + ".")
        if need.get("missing"):
            lines.append(need["missing"])
        lines.append("")
    OUT.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print("ok", OUT, len(document["needs"]), "nhu cầu")


if __name__ == "__main__":
    main()
