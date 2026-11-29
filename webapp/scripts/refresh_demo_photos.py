"""Replace the drawn pictures of DemoDataSeeder posts and groups with product photos.

Runs against a local TechMarket only, through the public API, as the demo accounts. A post is touched only while it
still shows a seeder picture (/files/demo/), so running again does nothing for posts already done. When no photo of
the post's colour exists, the colour in its title and specs follows the photo. Needs Pillow.
"""

import argparse
import io
import json
from pathlib import Path
import random
import sys
from urllib.error import HTTPError
from urllib.parse import quote, urlsplit
from urllib.request import Request
from uuid import uuid4

from PIL import Image

from seed_demo_listings import DEFAULT_BASE_URL, DEFAULT_PASSWORD, DemoApi, local_base_url, open_request

MANIFEST = Path(__file__).with_name("demo_photos.json")
PHOTO_HOSTS = {"m.media-amazon.com", "www.oppo.com"}
SEEDER_PICTURE = "/files/demo/"
DEMO_USERS = ("an.nguyen binh.tran cuong.le dung.pham em.hoang phong.vu giang.dang huy.bui ha.do khoa.ngo linh.duong "
              "minh.ly ngoc.trinh phuc.mai quynh.ho son.phan tam.ta uyen.chu vinh.lam xuan.kieu bao.dinh cam.ton "
              "duy.quach hanh.vo khang.tu lan.luu nam.thai oanh.cao trung.ha").split()
MAX_IMAGE_BYTES = 5 * 1024 * 1024
MAX_SIDE = 1500
BANNER_SIZE = (1500, 500)
# Group name -> one or three models for its cover; the middle one alone is what the small square group avatar shows.
GROUP_COVERS = {
    "Hội mua bán iPhone cũ": ["iPhone 13 Pro", "iPhone 14"],
    "Laptop sinh viên giá rẻ": ["ThinkPad T14 Gen 2", "XPS 13 9310", "ZenBook 14 UX425"],
    "Samsung Fan Club VN": ["Galaxy S23", "Galaxy A54", "Galaxy Buds2 Pro"],
    "Đồ công nghệ Hà Nội": ["iPhone 14", "MacBook Air M1", "WH-1000XM5"],
    "Đồ công nghệ Sài Gòn": ["Reno8 T", "EliteBook 840 G8", "AirPods Pro 2"],
    "Hội săn deal MacBook": ["MacBook Air M1"],
    "Hội tai nghe Việt Nam": ["WH-1000XM5", "Tune 510BT", "AirPods Pro 2"],
    "Thanh lý nội bộ công ty ABC": ["Galaxy A54", "EliteBook 840 G8", "AirPods Pro 2"],
    "Game thủ Việt Nam": ["Tune 510BT", "XPS 13 9310", "WH-1000XM5"],
}


def fetch_photo(url, cache):
    """The photo as an opaque JPEG-ready image; transparent parts become white."""
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.netloc not in PHOTO_HOSTS:
        raise ValueError(f"Nguồn ảnh không được phép: {url}")
    if url not in cache:
        with open_request(Request(url, headers={"User-Agent": "demo-seeder"})) as response:
            data = response.read(MAX_IMAGE_BYTES + 1)
        if len(data) > MAX_IMAGE_BYTES:
            raise ValueError(f"Ảnh quá lớn: {url}")
        image = Image.open(io.BytesIO(data)).convert("RGBA")
        image.thumbnail((MAX_SIDE, MAX_SIDE))
        flat = Image.new("RGB", image.size, "white")
        flat.paste(image, mask=image.getchannel("A"))
        cache[url] = flat
    return cache[url]


def upload(client, image, purpose):
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=90)
    boundary = uuid4().hex
    head = (f'--{boundary}\r\nContent-Disposition: form-data; name="purpose"\r\n\r\n{purpose}\r\n'
            f'--{boundary}\r\nContent-Disposition: form-data; name="files"; filename="photo.jpg"\r\n'
            f'Content-Type: image/jpeg\r\n\r\n')
    payload = head.encode("ascii") + buffer.getvalue() + f"\r\n--{boundary}--\r\n".encode("ascii")
    return client.request("/uploads/images", payload, f"multipart/form-data; boundary={boundary}")[0]["url"]


def own_posts(client):
    page = 0
    while True:
        response = client.request(f"/users/me/posts?page={page}&size=50")
        yield from response["items"]
        page += 1
        if page >= response["totalPages"]:
            return


def model_of(title, photos):
    return next((model for model in sorted(photos, key=len, reverse=True) if model in title), None)


