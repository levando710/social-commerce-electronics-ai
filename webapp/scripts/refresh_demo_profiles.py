"""Give the demo accounts real-looking avatars and profile covers, and the demo groups photo covers.

Runs against a local TechMarket only, through the public API, as the demo accounts. Portraits come from
randomuser.me, the other pictures from picsum.photos (Unsplash photos). Both are free to use as sample data;
they are fetched by fixed id, so every run gives the same person the same pictures. Running again uploads
the pictures again and replaces the current ones. Needs Pillow.
"""

import argparse
import io
import json
import sys
import time
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener
from uuid import uuid4

from PIL import Image

from refresh_demo_photos import DEMO_USERS
from seed_demo_listings import DEFAULT_BASE_URL, DEFAULT_PASSWORD, DemoApi, local_base_url

PHOTO_HOSTS = {"randomuser.me", "picsum.photos", "fastly.picsum.photos"}
MAX_IMAGE_BYTES = 5 * 1024 * 1024
AVATAR_SIDE = 400
COVER_SIZE = (1500, 500)
WOMEN = {"binh.tran", "em.hoang", "giang.dang", "ha.do", "linh.duong", "ngoc.trinh", "quynh.ho", "uyen.chu",
         "xuan.kieu", "cam.ton", "hanh.vo", "lan.luu", "oanh.cao"}
# randomuser.me portrait numbers picked by eye to suit Vietnamese names; the rest of the accounts get a
# picture without a face (pet, flower, object), as many people use on social networks.
WOMEN_FACES = [2, 8, 17, 27, 35, 44, 48, 51, 80, 85, 90]
MEN_FACES = [4, 26, 67, 90, 92, 45]
OBJECT_AVATARS = [40, 1003, 1025, 1062, 169, 63, 152, 82, 145, 200, 250, 239]
COVERS = [10, 11, 13, 16, 17, 28, 29, 46, 54, 66, 70, 77, 83, 987, 988, 989, 1015, 1016, 1018, 1036, 1039,
          1043, 1050, 1057, 110, 112, 128, 191, 204]
GROUP_COVERS = {
    "Hội mua bán iPhone cũ": 160,          # iPhone close-up
    "Laptop sinh viên giá rẻ": 2,          # laptop, notebook and coffee on a desk
    "Samsung Fan Club VN": 373,            # phone in hand
    "Đồ công nghệ Hà Nội": 342,            # street full of motorbikes
    "Đồ công nghệ Sài Gòn": 382,           # busy city road
    "Hội săn deal MacBook": 0,             # MacBook on a wooden table
    "Hội tai nghe Việt Nam": 26,           # gadgets and headphones laid out
    "Thanh lý nội bộ công ty ABC": 366,    # office keyboard and mouse
    "Game thủ Việt Nam": 96,               # game controller
}


