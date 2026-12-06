"""Ca kiểm thử chức năng và đo thời gian trên hệ thống đang chạy (tài khoản demo). Ghi kết quả ra JSON."""
import json
import statistics
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

BASE = "http://localhost:8080/api/v1"
OUT = Path(__file__).resolve().parent.parent / "docs" / "ket_qua" / "ket_qua_he_thong.json"


def call(method, path, token=None, body=None, raw=False):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(BASE + path, method=method, headers=headers,
                                     data=None if body is None else json.dumps(body).encode())
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            text = response.read().decode()
            if raw:
                return response.status, text
            return response.status, (json.loads(text)["data"] if text else None)
    except urllib.error.HTTPError as error:
        if error.code == 429:
            time.sleep(int(error.headers.get("Retry-After") or 5) + 1)
            return call(method, path, token, body, raw)
        return error.code, error.read().decode()


def login(email, password):
    status, data = call("POST", "/auth/login", body={"email": email, "password": password})
    assert status == 200, (email, status, data)
    return data["accessToken"]


def chat(token, message, session):
    status, text = call("POST", "/ai/chat", token, {"sessionId": session, "message": message}, raw=True)
    assert status == 200, (message, status, text)
    events = {}
    for frame in text.replace("\r\n", "\n").split("\n\n"):
        lines = frame.split("\n")
        name = next((l[6:].strip() for l in lines if l.startswith("event:")), None)
        data = "\n".join(l[5:].lstrip() for l in lines if l.startswith("data:"))
        if name and data:
            events.setdefault(name, []).append(json.loads(data))
    return {"constraints": events["constraints"][0], "results": events["results"][0],
            "answer": "".join(t["text"] for t in events.get("token", [])), "done": events["done"][0]}


def named(turn):
    return {c["name"]: c["value"] for c in turn["constraints"]}


def first_state(turn, name):
    checks = turn["results"][0]["checks"]
    return next(c["state"] for c in checks if c["name"] == name)


results = {"cases": []}


def case(label, expected, passed, observed):
    results["cases"].append({"case": label, "expected": expected, "passed": bool(passed), "observed": observed})
    print("ĐẠT " if passed else "LỖI ", label, "|", observed)


admin = login("admin@techmarket.local", "Admin@12345")
started = time.perf_counter()
status, data = call("POST", "/admin/ai/reindex", admin)
results["reindex"] = {"status": status, "data": data, "seconds": round(time.perf_counter() - started, 1)}
print("reindex", results["reindex"])

user = login("an.nguyen@demo.local", "Password1")
other = login("binh.tran@demo.local", "Password1")

session = str(uuid.uuid4())
turn = chat(user, "điện thoại màu tím", session)
case("\"điện thoại màu tím\"", "Ràng buộc ngành hàng và màu; bài đầu thỏa màu",
     named(turn).get("category") == "dien-thoai" and named(turn).get("color") == "tím"
     and turn["results"] and first_state(turn, "color") == "SATISFIED",
     f"{named(turn)}; trạng thái màu bài đầu: {first_state(turn, 'color')}")

turn = chat(user, "laptop ram 16gb dưới 20 triệu", str(uuid.uuid4()))
case("\"laptop ram 16gb dưới 20 triệu\"", "Bài đầu thỏa RAM và giá",
     turn["results"] and first_state(turn, "ramGb") == "SATISFIED" and first_state(turn, "price") == "SATISFIED",
     f"RAM {first_state(turn, 'ramGb')}, giá {first_state(turn, 'price')}")

turn = chat(user, "ốp lưng iphone", str(uuid.uuid4()))
case("\"ốp lưng iphone\"", "Trả lời sàn không bán", "chỉ mua bán" in turn["answer"], turn["answer"][:90])

session = str(uuid.uuid4())
chat(user, "tai nghe không dây", session)
turn = chat(user, "dưới 3 triệu", session)
case("Hỏi hai lượt \"tai nghe không dây\" rồi \"dưới 3 triệu\"", "Giữ ràng buộc lượt trước",
     {"category", "connectivity", "price"} <= set(named(turn)), str(named(turn)))

