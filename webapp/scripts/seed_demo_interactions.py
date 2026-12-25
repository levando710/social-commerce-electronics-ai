"""Make the demo accounts use the posts made by seed_chotot_listings.py like real people would.

Each account gets interests of its own (a main kind of product, two or three favourite brands, a price it is
used to) and then, through the public API as that account: opens posts, hearts, saves, comments, asks the seller
in a chat, shares and follows sellers. It picks mostly posts that fit its interests, and some posts are much more
popular than others, so the recommendation pipeline gets histories that make sense. Sellers answer some comments
and chats. Done accounts are remembered; running again only finishes the rest.
"""

import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import random
import sys
from urllib.error import HTTPError, URLError

from refresh_demo_photos import DEMO_USERS
import seed_demo_listings
from seed_demo_listings import DEFAULT_BASE_URL, DEFAULT_PASSWORD, DemoApi, local_base_url
from seed_chotot_listings import DEFAULT_OUT, STATE, interleave

seed_demo_listings.REQUEST_TIMEOUT_SECONDS = 60
seed_demo_listings.RATE_LIMIT_RETRIES = 90  # wait out hourly limits instead of skipping
DONE = STATE.with_name("interactions_done.json")
CATEGORY_PRICE = {"dien-thoai": 7_000_000, "laptop": 12_000_000, "tai-nghe": 1_500_000}
COMMENTS = {
    "dien-thoai": ["Pin còn bao nhiêu % vậy bạn?", "Máy có thay sửa gì chưa bạn?", "Face ID với vân tay còn ok không?",
                   "Máy bản quốc tế hay khóa mạng vậy bạn?", "Màn zin chưa thay đúng không bạn?",
                   "Còn bảo hành không bạn?", "Có trầy xước gì không bạn, cho mình xin thêm ảnh viền máy nhé",
                   "Máy dùng 2 sim được không ạ?", "Camera chụp còn nét không bạn?", "Máy có bị nóng khi chơi game không?"],
    "laptop": ["Máy có cấn móp gì không bạn?", "Pin còn dùng được mấy tiếng vậy?", "Bàn phím có đèn không bạn?",
               "Máy nâng cấp RAM được không bạn?", "Màn có điểm chết hay ám không bạn?", "Có kèm sạc zin không ạ?",
               "Chạy Photoshop, code có mượt không bạn?", "Máy đã thay linh kiện gì chưa?",
               "Còn bảo hành hãng không bạn?", "Cho mình xin ảnh phần bản lề với đáy máy nhé"],
    "tai-nghe": ["Tai còn bảo hành không bạn?", "Pin nghe được mấy tiếng vậy bạn?", "Chống ồn còn tốt không bạn?",
                 "Hộp sạc có trầy không bạn?", "Hàng chính hãng hay xách tay vậy?", "Mic đàm thoại có rõ không ạ?",
                 "Có kèm đủ nút tai không bạn?", "Kết nối với Android có ổn không bạn?",
                 "Đệm tai còn đẹp không bạn?", "Đeo lâu có đau tai không ạ?"],
    "any": ["Còn hàng không bạn?", "Giá có bớt không bạn?", "Bạn ở khu nào vậy, mình qua xem máy được không?",
            "Ship COD được không bạn?", "Cho mình xin thêm ảnh thực tế nhé", "Fix nhẹ cho sinh viên được không bạn?",
            "Đẹp quá, tiếc là hơi quá ngân sách", "Giá này hợp lý đấy", "Máy còn fullbox không bạn?",
            "Giữ cho mình đến cuối tuần được không?"],
}
REPLIES = ["Còn bạn nhé, inbox mình", "Máy đẹp bạn ơi, không có lỗi gì", "Có bớt chút xăng xe cho bạn nha",
           "Ship COD toàn quốc được bạn", "Mình gửi thêm ảnh qua tin nhắn rồi nhé", "Pin vẫn ổn bạn, dùng cả ngày",
           "Giá đã tốt rồi bạn ơi", "Bạn qua xem trực tiếp cho yên tâm nhé", "Đầy đủ như trong ảnh bạn",
           "Còn bảo hành bạn nhé"]
