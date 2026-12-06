"""16 bài đăng mẫu nhóm tự soạn cho notebook trình diễn (không phải bài bán thật)."""
import json
from pathlib import Path

D, L, T = "dien-thoai", "laptop", "tai-nghe"
HN, HCM, DN = "Hà Nội", "TP. Hồ Chí Minh", "Đà Nẵng"


def specs(**values):
    return values


def wireless(noise, colour):
    return {"connectivity": "wireless", "noiseCancelling": noise, "color": colour}


# (tiêu đề, mô tả, ngành, hãng, mẫu, giá, tình trạng, %, thông số, mẫu ảnh, màu ảnh, nơi bán)
ROWS = [
    ("iPhone 14 128GB màu tím", "Máy đẹp, dùng giữ gìn, chụp ảnh rõ nét.", D, "Apple", "iPhone 14", 8500000,
     "LIKE_NEW", 99, specs(storageGb=128, ramGb=6, color="Tím", batteryHealth=91), "iPhone 14", "Tím", HN),
    ("iPhone 14 256GB màu xanh", "Máy còn bảo hành, kèm hộp.", D, "Apple", "iPhone 14", 9900000,
     "LIKE_NEW", 98, specs(storageGb=256, ramGb=6, color="Xanh", batteryHealth=93), "iPhone 14", "Xanh", HN),
    ("iPhone 13 Pro 128GB màu bạc", "Màn hình 120Hz mượt, có vài vết xước nhẹ ở viền.", D, "Apple",
     "iPhone 13 Pro", 7200000, "GOOD", 95, specs(storageGb=128, ramGb=6, color="Bạc", batteryHealth=84),
     "iPhone 13 Pro", "Bạc", HCM),
    ("Samsung Galaxy S23 8GB/128GB đen", "Chip mạnh, chơi game tốt, máy nhỏ gọn.", D, "Samsung", "Galaxy S23",
     7900000, "LIKE_NEW", 97, specs(storageGb=128, ramGb=8, color="Đen", cpu="Snapdragon 8 Gen 2"),
     "Galaxy S23", "Đen", HN),
    ("Samsung Galaxy A54 8GB/256GB trắng", "Pin dùng cả ngày, phù hợp học sinh sinh viên.", D, "Samsung",
     "Galaxy A54", 5200000, "GOOD", 94, specs(storageGb=256, ramGb=8, color="Trắng"), "Galaxy A54", "Trắng", HN),
    ("Xiaomi Redmi Note 12 xanh", "Máy giá rẻ, màn hình lớn.", D, "Xiaomi", "Redmi Note 12", 3100000, "GOOD", 92,
     specs(storageGb=128, color="Xanh"), "Redmi Note 12", "Xanh", DN),
    ("OPPO Reno8 T cam", "Camera selfie đẹp, ít dùng.", D, "OPPO", "Reno8 T", 4300000, "LIKE_NEW", 98,
     specs(storageGb=256, ramGb=8, color="Cam"), "Reno8 T", "Cam", HN),
    ("MacBook Air M1 8GB 256GB xám", "Pin lâu, máy mỏng nhẹ cho văn phòng.", L, "Apple", "MacBook Air M1",
     11500000, "GOOD", 95, specs(storageGb=256, ramGb=8, color="Xám", cpu="Apple M1"), "MacBook Air M1", "Xám", HN),
    ("Dell XPS 13 9310 i7 16GB 512GB bạc", "Màn đẹp, vỏ nhôm, dùng cho lập trình.", L, "Dell", "XPS 13 9310",
     13500000, "GOOD", 93, specs(storageGb=512, ramGb=16, color="Bạc", cpu="Core i7-1165G7", screenInch=13.4),
     "XPS 13 9310", "Bạc", HN),
    ("Lenovo ThinkPad T14 Gen 2 i5 16GB", "Bàn phím tốt, bền bỉ.", L, "Lenovo", "ThinkPad T14 Gen 2", 8500000,
     "GOOD", 90, specs(storageGb=512, ramGb=16, color="Đen", cpu="Core i5-1135G7", screenInch=14),
     "ThinkPad T14 Gen 2", "Đen", HCM),
    ("HP EliteBook 840 G8 i5 8GB 256GB", "Máy doanh nghiệp thanh lý.", L, "HP", "EliteBook 840 G8", 7900000,
     "FAIR", 85, specs(storageGb=256, ramGb=8, color="Bạc", cpu="Core i5-1145G7", screenInch=14),
     "EliteBook 840 G8", "Bạc", HN),
    ("ASUS ZenBook 14 UX425 xám", "Nhẹ, sạc nhanh.", L, "ASUS", "ZenBook 14 UX425", 10500000, "GOOD", 92,
     specs(storageGb=512, color="Xám", screenInch=14), "ZenBook 14 UX425", "Xám", HN),
    ("Sony WH-1000XM5 màu đen", "Chống ồn tốt, đệm tai còn mới.", T, "Sony", "WH-1000XM5", 4200000, "LIKE_NEW", 97,
     wireless(True, "Đen"), "WH-1000XM5", "Đen", HN),
    ("JBL Tune 510BT màu xanh", "Tai nghe chụp tai không dây giá rẻ.", T, "JBL", "Tune 510BT", 550000, "GOOD", 90,
     wireless(False, "Xanh"), "Tune 510BT", "Xanh", DN),
    ("AirPods Pro 2 màu trắng", "Đủ hộp, nghe gọi rõ.", T, "Apple", "AirPods Pro 2", 2900000, "LIKE_NEW", 96,
     wireless(True, "Trắng"), "AirPods Pro 2", "Trắng", HN),
    ("Samsung Galaxy Buds2 Pro tím", "Nhét tai chống ồn, nhỏ gọn.", T, "Samsung", "Galaxy Buds2 Pro", 1900000,
     "GOOD", 93, wireless(True, "Tím"), "Galaxy Buds2 Pro", "Tím", HN),
]
KEYS = ("title", "description", "categorySlug", "brand", "model", "price", "condition", "conditionPercent", "specs",
        "anhMau", "anhMauSac", "location")

path = Path(__file__).with_name("bai_dang.json")
path.write_text(json.dumps([{"id": number, **dict(zip(KEYS, row))} for number, row in enumerate(ROWS, 1)],
                           ensure_ascii=False, indent=1), encoding="utf-8")
print(len(ROWS), "bài mẫu ->", path.name)