turn = chat(user, "chào shop", session)
case("\"chào shop\" giữa cuộc trò chuyện", "Đáp lời chào, không tìm bài",
     turn["done"]["mode"] == "greeting" and not turn["results"], turn["done"]["mode"])

turn = chat(user, "mua máy cũ cần lưu ý gì", str(uuid.uuid4()))
case("\"mua máy cũ cần lưu ý gì\"", "Trả lời từ tài liệu hướng dẫn, có ghi nguồn",
     turn["done"]["mode"] in ("knowledge", "knowledge_llm") and "Nguồn:" in turn["answer"], turn["done"]["mode"])

turn = chat(user, "hôm nay trời mưa không", str(uuid.uuid4()))
results["off_topic"] = {"mode": turn["done"]["mode"], "results": len(turn["results"])}
print("câu lạc đề:", results["off_topic"])

session = str(uuid.uuid4())
chat(user, "laptop dell", session)
time.sleep(2)
status, _ = call("GET", f"/ai/conversations/{session}", other)
case("Người khác mở cuộc trò chuyện không phải của mình", "Trả 404", status == 404, f"HTTP {status}")

# thả tim và bảng tin trộn gợi ý
status, found = call("GET", "/posts/search?q=dell&size=3", user)
for post in found["items"]:
    call("POST", f"/posts/{post['id']}/save", user)
    call("PUT", f"/posts/{post['id']}/reactions", user)
liked = found["items"][0]["id"]
status, detail = call("GET", f"/posts/{liked}", user)
case("Thả tim một bài", "Bài ghi nhận đã thả tim", detail.get("isReacted") is True,
     f"isReacted={detail.get('isReacted')}, số tim={detail.get('reactionCount')}")
time.sleep(65)  # hàng đợi gợi ý được lưu tạm 60 giây
status, feed = call("GET", "/feed?size=10", user)
reasons = [p["recommendation"]["basis"] if "basis" in p["recommendation"] else p["recommendation"].get("type")
           for p in feed["items"] if p.get("recommendation")]
ids = [p["id"] for p in feed["items"]]
case("Xem vài laptop rồi mở bảng tin", "Có bài ghi lý do gợi ý, không lặp bài trong trang",
     bool(reasons) and len(ids) == len(set(ids)), f"{len(reasons)}/{len(ids)} bài là gợi ý: {reasons}")
results["feed"] = {"size": len(ids), "reasons": reasons}

status, estimate = call("POST", "/ai/price-estimate", user, {
    "categorySlug": "laptop", "title": "Laptop Dell XPS 13 i7 16GB 512GB", "brand": "Dell",
    "condition": "LIKE_NEW", "specs": {"cpu": "Core i7-1185G7", "ramGb": 16, "storageGb": 512}})
case("Bấm \"Gợi ý giá\" cho một laptop đủ thông số", "Có giá và khoảng giá",
     status == 200 and estimate.get("available") and estimate.get("enough"),
     f"HTTP {status}, {json.dumps(estimate, ensure_ascii=False)[:120]}")

# thời gian
queries = ["điện thoại màu tím dưới 20 triệu", "laptop ram 16gb dưới 20 triệu", "tai nghe chống ồn",
           "iphone 128gb", "laptop dell"]
times = []
for query in queries:
    for _ in range(5):
        started = time.perf_counter()
        status, data = call("POST", "/ai/search", user, {"query": query, "limit": 10})
        assert status == 200, (status, data)
        times.append(time.perf_counter() - started)
times.sort()
price_times = []
for _ in range(20):
    started = time.perf_counter()
    call("POST", "/ai/price-estimate", user, {"categorySlug": "laptop", "title": "Dell XPS 13", "brand": "Dell",
                                              "condition": "LIKE_NEW", "specs": {"ramGb": 16, "storageGb": 512}})
    price_times.append(time.perf_counter() - started)
results["timing"] = {"search_median": round(statistics.median(times), 3), "search_p95": round(times[23], 3),
                     "search_max": round(times[-1], 3), "price_median": round(statistics.median(price_times), 3),
                     "price_max": round(max(price_times), 3), "n_search": len(times)}
print(results["timing"])
OUT.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
print(sum(c["passed"] for c in results["cases"]), "/", len(results["cases"]))
