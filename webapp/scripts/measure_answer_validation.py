"""How often does the written answer pass the checks, and how often does the assistant fall back to the template?

The chat calls the language model twice (read the question, write the answer). The answer is checked before it is shown
(only listings that are on screen may be mentioned, no links); a failed check or a provider error gives the template
answer and a warning. This script sends a set of questions through the web backend, as the browser does, and counts.

Needs the whole stack running (backend on :8080, AI service with a language-model key) and the demo accounts.
Run:  python -X utf8 webapp/scripts/measure_answer_validation.py
"""
import json
import statistics
import time
import urllib.error
import urllib.request
import uuid
from collections import Counter
from pathlib import Path

BASE = "http://localhost:8080/api/v1"
OUT = Path(__file__).resolve().parent.parent / "docs" / "ket_qua" / "kiem_tra_cau_tra_loi.json"

QUESTIONS = [
    "điện thoại màn hình đẹp", "điện thoại pin trâu sạc nhanh", "điện thoại chụp ảnh đẹp dưới 10 triệu",
    "điện thoại chơi game mượt", "iphone 128gb màu tím", "samsung galaxy dưới 8 triệu", "điện thoại không phải samsung",
    "điện thoại nhỏ gọn một tay", "điện thoại cho người lớn tuổi", "điện thoại có loa to nghe nhạc",
    "laptop mỏng nhẹ pin lâu dưới 25 triệu", "máy chơi game khỏe dưới 20 triệu", "laptop văn phòng giá rẻ",
    "laptop ram 16gb ssd 512 khoảng 15 triệu", "laptop dell hoặc hp", "macbook làm đồ họa", "laptop lập trình",
    "laptop màn hình đẹp chuẩn màu", "laptop có cổng hdmi và thunderbolt", "laptop cảm ứng 2 trong 1",
    "tai nghe chống ồn không dây", "tai nghe chơi game ít trễ", "tai nghe nhét tai chạy bộ", "tai nghe chụp tai nghe nhạc hay",
    "tai nghe dưới 1 triệu", "tai nghe sony", "tai nghe pin lâu đi du lịch", "airpods",
    "máy nào tốt nhất", "tôi cần mua đồ", "ốp lưng iphone", "bàn phím cơ", "iphone 17 pro max", "laptop 5 triệu 64gb ram",
    "điện thoại màu hồng giá 1 triệu", "xe máy cũ", "mua máy cũ cần lưu ý gì", "làm sao để đăng bài bán", "xin chào",
    "điện thoại xiaomi redmi note 12 pro",
]


def call(method, path, token=None, body=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(BASE + path, method=method, headers=headers,
                                     data=None if body is None else json.dumps(body).encode())
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            return response.status, response.read().decode()
    except urllib.error.HTTPError as error:
        if error.code == 429:  # the chat is limited to 10 a minute
            time.sleep(int(error.headers.get("Retry-After") or 6) + 1)
            return call(method, path, token, body)
        return error.code, error.read().decode()


def events(text):
    found = {}
    for frame in text.replace("\r\n", "\n").split("\n\n"):
        lines = frame.split("\n")
        name = next((line[6:].strip() for line in lines if line.startswith("event:")), None)
        data = "\n".join(line[5:].lstrip() for line in lines if line.startswith("data:"))
        if name and data:
            found.setdefault(name, []).append(json.loads(data))
    return found


status, text = call("POST", "/auth/login", body={"email": "an.nguyen@demo.local", "password": "Password1"})
token = json.loads(text)["data"]["accessToken"]
rows = []
for question in QUESTIONS:
    started = time.perf_counter()
    status, text = call("POST", "/ai/chat", token, {"sessionId": str(uuid.uuid4()), "message": question})
    seconds = time.perf_counter() - started
    found = events(text) if status == 200 else {}
    done = (found.get("done") or [{}])[0]
    results = (found.get("results") or [[]])[0]
    answer = "".join(piece["text"] for piece in found.get("token", []))
    rows.append({"question": question, "http": status, "mode": done.get("mode"), "warnings": done.get("warnings", []),
                 "understanding": done.get("understanding"), "results": len(results),
                 "answer_has_link": "http" in answer, "seconds": round(seconds, 2)})
    print(rows[-1])

with_results = [row for row in rows if row["results"]]
summary = {
    "questions": len(rows),
    "http_ok": sum(row["http"] == 200 for row in rows),
    "modes": dict(Counter(row["mode"] for row in rows)),
    "with_results": len(with_results),
    "with_results_llm_answer": sum(row["mode"] == "llm" for row in with_results),
    "with_results_template_fallback": sum(row["mode"] == "template" for row in with_results),
    "warnings": dict(Counter(w for row in rows for w in row["warnings"])),
    "understood_by_llm": sum(row["understanding"] == "llm" for row in rows),
    "answers_with_link": sum(row["answer_has_link"] for row in rows),
    "seconds_median": round(statistics.median(row["seconds"] for row in rows), 2),
    "seconds_max": max(row["seconds"] for row in rows),
}
print(json.dumps(summary, ensure_ascii=False, indent=1))
OUT.write_text(json.dumps({"summary": summary, "rows": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
