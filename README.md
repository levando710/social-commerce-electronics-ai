# Gợi ý và tư vấn hội thoại đa phương thức cho thiết bị điện tử

Đồ án nghiên cứu hệ thống tư vấn và gợi ý sản phẩm điện tử cho mạng xã hội thương mại, kết hợp bốn thành phần:

- **Multimodal RAG:** truy hồi lai (BM25, vector văn bản MiniLM, vector ảnh CLIP, hợp nhất theo hạng), kiểm ràng buộc thông số, sinh câu trả lời có viện dẫn và từ chối khi thiếu bằng chứng.
- **Hệ gợi ý trên đồ thị:** đồ thị dị thể người dùng–sản phẩm–nội dung–thông số, so với Popularity, LightGCN, VBPR, BM3.
- **Học tương phản đồ thị (GCL)** để tăng độ bền khi thiếu tương tác.
- **Co-Guiding:** cơ chế để kết quả truy hồi và gợi ý hướng dẫn lẫn nhau, cùng các biến thể học kết hợp.

Ngoài ra có một mô-đun định giá tin đăng (CatBoost, khoảng giá và độ tin cậy) tách riêng trong `pricing/`, và một nền tảng mạng xã hội thương mại chạy được trong [`webapp/`](webapp/README.md) tích hợp tìm kiếm, trợ lý, gợi ý và gợi ý giá.

## Nền tảng web

```powershell
cd webapp/backend
$env:SPRING_PROFILES_ACTIVE = 'dev,demo'
docker compose up -d --build
cd ../frontend
npm install
npm run dev      # http://localhost:3000
```

Cần Docker và Node.js. Lần đóng gói đầu tải các bộ mã hóa nên lâu. Phần nền mạng xã hội phát triển từ TechMarket (xem [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)); chi tiết tích hợp ở [webapp/docs/AI_INTEGRATION.md](webapp/docs/AI_INTEGRATION.md).

## Thí nghiệm theo ba nhóm hàng