class PhotoRedirect(HTTPRedirectHandler):
    """picsum.photos answers with a redirect to its CDN; follow it only to the allowed hosts."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        allowed(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


PHOTOS = build_opener(ProxyHandler({}), PhotoRedirect())


def allowed(url):
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.netloc not in PHOTO_HOSTS:
        raise ValueError(f"Nguồn ảnh không được phép: {url}")


def fetch(url):
    allowed(url)
    for attempt in range(4):
        try:
            with PHOTOS.open(Request(url, headers={"User-Agent": "demo-seeder"}), timeout=30) as response:
                data = response.read(MAX_IMAGE_BYTES + 1)
            break
        except HTTPError as exc:
            # randomuser.me sometimes refuses a burst of requests for a moment
            if exc.code not in {403, 429, 500, 502, 503} or attempt == 3:
                raise
            time.sleep(5 * (attempt + 1))
    if len(data) > MAX_IMAGE_BYTES:
        raise ValueError(f"Ảnh quá lớn: {url}")
    return Image.open(io.BytesIO(data)).convert("RGB")


def fit(image, size):
    """Crop to the aspect ratio of size from the centre, then scale to size."""
    w, h = image.size
    target = size[0] / size[1]
    if w / h > target:
        nw = round(h * target)
        image = image.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
    else:
        nh = round(w / target)
        image = image.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
    return image.resize(size, Image.LANCZOS)


def picsum(photo_id, size):
    return fit(fetch(f"https://picsum.photos/id/{photo_id}/{size[0]}/{size[1]}"), size)


def upload(client, image, purpose):
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=88)
    boundary = uuid4().hex
    head = (f'--{boundary}\r\nContent-Disposition: form-data; name="purpose"\r\n\r\n{purpose}\r\n'
            f'--{boundary}\r\nContent-Disposition: form-data; name="files"; filename="{purpose.lower()}.jpg"\r\n'
            f'Content-Type: image/jpeg\r\n\r\n')
    payload = head.encode("ascii") + buffer.getvalue() + f"\r\n--{boundary}--\r\n".encode("ascii")
    return client.request("/uploads/images", payload, f"multipart/form-data; boundary={boundary}")[0]["url"]


def pictures_for(user, women, men, objects, covers, load=True):
    """(avatar image, cover image) for one account; pops from the pools so no two accounts share one."""
    faces = women if user in WOMEN else men
    if faces:
        gender = "women" if user in WOMEN else "men"
        avatar_url = f"https://randomuser.me/api/portraits/{gender}/{faces.pop(0)}.jpg"
    else:
        avatar_url = f"https://picsum.photos/id/{objects.pop(0)}/{AVATAR_SIDE}/{AVATAR_SIDE}"
    cover = covers.pop(0)
    if not load:
        return None
    return fit(fetch(avatar_url), (AVATAR_SIDE, AVATAR_SIDE)), picsum(cover, COVER_SIZE)


def joined_groups(client):
    groups, page = [], 0
    while True:
        response = client.request(f"/groups?joined=true&page={page}&size=50")
        groups.extend(response["items"])
        page += 1
        if page >= response["totalPages"]:
            return groups


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", type=local_base_url, default=DEFAULT_BASE_URL)
    parser.add_argument("--password", default=DEFAULT_PASSWORD)
    parser.add_argument("--dry-run", action="store_true", help="Chỉ in ảnh sẽ dùng, không đăng nhập")
    parser.add_argument("--skip-users", action="store_true", help="Chỉ đổi ảnh bìa nhóm")
    parser.add_argument("--skip-groups", action="store_true", help="Chỉ đổi ảnh tài khoản")
    parser.add_argument("--start-at", help="Bắt đầu đổi ảnh tài khoản từ người này (vd. xuan.kieu)")
    args = parser.parse_args()

    women, men = list(WOMEN_FACES), list(MEN_FACES)
    objects, covers = list(OBJECT_AVATARS), list(COVERS)
    groups_left = dict(GROUP_COVERS)
    if args.start_at and args.start_at not in DEMO_USERS:
        parser.error(f"Không có tài khoản demo {args.start_at}.")
    reached = not args.start_at
    failed = []
    for user in DEMO_USERS:
        reached = reached or user == args.start_at
        email = f"{user}@demo.local"
        if args.dry_run:
            pool = women if user in WOMEN else men
            kind = (f"randomuser {'women' if user in WOMEN else 'men'}/{pool.pop(0)}" if pool
                    else f"picsum {objects.pop(0)}")
            print(f"{email}: avatar {kind}, bìa picsum {covers.pop(0)}")
            continue
        if not reached:
            # draw from the pools anyway, so each account keeps its pictures when resuming
            pictures_for(user, women, men, objects, covers, load=False)
            continue
        try:
            client = DemoApi(args.base_url, email, args.password)
        except HTTPError as exc:
            print(f"Bỏ qua {email}: không đăng nhập được ({exc.code}).", file=sys.stderr)
            continue
        try:
            if not args.skip_users:
                avatar, cover = pictures_for(user, women, men, objects, covers)
                client.request("/users/me/images", {"avatarUrl": upload(client, avatar, "AVATAR"),
                                                    "coverUrl": upload(client, cover, "COVER")}, method="PATCH")
                print(f"Đã đổi ảnh: {email}")
            if args.skip_groups or not groups_left:
                continue
            for group in joined_groups(client):
                photo = groups_left.get(group["name"])
                if photo is None or group.get("myRole") not in {"OWNER", "ADMIN"}:
                    continue
                if group.get("status") != "ACTIVE":  # the seeder locks one group on purpose; it cannot be edited
                    del groups_left[group["name"]]
                    print(f"Bỏ qua nhóm bị khóa: {group['name']}")
                    continue
                detail = client.request(f"/groups/{group['id']}")
                url = upload(client, picsum(photo, COVER_SIZE), "GROUP")
                client.request(f"/groups/{group['id']}", {"name": detail["name"],
                                                           "description": detail.get("description"),
                                                           "coverUrl": url}, method="PUT")
                del groups_left[group["name"]]
                print(f"Đã đổi ảnh bìa nhóm: {group['name']}")
        except (HTTPError, OSError, ValueError) as exc:
            failed.append(user)
            print(f"Lỗi với {email}: {exc}", file=sys.stderr)
    if args.dry_run:
        for name, photo in GROUP_COVERS.items():
            print(f"Nhóm {name}: bìa picsum {photo}")
    if failed:
        print(f"Chạy lại cho các tài khoản lỗi, vd. --start-at {failed[0]}", file=sys.stderr)
    if not args.dry_run and not args.start_at and groups_left and not args.skip_groups:
        print(f"Không tìm thấy chủ nhóm demo cho: {', '.join(groups_left)}", file=sys.stderr)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        main()
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        sys.exit(f"Không thể đổi ảnh demo: {exc}")