CHATS = [("Chào bạn, máy còn không ạ?", "Còn bạn ơi"),
         ("Giá cuối bao nhiêu vậy bạn?", "Mình bớt cho bạn 200k nhé"),
         ("Máy có lỗi gì không bạn?", "Không lỗi gì bạn, dùng rất ổn"),
         ("Mình xem máy trực tiếp được không?", "Được bạn, hẹn giờ rồi qua nhé"),
         ("Ship về tỉnh được không bạn?", "Được bạn, gửi mình địa chỉ nhé"),
         ("Bạn còn giữ hộp và sạc không?", "Còn đủ bạn ạ")]
SHARE_CAPTIONS = ["Giá ổn nè mọi người", "Ai cần thì xem nhé", "Máy đẹp quá", "Deal này hời", None]


def interests(user, posts):
    rng = random.Random(f"interest:{user}")
    main = rng.choices(list(CATEGORY_PRICE), weights=[0.45, 0.35, 0.2])[0]
    second = rng.choice([c for c in CATEGORY_PRICE if c != main])
    brands = [p["brand"] for p in posts if p["category"] == main]
    # a brand is a favourite about as often as it is sold, so most people like Apple or Samsung, few like LG
    favourite = set()
    wanted = rng.randint(2, 3)
    while brands and len(favourite) < min(wanted, len(set(brands))):
        favourite.add(rng.choice(brands))
    budget = CATEGORY_PRICE[main] * rng.choice([0.5, 0.8, 1, 1.5, 2.5])
    return {"main": main, "second": second, "brands": favourite, "budget": budget}


def fit(post, profile):
    weight = {profile["main"]: 1.0, profile["second"]: 0.35}.get(post["category"], 0.08)
    if post["brand"] in profile["brands"]:
        weight *= 2.5
    if post["category"] == profile["main"]:
        weight *= math.exp(-abs(math.log(post["price"] / profile["budget"])))
    return weight


