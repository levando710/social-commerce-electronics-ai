"""Write docs/knowledge/nhu-cau-pho-bien.md from ai-service/config/needs.json, so the guide the assistant quotes and
the criteria it searches with can never disagree.

Run:  python -X utf8 webapp/scripts/build_needs_doc.py   (then scripts/load_knowledge.py --replace to upload it)
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NEEDS = ROOT / "ai-service" / "config" / "needs.json"
OUT = ROOT / "docs" / "knowledge" / "nhu-cau-pho-bien.md"
DEVICES = {"laptop": "Laptop", "dien-thoai": "Điện thoại", "tai-nghe": "Tai nghe", "default": "Khi chưa nói loại máy"}


def phrase(name, operator, value):
    gb = f"{value:g}" if isinstance(value, (int, float)) and not isinstance(value, bool) else str(value)
    return {
        ("ramGb", "gte"): f"RAM từ {gb} GB",
        ("storageGb", "gte"): f"bộ nhớ trong từ {gb} GB",
        ("screenInch", "gte"): f"màn hình từ {gb} inch",
        ("screenInch", "lte"): f"màn hình không quá {gb} inch",
        ("batteryHealth", "gte"): f"sức khỏe pin từ {gb}%",
        ("chipTier", "gte"): f"chip bậc {gb} trở lên trên thang 1 đến 5 (trợ lý tự đoán bậc chip từ tên chip)",
        ("noiseCancelling", "eq"): "có chống ồn chủ động",
        ("connectivity", "eq"): "kết nối không dây" if value == "wireless" else "có dây",
    }[(name, operator)]


def main():
    document = json.loads(NEEDS.read_text(encoding="utf-8"))
    lines = [
        "# Nhu cầu phổ biến và thông số tương ứng trên TechSwap",
        "",
        "Trợ lý dùng bảng này để đổi nhu cầu thành điều kiện kiểm tra. Các ngưỡng do nhóm đặt tay, chỉ là gợi ý chung, "
        "chưa đo bằng số; máy nào không ghi thông số thì trợ lý báo là chưa kiểm chứng được.",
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
    print("ok", OUT)


if __name__ == "__main__":
    main()