Điện thoại, laptop và tai nghe: truy hồi có kiểm ràng buộc (C1, C2) và gợi ý (C3, C5). Giao thức ghi trước nằm ở `config/experiments/`; cách chạy lại ở mục [Chạy lại thí nghiệm chính](#chạy-lại-thí-nghiệm-chính). Theo tiêu chí đặt trước, C1 đạt so với BM25 và truy hồi lai không kiểm; C2, C3 và C5 không đạt.

Kết quả, phương pháp và phân tích giới hạn được trình bày trong [báo cáo](docs/reports/BAO_CAO_NGHIEN_CUU_GNN_GCL_MULTIMODAL_RAG.md) (chương 1–2); đề cương ở [docs/requirements](docs/requirements/De_cuong_Mang_xa_hoi_thuong_mai_do_dien_tu.md).

## Dữ liệu thực nghiệm

| Bộ dữ liệu | Vai trò |
|---|---|
| Amazon Reviews 2023, Electronics (kèm ảnh) | Thực nghiệm chính: truy hồi, gợi ý, GCL, Co-Guiding, joint |
| Amazon Reviews 2023, Baby_Products | Bộ gợi ý thứ hai |
| MIND-small | Bộ gợi ý thứ ba, chỉ văn bản |
| SWAP, VOGUE | Truy vấn hội thoại và truy hồi ngoài miền |
| Điện thoại | Kiểm tra ngành hàng và định giá |

Dữ liệu không nằm trong repository; xem [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) và cách tải lại ở [docs/REPRODUCIBILITY.md](docs/REPRODUCIBILITY.md).

## Cấu trúc thư mục

```text
DATN/
├── docs/
│   ├── reports/                # Báo cáo (Markdown và Word)
│   ├── requirements/           # Đề cương
│   ├── ARCHITECTURE.md        # Ranh giới module
│   └── REPRODUCIBILITY.md     # Cách chạy lại từng thực nghiệm
├── rag/
│   ├── src/phone_assistant/    # Mã nghiên cứu theo package chức năng
│   ├── src/run.py              # Điểm vào chung cho các lệnh
│   ├── scripts/                # Launcher PowerShell cho từng thực nghiệm
│   ├── tests/                  # Kiểm thử
│   ├── docs/                   # Mô tả phương pháp, hình gốc (SVG, draw.io), tài liệu tham khảo
│   ├── data/fixtures/          # Tập nhỏ phục vụ kiểm thử
│   └── requirements/
├── pricing/                    # Mô-đun định giá
├── webapp/                     # Nền tảng web: backend, frontend, dịch vụ AI
├── tools/, tests/              # Kiểm tra cấu trúc và số liệu báo cáo
├── config/                     # Đăng ký module và ánh xạ đường dẫn
└── requirements/               # Nhóm cài đặt chung
```

Kết quả đánh giá (`rag/artifacts/evaluation`) và mô hình gợi ý giá đang dùng (`webapp/ai-service/price_model`) có trong Git. Dữ liệu tải về, bộ nhớ đệm và trọng số mô hình gợi ý được tạo cục bộ trong `rag/data`, `rag/artifacts`, `pricing/data` và `pricing/artifacts`, và không nằm trong Git.

## Cài đặt

Python 3.10, chạy từ thư mục gốc trong PowerShell:

```powershell
py -3.10 -m venv .venvs/rag
.venvs/rag/Scripts/python.exe -m pip install torch==2.14.1 --index-url https://download.pytorch.org/whl/cpu
.venvs/rag/Scripts/python.exe -m pip install -r requirements/rag.txt
py -3.10 -m venv .venvs/pricing
.venvs/pricing/Scripts/python.exe -m pip install -r requirements/pricing.txt
```

Các lockfile Windows trong `rag/requirements` và `pricing/requirements` ghi môi trường đã dùng; chúng không bảo đảm cài nguyên trạng trên mọi nền tảng.

## Chạy lại thí nghiệm chính

Phần này áp dụng cho C1, C2, C3, C5 và thí nghiệm hệ số của nền tảng. Các thí nghiệm khảo sát nền có lệnh riêng trong [docs/REPRODUCIBILITY.md](docs/REPRODUCIBILITY.md). Cài môi trường theo mục [Cài đặt](#cài-đặt) trước. Mọi lệnh chạy từ thư mục gốc, viết tắt:

```powershell
$py = '.venvs/rag/Scripts/python.exe'
& $py rag/src/run.py <tên lệnh> --help    # xem tham số của một lệnh
```

| Mục | Giá trị |
|---|---|
| Phiên bản mã | Tag `bao-cao-2026-11-28` cho C1, C2, C3, C5; commit `d8076b6` cho thí nghiệm hệ số |
| Seed | Chia tập: 20261126; dò tham số: 42; chạy cuối: 42–46 |
| Giao thức | `config/experiments/retrieval_study_v1.json`, `group_study_v1.json`, `web_coefficients_v1.json` |
| Kết quả đã công bố | `rag/artifacts/evaluation/` |

Kết quả đã công bố nằm sẵn trong kho. Để không ghi đè, dùng `--output <thư mục mới>` cho cả chuỗi lệnh đánh giá.

### Bước 1. Dữ liệu chung

Tải metadata Amazon Reviews 2023 (khoảng 9 GB) và hai tệp đánh giá 5-core, rồi chia tập:

```powershell
& $py rag/src/run.py fetch_amazon_5core
& $py rag/src/run.py fetch_electronics_5core
& $py rag/src/run.py fetch_amazon_group_metadata
& $py rag/src/run.py build_group_catalog --filter --report
& $py rag/src/run.py prepare_product_groups
```

### Bước 2. Gợi ý (C3, C5): cần GPU

Đã chạy trên Kaggle T4 x2. Các lệnh `package_*` chỉ tạo thư mục tải lên; đẩy lên bằng `kaggle datasets create` và `kaggle kernels push` với tài khoản của bạn.

| Việc | Lệnh | Thời gian |
|---|---|---|
| Vector văn bản và ảnh | `package_kaggle_features`, rồi chạy notebook; đặt kết quả ở `rag/artifacts/cache/group_features_v1` | khoảng 40 phút |
| Dò tham số trên validation | `package_kaggle_training <chung> --slug <tên> --phases tune` | khoảng 4 giờ 40 phút |
| Chạy cuối 5 seed, chấm test một lần | `package_kaggle_training <chung> --slug <tên> --phases reference final --previous <notebook dò tham số>` | khoảng 3 giờ 25 phút |
| Ánh xạ sản phẩm mới (C3) | `package_kaggle_training <chung> --slug <tên> --phases cold --previous <notebook chạy cuối>` | khoảng 6 phút |
| Phân tích (CPU) | `analyze_group_study`, rồi `describe_group_study --output <thư mục>` | vài phút |

`<chung>` là `--owner <tài khoản Kaggle> --data-dataset <tài khoản/dataset tập chia> --feature-kernel <tài khoản/notebook tạo vector>`.

### Bước 3. Truy hồi (C1, C2): chạy trên CPU

Kênh ảnh dùng lại vector ở `rag/artifacts/cache/group_features_v1`, nên phải xong dòng đầu của bước 2. Cần [Codex CLI](https://github.com/openai/codex) đã đăng nhập, vì câu hỏi và nhãn do mô hình ngôn ngữ tạo. Mã hóa e5 mất vài giờ trên máy 4 luồng. Chạy đúng thứ tự:

```powershell
$codex = '<đường dẫn codex.exe>'
$out = 'rag/artifacts/evaluation/retrieval_study_chay_lai'
& $py rag/src/run.py prepare_search_catalog
& $py rag/src/run.py generate_search_queries --codex $codex
& $py rag/src/run.py translate_search_queries --codex $codex
& $py rag/src/run.py evaluate_retrieval_study --stage encode --output $out
& $py rag/src/run.py judge_retrieval_study --stage requirements --codex $codex --output $out
& $py rag/src/run.py evaluate_retrieval_study --stage tune --output $out
& $py rag/src/run.py judge_retrieval_study --stage validation --codex $codex --output $out
& $py rag/src/run.py evaluate_retrieval_study --stage lock --output $out
& $py rag/src/run.py evaluate_retrieval_study --stage test --output $out      # chỉ chạy một lần
& $py rag/src/run.py judge_retrieval_study --stage test --codex $codex --output $out
& $py rag/src/run.py evaluate_retrieval_study --stage analyse --output $out
```

Mô hình ngôn ngữ có thể viết câu hỏi và chấm nhãn khác đi, nên số chạy lại có thể lệch so với báo cáo. Cách chấm tay bởi hai người ở [mục 3.0 của REPRODUCIBILITY](docs/REPRODUCIBILITY.md).

### Bước 4. Hệ số của nền tảng

Cần xong bước 1 và `prepare_search_catalog`, `generate_search_queries`, `translate_search_queries` của bước 3. Phần gợi ý cần thêm RetailRocket (`events.csv`, `item_properties_*.csv`, `category_tree.csv`) trong `rag/data/external/retailrocket/raw`; phần cổng giá cần dữ liệu và kết quả huấn luyện ở `pricing/artifacts/price_listing_v1` (xem [pricing/README.md](pricing/README.md)).

Giao thức so với cấu hình web **trước khi dò**, còn mã hiện tại đã mang hệ số mới nên script sẽ dừng và báo lỗi. Vì vậy chạy trên một nhánh tạm với dịch vụ AI ở bản cũ:

```powershell
git switch -c chay-lai-he-so d8076b6
git checkout 682dd1e~1 -- webapp/ai-service
& $py tools/web_coefficients/search/run.py
& $py tools/web_coefficients/retailrocket/prepare.py
& $py tools/web_coefficients/recommend/run.py
& $py tools/web_coefficients/price_gate/run_price_gate.py
```

Trước khi chạy:

- Sửa hằng `CODEX` trong `tools/web_coefficients/search/rewrite.py` thành đường dẫn Codex trên máy bạn.
- Chuyển `rag/artifacts/evaluation/web_coefficients_v1` sang chỗ khác. `search/run.py` bỏ qua bước nào đã có kết quả.

## Kiểm tra

```powershell
tools/Verify-Project.ps1
```

Lệnh chạy toàn bộ kiểm thử, kiểm tra cấu trúc và đối chiếu số liệu trong báo cáo với tệp kết quả. Không cần dữ liệu, mạng hay khóa API.

## Chạy ứng dụng

```powershell
# Tư vấn hội thoại (cần dữ liệu, chỉ mục và checkpoint đã chuẩn bị); mặc định không gọi API
powershell -NoProfile -File rag/scripts/run_handset_offline.ps1
# Định giá
powershell -NoProfile -File tools/Run-Pricing.ps1
```

Chat mặc định ở `http://127.0.0.1:7860`. Khóa API (OpenAI, Gemini, Hugging Face) là tùy chọn và đặt trong `rag/.env` (xem `.env.example`); không đưa khóa vào Git.

## Tài liệu

- [Báo cáo chương 1–2](docs/reports/BAO_CAO_NGHIEN_CUU_GNN_GCL_MULTIMODAL_RAG.md)
- [Tái lập kết quả](docs/REPRODUCIBILITY.md)
- [Kiến trúc](docs/ARCHITECTURE.md)
- [Cấu trúc package RAG](rag/docs/PACKAGES.md) và [định giá](pricing/docs/PACKAGES.md)