def call(client, path, payload=None, method=None):
    """The response, or None when this one action is refused (blocked, private group, already done)."""
    try:
        return client.request(path, payload, method=method)
    except HTTPError as exc:
        if exc.code in {400, 403, 404, 409}:
            return None
        raise
    except json.JSONDecodeError:
        return {}  # done; the endpoint answers with no body


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", type=local_base_url, default=DEFAULT_BASE_URL)
    parser.add_argument("--password", default=DEFAULT_PASSWORD)
    parser.add_argument("--views", type=int, nargs=2, default=(120, 220), metavar=("MIN", "MAX"),
                        help="Số bài mỗi tài khoản mở xem")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    listings = interleave(json.loads(DEFAULT_OUT.read_text(encoding="utf-8")))
    posted = json.loads(STATE.read_text(encoding="utf-8"))
    posts = []
    for i, item in enumerate(listings):
        post_id = posted.get(str(item["sourceId"]))
        if post_id:
            posts.append({**item, "id": post_id, "author": DEMO_USERS[i % len(DEMO_USERS)]})
    rng = random.Random(2026)
    popularity = {p["id"]: rng.lognormvariate(0, 1) for p in posts}
    done = set(json.loads(DONE.read_text(encoding="utf-8"))) if DONE.exists() else set()
    print(f"{len(posts)} bài; {len(done)} tài khoản đã xong.")

    clients, ids = {}, {}

    def login(user):
        if user not in clients:
            clients[user] = DemoApi(args.base_url, f"{user}@demo.local", args.password)
            ids[user] = clients[user].request("/auth/me")["id"]
        return clients[user]

    comments_to_answer = defaultdict(list)  # author -> [(post id, comment id)]
    chats_to_answer = defaultdict(list)     # author -> [(conversation id, reply)]
    totals = defaultdict(int)
    for user in DEMO_USERS:
        if user in done:
            continue
        profile = interests(user, posts)
        r = random.Random(f"actions:{user}")
        pool = [p for p in posts if p["author"] != user]
        weights = [fit(p, profile) * popularity[p["id"]] for p in pool]
        count = min(len(pool), r.randint(*args.views))
        chosen, seen = [], set()
        while len(chosen) < count:
            p = r.choices(pool, weights=weights)[0]
            if p["id"] not in seen:
                seen.add(p["id"])
                chosen.append(p)
        plan = []
        for p in chosen:
            match = min(1.0, fit(p, profile))
            acts = ["view"]
            if r.random() < 0.12 + 0.3 * match:
                acts.append("heart")
            if r.random() < 0.03 + 0.12 * match:
                acts.append("save")
            if r.random() < 0.02 + 0.07 * match:
                acts.append("comment")
            if r.random() < 0.01 + 0.04 * match:
                acts.append("chat")
            plan.append((p, acts))
        chats = [p for p, acts in plan if "chat" in acts][:8]  # opening a chat is limited to 30 an hour
        if args.dry_run:
            kinds = defaultdict(int)
            for _, acts in plan:
                for a in acts:
                    kinds[a] += 1
            brands = ", ".join(sorted(profile["brands"]))
            print(f"{user:11} thích {profile['main']:10} ({brands}; ~{profile['budget']:,.0f}đ): {dict(kinds)}")
            continue

        try:
            client = login(user)
            for p, acts in plan:
                if call(client, f"/posts/{p['id']}") is None:
                    continue  # cannot see it: private group or blocked seller
                totals["xem"] += 1
                if "heart" in acts and call(client, f"/posts/{p['id']}/reactions", {}, "PUT") is not None:
                    totals["tim"] += 1
                if "save" in acts and call(client, f"/posts/{p['id']}/save", {}) is not None:
                    totals["lưu"] += 1
                    if r.random() < 0.3:
                        login(p["author"])  # only to learn the seller's id
                        if call(client, f"/users/{ids[p['author']]}/follow", {}) is not None:
                            totals["theo dõi"] += 1
                if "comment" in acts:
                    text = r.choice(COMMENTS[p["category"]] + COMMENTS["any"])
                    made = call(client, f"/posts/{p['id']}/comments", {"content": text})
                    if made:
                        totals["bình luận"] += 1
                        if r.random() < 0.6:
                            comments_to_answer[p["author"]].append((p["id"], made["id"]))
                if p in chats:
                    login(p["author"])
                    conv = call(client, "/conversations", {"userId": ids[p["author"]], "postId": p["id"]})
                    if conv:
                        ask, answer = r.choice(CHATS)
                        call(client, f"/conversations/{conv['id']}/messages", {"type": "TEXT", "content": ask})
                        totals["nhắn tin"] += 1
                        if r.random() < 0.8:
                            chats_to_answer[p["author"]].append((conv["id"], answer))
            liked = [p for p, acts in plan if "heart" in acts]
            for p in r.sample(liked, min(len(liked), r.randint(0, 2))):
                if call(client, f"/posts/{p['id']}/shares",
                        {"caption": r.choice(SHARE_CAPTIONS), "visibility": "PUBLIC"}) is not None:
                    totals["chia sẻ"] += 1
        except (HTTPError, URLError, TimeoutError, OSError) as exc:
            print(f"Lỗi với {user}: {exc}. Chạy lại để làm tiếp tài khoản này.", file=sys.stderr)
            continue
        done.add(user)
        DONE.write_text(json.dumps(sorted(done)), encoding="utf-8")
        print(f"Xong {user}: {dict(totals)}")

    for author in set(comments_to_answer) | set(chats_to_answer):
        try:
            client = login(author)
            r = random.Random(f"replies:{author}")
            for post_id, comment_id in comments_to_answer[author]:
                if call(client, f"/posts/{post_id}/comments",
                        {"content": r.choice(REPLIES), "parentId": comment_id}) is not None:
                    totals["trả lời bình luận"] += 1
            for conv_id, answer in chats_to_answer[author]:
                if call(client, f"/conversations/{conv_id}/messages", {"type": "TEXT", "content": answer}) is not None:
                    totals["trả lời tin nhắn"] += 1
        except (HTTPError, URLError, TimeoutError, OSError) as exc:
            print(f"Lỗi khi {author} trả lời: {exc}", file=sys.stderr)
    if not args.dry_run:
        print(f"Tổng: {dict(totals)}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        main()
    except (OSError, ValueError) as exc:
        sys.exit(f"Không thể tạo tương tác demo: {exc}")
