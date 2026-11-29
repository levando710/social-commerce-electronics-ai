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
