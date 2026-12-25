# Tạo bài đăng minh hoạ

Chuẩn bị metadata Amazon Reviews 2023 dạng JSONL hoặc JSONL.GZ trên máy. Nên dùng
các tệp thuộc nhóm Electronics và Cell Phones and Accessories.

```powershell
python scripts/seed_demo_listings.py --metadata meta_Electronics.jsonl.gz meta_Cell_Phones_and_Accessories.jsonl.gz --dry-run
python scripts/seed_demo_listings.py --metadata meta_Electronics.jsonl.gz meta_Cell_Phones_and_Accessories.jsonl.gz
```

Bật backend với hồ sơ `demo` để dùng tài khoản mặc định `an.nguyen@demo.local`.
Có thể đổi tài khoản qua `--email` và `--password`. Địa chỉ mặc định là
`http://localhost:8080`. Dùng `--base-url` để đổi cổng trên localhost hoặc 127.0.0.1.

Dùng `--seed` để lặp lại mẫu với cùng tệp và cùng danh mục thương hiệu.
`--per-group` mặc định là 25, `--vnd-rate` mặc định là 25000 VND/USD.
`--dry-run` in mẫu dựa trên danh mục thương hiệu mặc định và chạy hoàn toàn cục bộ.
Khi đăng thật, script dùng thương hiệu đang hoạt động trên backend, bỏ qua mục
thiếu thương hiệu phù hợp hoặc trùng tiêu đề với bài hiện có của tài khoản.
Một lượt đăng đầy đủ có thể mất nhiều thời gian vì script chờ theo phản hồi
`Retry-After` của backend.

## Bổ sung thông số cho bài minh hoạ

`enrich_demo_specs.py` đọc tiêu đề các bài minh hoạ và thêm CPU, card đồ họa, hệ điều hành, độ phân giải, camera, pin…
khi tiêu đề ghi rõ đúng một giá trị. Không ghi đè thông số đã có. Chạy thử trước bằng `--dry-run`; mỗi tài khoản đã
đăng bài là một tham số `--email`.

```powershell
python scripts/enrich_demo_specs.py --dry-run --email an.nguyen@demo.local --email binh.tran@demo.local
```

## Ảnh cho bài demo cũ (`refresh_demo_photos.py`)

`DemoDataSeeder` tự vẽ ảnh xám cho bài và nhóm demo. Script này thay bằng ảnh sản phẩm liệt kê trong
`demo_photos.json` (ảnh quảng cáo từ metadata Amazon Reviews 2023 và oppo.com — chỉ dùng cho dữ liệu demo trên máy
mình, không phát tán). Cần Pillow và backend đang chạy ở `localhost:8080`.

```bash
python refresh_demo_photos.py --dry-run   # xem trước, không ghi gì
python refresh_demo_photos.py --hearts    # đổi ảnh bài và ảnh nhóm, thả thêm tim demo
```

Chạy lại không đổi bài đã có ảnh mới (nhưng `--hearts` chỉ thả tim cho bài vừa đổi ảnh).

## Tài liệu tri thức của trợ lý (`load_knowledge.py`)

Tải các file `.md` trong `docs/knowledge/` lên trợ lý bằng tài khoản admin của hệ thống chạy trên máy:

```powershell
python scripts/load_knowledge.py            # bỏ qua tài liệu đã có
python scripts/load_knowledge.py --replace  # nạp lại sau khi sửa file
```

Cũng có thể thêm, xem, xóa tài liệu ở trang quản trị, mục Knowledge Base.

## Bài đăng từ Chợ Tốt (`seed_chotot_listings.py`)

Lấy tin điện thoại, laptop, tai nghe công khai trên Chợ Tốt, làm sạch theo dữ liệu bài đăng của hệ thống rồi đăng
dưới các tài khoản demo, một phần vào nhóm hợp chủ đề (iPhone, MacBook, Samsung, Hà Nội, Sài Gòn, game…). Ảnh và
nội dung là của người bán trên Chợ Tốt: chỉ dùng làm dữ liệu demo trên máy mình, không phát tán.

```powershell
python scripts/seed_chotot_listings.py crawl              # 1000 tin mỗi loại → scripts/.cache/chotot_listings.json
python scripts/seed_chotot_listings.py post --dry-run     # xem tin nào sẽ về tài khoản nào
python scripts/seed_chotot_listings.py post               # đăng; chạy lại chỉ đăng phần còn thiếu
```

Bước `crawl` bỏ tin của shop bán nhiều máy, nhiều giá trong một tin, tin trả góp, thu mua, hàng nhái, máy lỗi,
phụ kiện; xóa số điện thoại, Zalo, Facebook, địa chỉ, tên người bán khỏi mô tả; nhận hãng, mẫu máy theo danh mục
của hệ thống và tách RAM, bộ nhớ, CPU, card, màn hình, % pin, kết nối, chống ồn vào `specs`. Đọc file JSON trước
khi đăng. `--per-category` đổi số tin mỗi loại.

Backend giới hạn 20 bài/giờ mỗi tài khoản, nên 3000 bài cho 29 tài khoản mất khoảng 5 giờ; script tự chờ khi bị
giới hạn. Muốn nhanh, chạy backend với `RATE_LIMIT_ENABLED=false` trong lúc đăng.

## Ảnh đại diện, ảnh bìa tài khoản và nhóm (`refresh_demo_profiles.py`)

Đổi ảnh vẽ chữ của các tài khoản demo sang chân dung (randomuser.me) hoặc ảnh thú cưng, đồ vật, phong cảnh
(picsum.photos), và ảnh bìa nhóm theo chủ đề nhóm. Ảnh lấy theo id cố định nên chạy lại vẫn ra cùng ảnh.

```powershell
python scripts/refresh_demo_profiles.py --dry-run
python scripts/refresh_demo_profiles.py                    # --start-at xuan.kieu để chạy tiếp từ một tài khoản
```