def refresh_post(client, post, photos, cache, dry_run):
    urls = [image["url"] for image in sorted(post["images"], key=lambda image: image["sortOrder"])]
    if post["status"] == "REMOVED" or not any(SEEDER_PICTURE in url for url in urls):
        return False
    model = model_of(post["title"], photos)
    if model is None:
        return False
    colours = photos[model]
    specs = dict(post["specs"])
    title = post["title"]
    colour = specs.get("color")
    if colour not in colours:
        new_colour = list(colours)[post["id"] % len(colours)]
        title = title.replace(f" {str(colour).lower()},", f" {new_colour.lower()},")
        specs["color"] = colour = new_colour
    chosen = colours[colour][:len(urls)]
    print(f"#{post['id']} {title} ({len(chosen)} ảnh)")
    if dry_run:
        return True
    uploaded = [upload(client, fetch_photo(url, cache), "POST") for url in chosen]
    body = {key: post.get(key) for key in ("description", "price", "condition", "conditionPercent", "accessories",
                                           "location", "visibility")}
    body.update(title=title, specs=specs, imageUrls=uploaded, categoryId=post["category"]["id"],
                brandId=post["brand"]["id"], modelId=(post.get("model") or {}).get("id"))
    client.request(f"/posts/{post['id']}", body, method="PUT")
    return True


def banner(models, photos, cache):
    canvas = Image.new("RGB", BANNER_SIZE, "white")
    # One product per third; the height fits the strip that the wide group header keeps.
    slot = BANNER_SIZE[0] // 3
    left = (BANNER_SIZE[0] - slot * len(models)) // 2
    for index, model in enumerate(models):
        picture = fetch_photo(next(iter(photos[model].values()))[0], cache).copy()
        picture.thumbnail((slot - 80, 280))
        canvas.paste(picture, (left + index * slot + (slot - picture.width) // 2, (BANNER_SIZE[1] - picture.height) // 2))
    return canvas


def refresh_group_covers(clients, photos, cache, dry_run, redo=False):
    viewer = next(iter(clients.values()))
    done = 0
    for name, models in GROUP_COVERS.items():
        found = viewer.request(f"/groups?q={quote(name)}&size=50")["items"]
        group = next((item for item in found if item["name"] == name), None)
        if group is None or not (redo or SEEDER_PICTURE in (group.get("coverUrl") or "")):
            continue
        detail = viewer.request(f"/groups/{group['id']}")
        for client in clients.values():
            if client.request(f"/groups/{group['id']}").get("myRole") == "OWNER":
                print(f"Ảnh nhóm: {name}")
                if not dry_run:
                    url = upload(client, banner(models, photos, cache), "GROUP")
                    client.request(f"/groups/{group['id']}", {"name": name, "description": detail["description"],
                                                              "coverUrl": url}, method="PUT")
                done += 1
                break
    return done


def add_hearts(clients, post_ids, dry_run, seed=2023):
    """A few demo hearts on the older posts, which were written before posts could be liked."""
    rng = random.Random(seed)
    added = 0
    for post_id in post_ids:
        for client in rng.sample(list(clients.values()), rng.randrange(0, 9)):
            if dry_run:
                continue
            try:
                client.request(f"/posts/{post_id}/reactions", {"type": "heart"}, method="PUT")
                added += 1
            except HTTPError as exc:
                if exc.code not in (403, 404):  # a post this account may not see
                    raise
    return added


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", type=local_base_url, default=DEFAULT_BASE_URL)
    parser.add_argument("--password", default=DEFAULT_PASSWORD)
    parser.add_argument("--hearts", action="store_true", help="also add demo hearts to the refreshed posts")
    parser.add_argument("--redo-covers", action="store_true", help="draw the demo group covers again")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    photos = {key: value for key, value in json.loads(MANIFEST.read_text(encoding="utf-8")).items()
              if not key.startswith("_")}
    clients = {name: DemoApi(args.base_url, f"{name}@demo.local", args.password) for name in DEMO_USERS}
    cache = {}
    refreshed = []
    failed = 0
    for client in clients.values():
        for summary in list(own_posts(client)):
            try:
                post = client.request(f"/posts/{summary['id']}")
                if refresh_post(client, post, photos, cache, args.dry_run):
                    refreshed.append(post)
            except HTTPError as exc:
                failed += 1
                print(f"#{summary['id']}: HTTP {exc.code} {exc.read()[:300]!r}", file=sys.stderr)
    covers = refresh_group_covers(clients, photos, cache, args.dry_run, args.redo_covers)
    print(f"Bài đã đổi ảnh: {len(refreshed)}, lỗi: {failed}, ảnh nhóm: {covers}")
    if args.hearts:
        public = sorted(post["id"] for post in refreshed
                        if post["status"] == "AVAILABLE" and post["visibility"] == "PUBLIC" and not post.get("group"))
        print(f"Tim đã thả: {add_hearts(clients, public, args.dry_run)}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
