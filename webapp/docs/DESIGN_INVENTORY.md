# DESIGN_INVENTORY — TechMarket × bộ thiết kế "Mint Trust"

> Tài liệu kiểm kê thiết kế cho frontend `webapp/frontend` (React 18 + Vite, JavaScript/JSX, CSS thuần, react-router 6).
> Người đọc: chủ dự án và các coding agent sẽ code theo `webapp/docs/UI_PLAN.md`.
> Ngày lập: 29/11/2026 · nhánh `feature/ui-reactions`.

---

## 0. Nguồn và cách đo

| Nguồn | Đường dẫn |
|---|---|
| Thiết kế gốc (nguồn chân lý duy nhất) | `C:\Users\Khanh\Downloads\giao diện FE\*.svg` — 9 luồng, `Style tile.svg`, `🧩 Components · Mint Trust.svg` |
| Ảnh PNG 1:1 đã render | `C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\png\` |
| Ảnh cắt theo màn hình (tile) | `C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\` |
| Script đo (Python, chạy bằng `python -I`) | cùng thư mục scratchpad: `dump.py` (rect/circle), `dumpp.py` (path), `caps.py` + `firstglyph.py` (cỡ chữ), `seg.py`/`crop.py`/`crop2.py` (cắt tile), `icons_extract.py` (tách icon), `render/render.js` + `render/icons_png.js` (render bằng resvg) |

**Quy ước tên tile:** `flowNN_sK.png` = màn hình thứ K (từ trái sang) của Luồng NN, đã cắt kèm 60px phía trên;
`flowNN_sK_stateM.png` = thẻ trạng thái/ngoại lệ thứ M nằm dưới màn hình K; `flowNN_states_sheet.png` = gom mọi thẻ trạng thái của luồng;
`components_part1..4.png` = sheet Components; `icons_contact.png` = contact sheet icon đã tách; `transitions2.png` = nhãn chuyển màn giữa các màn hình.

**Toạ độ khung màn hình trong SVG:** mỗi màn hình rộng **1280px**, đặt tại `x = 100 + 1600·(K−1)`, `y = 240`; header app cao 56px nên nội dung bắt đầu ở `y = 296`.
Ví dụ đo màn K=2 luồng 02: `python -I dump.py "02 ·" 1700 296 1280 1000 20` (in mọi rect rộng ≥ 20px kèm toạ độ tương đối, `rx`, `fill`, `stroke`).

**Cách đo:** màu, bán kính, kích thước, viền, bóng lấy trực tiếp từ thuộc tính XML (`fill`, `stroke`, `rx`, `width/height`, `<filter>`).
Chữ trong SVG đã bị chuyển thành path, nên **cỡ chữ là suy ra** từ chiều cao chữ hoa/chữ số (cap-height của Be Vietnam Pro = 0.74em, đã kiểm bằng file font)
và **độ đậm suy ra** từ bề rộng nét đứng (Regular 0.098em, Medium 0.117em, SemiBold 0.136em, Bold 0.154em). Sai số cỡ chữ ±1px; độ đậm có thể lệch một bậc.

**Lưu ý:** thư mục scratchpad là tạm, có thể bị dọn. Nếu mất, render lại PNG bằng `render/render.js` từ SVG gốc rồi chạy `seg.py` → `crop.py` → `crop2.py`
(hoặc nhờ chủ dự án export lại PNG từ Figma, xem mục 10).

---

## 1. Kết luận chính

1. **Một theme duy nhất: "THEME 01 · Mint Trust", nền sáng.** Không có theme tối trong thiết kế → **không làm dark theme**, không khai báo `prefers-color-scheme`.
2. **Thương hiệu trong thiết kế là "TechSwap" (logo chữ "TS")**, còn app hiện tại là "TechMarket" (logo "TM"). Cần chủ dự án chốt (Câu hỏi Q1).
3. **Font: Be Vietnam Pro** (Style tile: "Tiếng Việt đủ dấu · Bold / Regular"). Đo thực tế còn thấy SemiBold (600) và có thể Medium (500) → nạp 400/500/600/700.
4. **Kích thước khung thiết kế 1280px**, chỉ có giao diện desktop. Không có thiết kế mobile/tablet.
5. **Icon: 52 icon nét 24×24, stroke 2, round cap/join** (họ Lucide) trên sheet Components + 2 biến thể tô đặc (`star-filled` lấy từ thiết kế, `heart-filled` tự vẽ cùng quy tắc). Đã tách vào `webapp/frontend/src/assets/icons/` (54 file).
6. Giao diện hiện tại (đơn sắc đen-xám, icon emoji/ký tự) **khác hoàn toàn** thiết kế → gần như toàn bộ CSS và markup trình bày phải viết lại; logic/API giữ nguyên.
7. Nhiều phần tử trong thiết kế **chưa có backend** (OCR, dữ liệu định giá, Knowledge Base tài liệu, danh sách phiên đăng nhập, gợi ý theo dõi, lượt xem/lượt lưu trên thẻ bài, chip thông số trên thẻ bài…) — xem mục 7.
8. **Reaction (thả tim)**: backend đã có `ReactionController` (`PUT/DELETE/GET /api/v1/posts/{postId}/reactions`), `PostSummary` và `PostDetail` đã có `reactionCount`, `isReacted`. Icon `heart` có sẵn trong sheet; thiết kế chưa có vị trí/màu cho tim → theo brief: mục đầu tiên của hàng hành động thẻ bài.

---

## 2. Design tokens

Tất cả khai báo **một lần** trong `webapp/frontend/src/styles/tokens.css`. Component chỉ dùng `var(--…)`; không hard-code màu, cỡ chữ, bán kính, bóng.

### 2.1 Màu

| Token (semantic) | Giá trị | Nguồn / nơi dùng |
|---|---|---|
| `--color-primary` | `#0E9F6E` | Style tile "Primary". Nút chính, tab active, link xanh, chấm online, toggle bật, checkbox/radio chọn, viền input focus, icon nav active |
| `--color-on-primary` | `#FFFFFF` | Chữ/icon trên nền primary |
| `--color-primary-soft` | `#E6F4EE` | Nền nav item active, nút "soft", chip lọc đang chọn, badge "Đang bán", thông báo chưa đọc, hàng bảng đang chọn, khung hero auth, nền icon tròn của nav |
| `--color-price` | `#0E9F6E` | Style tile "Price" (cùng mã với primary nhưng là vai trò riêng) — mọi con số giá |
| `--color-ai` | `#6D5EF6` | Style tile "AI accent": nút AI, viền thẻ AI, icon AI, chart "Lượt hỏi chatbot" |
| `--color-on-ai` | `#FFFFFF` | Chữ/icon trên nền AI |
| `--color-ai-soft` | `#ECEAFE` | Nền badge AI ("AI", "Bạn là Chủ nhóm", "Chủ nhóm"), hộp "Giá gợi ý từ AI", mục lịch sử AI đang chọn, thông báo hết lượt hỏi |
| `--color-text` | `#0E1F1A` | Style tile "Text" — chữ chính, icon mặc định |
| `--color-text-muted` | `#5B6F68` | Chữ phụ, meta, placeholder, icon phụ, nhãn tab chưa chọn |
| `--color-text-inverse` | `#FFFFFF` | Chữ trên nền tối (trình xem ảnh) |
| `--color-bg` | `#F6FAF8` | Style tile "Background" — nền trang |
| `--color-surface` | `#FFFFFF` | Style tile "Surface" — thẻ, header, sidebar, modal |
| `--color-surface-2` | `#E3F1EC` | Style tile "Surface 2" — nền avatar chữ, ô tìm kiếm header, placeholder ảnh, chip thông số, bong bóng bình luận/tin nhắn đến, header bảng admin, ô nhập tin nhắn, nút icon tròn header |
| `--color-surface-subtle` | `#F6FAF8` | Hộp thông số trong chi tiết bài, ô nhập bình luận, khung xem trước đối tượng trong modal báo cáo (cùng mã với `--color-bg`) |
| `--color-border` | `#DCE7E2` | Style tile "Border" — viền thẻ/input/nút outline, đường kẻ |
| `--color-danger` | `#E5484D` | Nút nguy hiểm, viền/nhãn lỗi, badge đếm đỏ |
| `--color-danger-soft` | `#FCE9EA` | Nền thông báo lỗi, badge "Đã bị ẩn", icon tròn xác nhận xoá/chặn, mục menu "Chặn" |
| `--color-danger-border` | `#F3C9CB` | Viền thẻ "Chủ nhóm" (vùng nguy hiểm) ở Cài đặt nhóm |
| `--color-warning` | `#D97706` | Chữ/icon cảnh báo, sao đánh giá, thanh phân bố đánh giá |
| `--color-warning-soft` | `#FDF1DF` | Nền cảnh báo, badge "Chờ xử lý", icon tròn cảnh báo |
| `--color-rating` | `#D97706` | Sao đánh giá (vai trò riêng, cùng mã warning) |
| `--color-neutral-soft` | `#EAF0ED` | Badge trung tính ("Công khai", "Bạn bè", "Nhóm", "MEMBER", "Đã bán", "ADMIN") |
| `--color-media-bg` | `#13241F` | Nền vùng xem ảnh trong modal chi tiết bài; khung xem trước ảnh OCR |
| `--color-overlay` | `rgba(14, 31, 26, 0.55)` | Lớp phủ sau modal (`#0E1F1A` + `fill-opacity 0.55`). Admin luồng 09 dùng 0.5 → coi là cùng token |
| `--color-overlay-strong` | `rgba(14, 31, 26, 0.6)` | Nút tròn 22px "×" xoá ảnh đã tải trong modal báo cáo |
| `--opacity-disabled` | `0.45` | Mọi nút/control vô hiệu (thiết kế dùng `<g opacity="0.45">`, ví dụ nút xanh nhạt "Tạo tài khoản", nút hồng "Gửi báo cáo") |

Không dùng: `#E6F4EE` làm nền bảng vẽ (canvas Figma), `#9747FF` (viền nét đứt của component-set Figma), cam viền nhãn "Ngoại lệ" (chú thích luồng) — đây là chú thích, **không phải UI**.
Gradient `#E3F1EC → #0E1F1A 85%` chỉ có ở "story card" trong sheet Components, không màn nào dùng (xem Q12).

### 2.2 Chữ

`--font-family-base: "Be Vietnam Pro", system-ui, -apple-system, "Segoe UI", Roboto, Arial, sans-serif;`
Nạp Google Fonts `Be+Vietnam+Pro:wght@400;500;600;700&subset=vietnamese` (thêm `<link>` vào `index.html`, `display=swap`).

| Token | Giá trị | Vai trò (đo trên thiết kế) |
|---|---|---|
| `--font-weight-regular` | 400 | Thân bài, placeholder, meta |
| `--font-weight-medium` | 500 | Nhãn nav, tên trong danh sách liên hệ (độ tin cậy thấp — xem Q3) |
| `--font-weight-semibold` | 600 | Nút, nhãn form, badge, tên người trong thẻ, "Theo dõi" |
| `--font-weight-bold` | 700 | Tiêu đề, giá, tên trên hồ sơ, logo |
| `--font-size-badge` | 11px | Badge trạng thái ("Đang bán", "Like new" trên ảnh) |
| `--font-size-meta` | 12px | Meta ("2 giờ · Công khai"), chip thông số, nút nhỏ (sm), helper/lỗi dưới input, thời gian bình luận |
| `--font-size-label` | 13px | Nhãn form, nút cỡ vừa, chữ phụ trong thẻ, bảng admin |
| `--font-size-body` | 14px | Thân bài, input, mục menu, tên người trong danh sách, tab |
| `--font-size-body-lg` | 15px | Mục sidebar, giá trên thẻ sản phẩm lưới, nội dung tin nhắn |
| `--font-size-subtitle` | 16px | Tiêu đề nhóm phụ ("Gợi ý theo dõi", "Người liên hệ", "Lối tắt của bạn") |
| `--font-size-title-card` | 17px | Tiêu đề bài trên thẻ bài; tiêu đề thẻ ("Thông tin tài khoản" ~18) |
| `--font-size-title-section` | 18px | Tiêu đề thẻ/section, tiêu đề empty state, tiêu đề thẻ cài đặt |
| `--font-size-title-modal` | 20px | Tiêu đề modal, tiêu đề bài trong modal chi tiết, giá trên thẻ bài bảng tin |
| `--font-size-title-page` | 24px | Tiêu đề trang ("Bạn bè", "Đã lưu", "Tổng quan"), giá trong chi tiết bài |
| `--font-size-title-auth` | 26px | Tiêu đề thẻ auth ("Tạo tài khoản", "Đăng nhập") |
| `--font-size-display-sm` | 28px | Tên trên trang cá nhân, tiêu đề nhóm, số liệu thẻ thống kê admin |
| `--font-size-display` | 36px | Tiêu đề hero auth ("Tham gia cộng đồng đồ công nghệ cũ.") |
| `--font-size-display-lg` | 40px | Số điểm đánh giá lớn "4.8" (thẻ Đánh giá trên hồ sơ), chữ cái avatar 128px |
| `--line-height-tight` | 1.25 | Tiêu đề |
| `--line-height-base` | 1.45 | Thân bài (đo khoảng cách dòng mô tả ~20–21px ở 14px) |

Giá tiền theo thiết kế: `16.200.000đ` (dấu chấm nghìn, hậu tố `đ` liền) — hàm `money()` hiện in `16.200.000 ₫` → đổi.

### 2.3 Khoảng cách, kích thước bố cục

| Token | Giá trị | Ghi chú |
|---|---|---|
| `--space-1..10` | 4, 8, 12, 16, 20, 24, 28, 32, 40, 48 px | Lưới 4px; padding thẻ 16, khoảng giữa cột 24, padding modal 24, padding thẻ auth 37 (≈36) |
| `--layout-max-width` | 1280px | Khung thiết kế |
| `--header-height` | 56px | Nền trắng, viền dưới 1px `--color-border` |
| `--sidebar-width` | 300px | Sidebar trái bảng tin / trang cá nhân (x=16) |
| `--sidebar-width-wide` | 340px | Sidebar "Chợ", "Nhóm" (nền trắng, cao hết trang) |
| `--sidebar-width-admin` | 260px | Sidebar admin |
| `--chatlist-width` | 360px | Danh sách đoạn chat |
| `--rail-width` | 300px | Cột phải bảng tin, cột thông tin hội thoại |
| `--feed-width` | 600px | Cột bảng tin (thẻ bài 600px) |
| `--gutter` | 24px | Khoảng giữa các cột |
| `--control-height` | 43px (≈44) | Input, select |
| `--button-height` | 36px | Nút cỡ vừa; nhỏ 29–30px (`--button-height-sm`) |
| `--icon-button-size` | 40px | Nút icon tròn header; 36px trong chat/menu (`--icon-button-size-sm`) |
| `--icon-size` | 20px | Icon trong nút/nav (vẽ 24 grid thu nhỏ); 16px trong nút nhỏ/chip; 12px trong chip thông số |
| `--avatar-xs..xl` | 24, 32, 40, 56, 128 px | Theo sheet Components (Avatar) |

### 2.4 Bán kính

| Token | Giá trị | Dùng cho |
|---|---|---|
| `--radius-xs` | 6px | Checkbox |
| `--radius-sm` | 8px | Chip thông số, thumbnail bài trong ngữ cảnh chat, lựa chọn hành động admin |
| `--radius-md` | 10px | Mục nav sidebar (Chợ/Nhóm/Admin/Bảng tin), thumbnail bài, ảnh bằng chứng admin, icon vuông nhóm/thống kê |
| `--radius-lg` | 12px | Thẻ bài, input/select, alert, mục thông báo, mục hội thoại, thẻ cài đặt-nav (Cài đặt), hộp thông số |
| `--radius-xl` | 14px | Bong bóng bình luận, popover menu, banner AI, thẻ sản phẩm lưới (`ProductCard`) và ảnh của nó, story card |
| `--radius-2xl` | 16px | Panel có viền (cài đặt, hồ sơ, nhóm, thống kê), ảnh trong tin nhắn |
| `--radius-bubble` | 18px | Bong bóng chat, thẻ trả lời AI; góc phía avatar = 4px (`--radius-bubble-tail`) |
| `--radius-modal` | 20px | Modal, hộp xác nhận |
| `--radius-hero` | 24px | Thẻ auth và khối hero auth |
| `--radius-pill` | 9999px | Nút, chip, badge, ô tìm kiếm, avatar, nút icon |

### 2.5 Bóng, viền

| Token | Giá trị (từ `<filter>`) | Dùng cho |
|---|---|---|
| `--shadow-card` | `0 2px 8px rgba(13, 31, 26, 0.06)` | Ô soạn bài, thẻ "Hỏi AI", thẻ lưới (bạn bè, đã lưu, bài của tôi), thẻ thông báo, bảng admin, thẻ nhóm |
| `--shadow-auth` | `0 12px 32px rgba(13, 31, 26, 0.06)` | Thẻ form auth |
| `--shadow-popover` | `0 12px 32px rgba(13, 31, 26, 0.20)` | Menu ••• (hồ sơ, bài của tôi) |
| `--shadow-modal` | `0 12px 32px rgba(13, 31, 26, 0.25)` | Modal |
| `--border-width` | 1px | Viền mặc định |
| `--border-width-strong` | 1.5px | Input focus/lỗi, checkbox/radio chưa chọn, ô tải ảnh nét đứt |
| `--border-width-heavy` | 2px | Radio đã chọn, thumbnail ảnh đang chọn, vòng trắng quanh badge đếm và chấm online |

Thẻ thông số "state card" (600px, bóng 0.08) là khung minh hoạ trạng thái của bảng vẽ, không phải component → không cần token.

### 2.6 Hiệu ứng

Thiết kế **không** mô tả animation/transition/hover. Không thêm hiệu ứng. Hover/focus chỉ dùng màu đã có (Q9).
Focus bàn phím: dùng viền `--color-primary` 1.5px giống input focus (đề xuất, ghi `TODO(design)`).

---

## 3. Icon

- 54 file trong `webapp/frontend/src/assets/icons/`, mỗi file `viewBox="0 0 24 24"`, `fill="none"`, `stroke-width="2"`, `stroke-linecap/linejoin="round"`, mọi `stroke`/`fill` = `currentColor`.
- Path giữ nguyên hình học gốc của sheet Components; chỉ dịch toạ độ từ vị trí trên sheet (`x0 = 40 + 40·i`, `y0 = 110` hàng 1 / `150` hàng 2) về gốc 0 (làm tròn 3 chữ số thập phân). Không vẽ lại.
- Đã kiểm bằng contact sheet: `C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\icons_contact.png`.
- Dùng duy nhất qua `<Icon name="..." />` (registry tự sinh bằng `import.meta.glob`, xem UI_PLAN WP2).

| File | `name` | Biến thể | Dùng ở (ví dụ) |
|---|---|---|---|
| home.svg | `home` | outline | Tab header "Trang chủ", nav "Bảng tin", nút "Về Bảng tin" |
| users.svg | `users` | outline | Tab "Nhóm", nav "Bạn bè"/"Nhóm", ảnh bìa nhóm placeholder, "Khám phá nhóm" |
| shopping-bag.svg | `shopping-bag` | outline | Tab "Chợ", nav "Chợ đồ cũ", "Duyệt tất cả", "Tới Chợ" |
| message-square.svg | `message-square` | outline | Nút tin nhắn header, "Nhắn tin", hành động thẻ bài "Nhắn tin", lịch sử AI |
| bell.svg | `bell` | outline | Nút thông báo header, nav cài đặt "Thông báo", empty thông báo |
| sparkles.svg | `sparkles` | outline | Mọi thứ AI: nút AI header, "Hỏi AI", "AI gợi ý giá", "Chat với AI" |
| search.svg | `search` | outline | Ô tìm kiếm, nút tìm trong chat, empty "Không tìm thấy" |
| plus.svg | `plus` | outline | Nút "+" header, "Đăng bán", "Tạo nhóm mới", ô thêm ảnh |
| bookmark.svg | `bookmark` | outline | "Lưu", nav "Đã lưu", "Bỏ lưu" |
| message-circle.svg | `message-circle` | outline | Hành động "Bình luận", đối tượng báo cáo "Bình luận" |
| flag.svg | `flag` | outline | "Báo cáo", nav "Báo cáo của tôi", admin "Báo cáo vi phạm" |
| more-horizontal.svg | `more-horizontal` | outline | Nút ••• |
| star.svg | `star` | outline | "Đánh giá", sao trống |
| star-filled.svg | `star-filled` | **filled** — có trong thiết kế (sao đánh giá cam ở hồ sơ, modal đánh giá: cùng hình `star`, `fill` + `stroke` cùng màu) | Sao đã chọn/điểm |
| image.svg | `image` | outline | Placeholder ảnh, "Ảnh/video", chọn ảnh trong chat |
| send.svg | `send` | outline | Gửi bình luận/tin nhắn, "Đăng", "Gửi mã" |
| sliders.svg | `sliders` | outline | (trong sheet, chưa thấy trên màn nào) |
| shield.svg | `shield` | outline | Chip tình trạng "Like new 99%", "Đã xác thực email", vi phạm |
| lock.svg | `lock` | outline | Ô mật khẩu, nhóm riêng tư, khoá tài khoản |
| check.svg | `check` | outline | Quy tắc mật khẩu đạt, "Đánh dấu đã bán", "Duyệt tất cả" |
| x.svg | `x` | outline | Đóng modal, quy tắc mật khẩu chưa đạt, xoá ảnh |
| globe.svg | `globe` | outline | Chế độ "Công khai" |
| user-plus.svg | `user-plus` | outline | "Theo dõi", "Gửi yêu cầu tham gia" |
| user-check.svg | `user-check` | outline | Tab header "Bạn bè", "Đang theo dõi" |
| user.svg | `user` | outline | Ô họ tên, "Xem trang cá nhân", đối tượng báo cáo "Người dùng" |
| camera.svg | `camera` | outline | "Đổi ảnh bìa" |
| map-pin.svg | `map-pin` | outline | Chip khu vực, ô khu vực |
| eye.svg | `eye` | outline | "Xem bảng tin với tư cách khách" |
| eye-off.svg | `eye-off` | outline | "Ẩn bài", "Ẩn" (admin), nội dung không khả dụng |
| log-out.svg | `log-out` | outline | "Đăng xuất", "Rời nhóm" |
| bar-chart.svg | `bar-chart` | outline | Admin "Tổng quan" |
| database.svg | `database` | outline | Chip RAM/ổ cứng, admin "Dữ liệu định giá", "Vector bài đăng" |
| book.svg | `book` | outline | Admin "Knowledge Base", tài liệu |
| upload.svg | `upload` | outline | "Thêm ảnh", "Tải ảnh lên", "Nhập CSV", "Thêm tài liệu" |
| layout-grid.svg | `layout-grid` | outline | "Khám phá" nhóm, admin "Danh mục & model", phiên "Chrome · Windows" |
| arrow-right.svg | `arrow-right` | outline | (sheet; chưa thấy trên màn) |
| chevron-down.svg | `chevron-down` | outline | Select, "Đổi", "Đã tham gia", "Mới nhất", "7 ngày qua" |
| chevron-right.svg | `chevron-right` | outline | Thẻ nguồn tham khảo AI |
| chevron-left.svg | `chevron-left` | outline | (sheet; dùng cho phân trang/ảnh trước nếu cần) |
| tag.svg | `tag` | outline | Nav "Bài đăng của tôi", "Sản phẩm đã bán", đối tượng "Bài đăng" |
| ban.svg | `ban` | outline | "Chặn", "Quyền riêng tư & chặn", không thể bình luận/nhắn tin |
| mail.svg | `mail` | outline | Ô email, xác thực email |
| pencil.svg | `pencil` | outline | "Sửa", "Sửa đánh giá" |
| trash.svg | `trash` | outline | "Xoá", "Giải tán nhóm" |
| scan.svg | `scan` | outline | "Quét thông số (OCR)" (màu cam trên ô soạn bài, xem Q11) |
| share.svg | `share` | outline | Nút chia sẻ (chi tiết bài), "Chia sẻ trang cá nhân" |
| refresh.svg | `refresh` | outline | "Đặt mật khẩu mới", "Thử lại", "Đang kết nối lại", "Huấn luyện lại" |
| filter.svg | `filter` | outline | Admin "Lọc theo loại" |
| clock.svg | `clock` | outline | Hết hạn OTP, tin nhắn tự huỷ, phiên hết hạn |
| heart.svg | `heart` | outline — có trong sheet (hàng 2) nhưng không màn nào dùng | **Reaction** (chưa thả) |
| heart-filled.svg | `heart-filled` | **filled — tự vẽ** theo đúng quy tắc của `star-filled` (path `heart` + `fill="currentColor"`). Ghi `TODO(design)` | **Reaction** (đã thả) |
| alert-triangle.svg | `alert-triangle` | outline | Thông báo lỗi/cảnh báo |
| paperclip.svg | `paperclip` | outline | (sheet; chưa thấy trên màn) |
| cpu.svg | `cpu` | outline | Chip CPU trên thẻ bài |

**Ký tự văn bản, không phải icon** (giữ là chữ): `★` trong meta "★ 4.8", `←` trong "← Đổi email đăng ký"/"← Quay lại đăng nhập", `↓`/`↑` trong "↓ Thành viên"/"↑ Quản trị viên", `?` trong vòng tròn "Đăng nhập để tiếp tục", `•••` chỉ báo đang gõ (vẽ bằng 3 chấm CSS hoặc `more-horizontal`, xem Q10).
**Không có trong thiết kế:** arrow-left, icon video, icon thông báo theo loại, logo thương hiệu đồ hoạ (logo là chữ "TS" trên tròn xanh).

---

## 4. Component dùng chung

Quy tắc: thứ gì xuất hiện ≥ 2 màn hoặc có trong sheet Components → component dùng chung trong `src/components/ui/` (cơ sở) hoặc `src/components/<miền>/` (tổng hợp).

### 4.1 Cơ sở (sheet Components + flows)

| Component | Biến thể / props | Kích thước đo | Dùng ở |
|---|---|---|---|
| `Button` | `variant`: `primary` (nền primary, chữ trắng) · `secondary` (trắng, viền 1px border, chữ text) · `ai` (nền ai) · `soft` (nền primary-soft, chữ primary) · `danger` (nền danger) · `ghost` (không nền, chữ primary — "Quên mật khẩu?", "Xem tất cả", "Xoá lọc"); `size`: `md` 36px / `sm` 29–30px; `icon` (trái); `block` (full width); `disabled` (opacity 0.45); `as` Link | md: cao 36, padding ngang 16, chữ 13 semibold; sm: cao 29, chữ 12 semibold; pill | Mọi luồng |
| `IconButton` | `variant`: `neutral` (nền surface-2) · `ai` · `ghost`; `size` 40 / 36; `badge` (số) | Tròn 40 (header), 36 (chat/modal close/admin) | Header, modal close, chat, menu ••• (28–36) |
| `CountBadge` | `count` | 20×18 (header) / 22×17 (nav), nền danger, chữ trắng 11 bold, vòng trắng 2px | Header tin nhắn/thông báo, nav "Nhóm", admin "Báo cáo vi phạm" |
| `Chip` (lọc) | `selected` | Cao 32–33, pill; chưa chọn: trắng + viền; chọn: primary-soft + chữ primary semibold | "Tất cả / Chưa đọc", "Tất cả / Laptop…", "Tất cả / Đang bán / Đã bán", tình trạng ở Chợ, gợi ý AI |
| `StatusBadge` | `tone`: `success` (primary-soft/primary) · `warning` (warning-soft/warning) · `danger` · `neutral` (neutral-soft/muted) · `ai` (ai-soft/ai) | Cao 21, pill, chữ 11 semibold | "Đang bán", "Công khai", "Đã bán", "Đã bị ẩn", "Chờ xử lý", "Đã xử lý", "ACTIVE", "MEMBER", "AI", "Chủ nhóm", "Quản trị viên", "Thiết bị này" |
| `SpecChip` | `icon`, `children` | Cao 25, r8, nền surface-2, icon 12 primary, chữ 12 | Thẻ bài (CPU, RAM·ổ, tình trạng, khu vực) |
| `Avatar` | `user`, `size` (24/32/40/56/128), `presence` (chấm 9px primary viền trắng 2px), `ring` (viền trắng 5px trên hồ sơ) | Nền surface-2, chữ cái đầu primary bold | Khắp nơi |
| `GroupAvatar` | `group`, size 36 | Vuông r10, nền surface-2, icon `users` | Nav "Lối tắt", danh sách nhóm |
| `Toggle` | `checked` | 36×20, núm 16 trắng; bật primary, tắt border | Tạo nhóm, cài đặt nhóm |
| `Checkbox` | `checked` | 18, r6; chọn: nền primary + check trắng; chưa: trắng viền 1.5 border | Đăng ký (điều khoản), Đăng nhập (ghi nhớ) |
| `Radio` / `RadioCard` | `checked`; card có `icon`, `title`, `description` | Radio 16, chọn: viền 2 primary + chấm 8; card: r12, chọn = viền primary + nền primary-soft | Lý do báo cáo, quyền xem bài, quyền riêng tư nhóm, hành động admin |
| `TextField` | `label`, `icon` trái, `error`, `hint`, `type`, `readOnly` (icon lock, chữ muted) | Cao 43, r12, viền 1; focus viền 1.5 primary; lỗi viền 1.5 danger + text 12 danger | Mọi form |
| `TextArea` | như trên | r12, cao tối thiểu 67–83 | Mô tả, báo cáo, đánh giá |
| `Select` | `label`, `options` | Như input + `chevron-down` phải | Danh mục, thương hiệu, sắp xếp |
| `SearchInput` | `placeholder`, `size` | Pill, cao 38–40, nền surface-2, icon `search` muted | Header, Chợ, Nhóm, Tin nhắn, Thành viên, Admin |
| `OtpInput` | `length=6`, `error` | Ô 51×59, r12, viền border; ô đang nhập viền 1.5–2 primary; lỗi viền + số danger | Xác thực email |
| `PasswordRules` | danh sách quy tắc | Hộp surface-2 r12; dòng ✓ primary / × danger, chữ 12 | Đăng ký, đổi mật khẩu |
| `Tabs` (gạch chân) | `items`, `active`, có đếm "(12)" | Chữ 14; active primary semibold + gạch 3px r1.5 primary dưới | Hồ sơ, Bạn bè, Bài của tôi, Nhóm, Admin |
| `HeaderNavTab` | icon, `active` | Ô 104px, icon 24, gạch 3px dưới đáy header | Header app |
| `NavItem` (sidebar) | `icon`, `label`, `badge`, `active`, `tone="ai"` | Cao 52 (Cài đặt 48), r10 (Cài đặt r12); icon trong tròn 36 (primary-soft; active: nền primary, icon trắng; AI: nền ai) | Sidebar bảng tin, Chợ, Nhóm, Cài đặt, Admin (admin: icon trần, active nền primary-soft) |
| `Alert` (thông báo trong trang) | `tone`: `danger`/`warning`/`info`(surface-2/primary-soft)/`ai`; `icon`, `title`, `children`, `action` | r12, padding 12–16, icon 18 màu tone, tiêu đề 14 semibold màu tone, nội dung 13 text | Mọi thẻ trạng thái |
| `EmptyState` | `icon`, `tone` (primary/warning), `title`, `text`, `actions` | Icon trong tròn 64 (primary-soft hoặc warning-soft), tiêu đề 18 bold, mô tả 14 muted, nút | Bảng tin trống, Đã lưu trống, Không tìm thấy, Thông báo trống… |
| `Card` | `variant`: `plain` (trắng r12, không viền), `raised` (+shadow-card), `panel` (trắng r16 viền 1 border) | | Khắp nơi |
| `Modal` | `title`, `icon` (tròn 36 ai/danger), `onClose`, `width` (480/520/540/560/640/820), `footer` | r20, shadow-modal, overlay 0.55, padding 24, nút đóng = IconButton 36 surface-2 | Báo cáo, đánh giá, chỉnh sửa hồ sơ, tạo nhóm, OCR, khoá tài khoản |
| `ConfirmDialog` | `tone` (danger/warning/primary), `icon`, `title`, `text`, `confirmLabel`, `bullets` | Icon tròn 56–64 nền tone-soft; tiêu đề 20 bold; nút phải: Huỷ (secondary) + xác nhận | Chặn, Xoá bài, Giải tán nhóm, Chuyển công khai, Rời nhóm (chủ), Phiên hết hạn, Không thể xoá model |
| `PopoverMenu` | `items` (icon, label, sub, `danger`) | r14 (12 trong bài của tôi), shadow-popover, mục cao 40, padding 6; mục danger chữ + icon danger, nền danger-soft khi chọn | Menu ••• hồ sơ, menu bài của tôi, (đề xuất) menu tài khoản |
| `ImageTile` / `UploadTile` | `src`, `onRemove`; ô "Thêm ảnh" nét đứt 1.5 border | 120×96 (báo cáo), 88×88 (đăng bài), r12; nút × 22 tròn overlay-strong | Báo cáo, đăng bài, tạo nhóm (ảnh bìa) |
| `Pager`/`LoadMore` | — | Không có thiết kế → dùng `Button secondary sm` (Q8) | Danh sách |

### 4.2 Tổng hợp

| Component | Props chính | Dùng ở |
|---|---|---|
| `AppHeader` | trạng thái đăng nhập (đủ nút) / khách (nút AI + "Đăng nhập" secondary sm + "Đăng ký" primary sm) | Mọi trang trừ auth/admin |
| `AdminHeader` | logo "TS" + "TechSwap Admin", ô tìm, avatar | Admin |
| `AuthLayout` | `heroTitle`, `topRight` ("Đã có tài khoản? [Đăng nhập]"), card | 5 màn auth |
| `SideNav` (MainNav) | mục theo ngữ cảnh | Bảng tin, Bạn bè, Đã lưu, Bài của tôi |
| `PostCard` | `post`, `variant` (`feed` / `group`), `onChanged` — header (avatar 40, tên 14 semibold, meta 12 muted + globe), `StatusBadge`, ••• ; tiêu đề 17 bold; giá 20 bold price; `SpecChip` hàng; mô tả 14; `PhotoGrid`; hàng thống kê (12 muted); `PostActions` | Bảng tin, nhóm, trang cá nhân (timeline), component sheet |
| `PhotoGrid` | `images`, `imageCount` | 1 ảnh lớn 400×320 + 2 ảnh 197×158.5 cách 3px, ô cuối "+N" |
| `PostActions` | `[ReactionButton, Bình luận, Lưu, Nhắn tin]` | Hàng cao 44, chia đều, icon 20 + chữ 14 semibold muted, viền trên 1px |
| `ReactionButton` | `postId`, `isReacted`, `reactionCount` | Mục **đầu tiên** của `PostActions` (mới) |
| `CommentItem`, `CommentComposer` | bình luận lồng 1 cấp; bong bóng surface-2 r14; meta "15 phút · Trả lời · Báo cáo" | Chi tiết bài |
| `ProductCard` (lưới) | thẻ viền 1 border r14, cao 190; ảnh placeholder cao 104 r14 + pill trắng (cao 19) tình trạng trên ảnh; giá 15 bold, tên 14, meta 12 | Hero auth, hồ sơ, Chợ |
| `ListingRow` | thumbnail 120×90 r10, tiêu đề, giá, meta, badge, hành động phải | Đã lưu, Bài của tôi |
| `UserCard` | avatar 56, tên, "★ 4.8 · …", nút "Nhắn tin" soft + "Bỏ theo dõi" | Bạn bè |
| `UserRow` | avatar 40, tên, phụ đề, nút phải | Gợi ý theo dõi, yêu cầu tham gia, thành viên, đã chặn |
| `ContactRow` | avatar 32 + presence, tên | "Người liên hệ" |
| `GroupCard` | ảnh bìa 110 surface-2 + icon, tên 15 bold, "Công khai · 12,4K thành viên", nút full width (soft "Tham gia nhóm" / secondary "Đã tham gia" / "Đã gửi yêu cầu · Huỷ") | Khám phá nhóm |
| `StatCard` | icon tròn vuông 36 r10 primary-soft, nhãn, số 28 bold, delta 12 primary | Admin tổng quan |
| `NotificationItem` | avatar 56, văn bản 14, thời gian 12 (primary khi chưa đọc), chấm 10 primary; chưa đọc nền primary-soft r12 | Thông báo |
| `ConversationItem` | avatar 56 (+presence), tên 14 semibold, xem trước 13 muted (đậm khi chưa đọc), chấm chưa đọc | Tin nhắn |
| `MessageBubble` | `mine`; bong bóng r18 góc phía avatar 4; của mình nền primary chữ trắng, đến nền surface-2; ảnh 220×160 r16 | Tin nhắn |
| `PostContextCard` | thumbnail 48 r8, "Đang hỏi về", tiêu đề, giá, nút "Xem bài" | Tin nhắn |
| `AiPromptCard` / `AiBanner` | viền 1px ai, icon tròn ai 36, tiêu đề, mô tả, nút ai | Cột phải bảng tin, Chợ |
| `PriceSuggestion` | hộp ai-soft r12 viền ai, "Giá gợi ý từ AI", giá 24 bold, khoảng, nút ai sm "Áp dụng" | Đăng bài |
| `RatingStars` (hiển thị/nhập) + `RatingSummary` (thanh 8px r4 warning trên nền surface-2) | | Hồ sơ, modal đánh giá |
| `DataTable` | header nền surface-2 13 semibold muted, hàng 14, chia dòng border, hàng chọn primary-soft | Admin |
| `KeyValueList` | nhãn 13 muted / giá trị 14 semibold | Chi tiết bài (hộp thông số), Cài đặt tài khoản, chi tiết báo cáo, OCR |

---

## 5. Bản đồ luồng (mọi màn hình, theo thứ tự)

Ký hiệu cột "Trạng thái": ✅ có route/file · 🆕 màn/phần tử mới · ⚠️ thiếu backend.
Đường dẫn tile đầy đủ = `C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\` + tên file.

### Luồng 01 · Tài khoản & Xác thực (F01–F08)
| # | Màn hình (tile) | Route / file hiện tại | TT | Component |
|---|---|---|---|---|
| 1 | Đăng ký — `flow01_s1.png` | `/register` · `pages/Auth.jsx#Register` | ✅ | AuthLayout, TextField(icon), PasswordRules, Checkbox, Button |
| 1a | Email đã được đăng ký — `flow01_s1_state1.png` | | ✅ | TextField error |
| 1b | Mật khẩu không hợp lệ / không khớp, nút mờ — `flow01_s1_state2.png` | | ✅ | TextField error, Button disabled |
| 2 | Xác thực email OTP (6 ô, "Mã hết hạn sau 04:32", "Gửi lại mã sau 45s") — `flow01_s2.png` | `/verify` · `VerifyEmail` | ✅ | OtpInput, icon tròn 64, Button ghost "← Đổi email đăng ký" |
| 2a | Nhập sai OTP ("Bạn còn 3 lần thử") — `flow01_s2_state1.png` | | ⚠️ số lần còn lại không có trong API | OtpInput error, Alert danger |
| 2b | Mã hết hạn / sai quá 5 lần — `flow01_s2_state2.png` | | ✅ (`OTP_EXPIRED`, `OTP_TOO_MANY_ATTEMPTS`, `retryAfter`) | Alert warning, Button "Gửi mã mới" |
| 3 | Đăng nhập — `flow01_s3.png` | `/login` · `Login` | ✅ | Checkbox "Ghi nhớ đăng nhập" (⚠️ không có tham số backend), divider "hoặc", Button secondary "Xem bảng tin với tư cách khách" |
| 3a | Sai email/mật khẩu ("Còn 2 lần thử") — `flow01_s3_state1.png` | | ⚠️ số lần còn lại | TextField error |
| 3b | Sai 5 lần — tạm khoá ("Thử lại sau 14:52") — `flow01_s3_state2.png` | | ✅ `LOGIN_TEMPORARILY_LOCKED` + retryAfter | Alert danger (lock) |
| 3c | Email chưa xác thực — `flow01_s3_state3.png` | | ✅ | Alert warning (mail), Button secondary "Gửi lại mã xác thực" |
| 3d | Tài khoản bị khoá (LOCKED, lý do, hạn) — `flow01_s3_state4.png` | | ✅ (`lockedUntil`; lý do: cần kiểm tra payload) | Alert danger (ban) |
| 4 | Quên mật khẩu — `flow01_s4.png` | `/forgot-password` | ✅ | TextField focus, Button icon send, ghost link |
| 5 | Đặt mật khẩu mới — `flow01_s5.png` | `/reset-password` | ✅ | icon refresh |
| 5a | OTP sai/hết hạn — `flow01_s5_state1.png` | | ✅ | TextField error, Button secondary "Gửi lại mã" |
| 6 | Cài đặt · Mật khẩu & bảo mật (thông tin tài khoản, đổi mật khẩu, phiên đăng nhập) — `flow01_s6.png` | `/me?tab=security` · `pages/Me.jsx#Security` | ✅ / ⚠️ danh sách phiên | Settings nav (NavItem r12), Card panel, KeyValueList, StatusBadge, Button danger sm "Đăng xuất mọi thiết bị" (✅ `logout allDevices`) |
| 6a | Mật khẩu hiện tại sai — `flow01_s6_state1.png` | | ✅ | |
| 6b | Mật khẩu mới trùng cũ — `flow01_s6_state2.png` | | ✅ | |
| 6c | Phiên đăng nhập đã hết hạn (F04 refresh thất bại) — `flow01_s6_state3.png` | toàn cục (`api/client.js`) | 🆕 | ConfirmDialog (icon clock warning), Button "Đăng nhập lại" |

Chuyển màn: "Bấm Tạo tài khoản" → "Xác thực thành công" → "Bấm Quên mật khẩu?" → "Bấm Gửi mã xác nhận" → "Đăng nhập > Avatar > Cài đặt" (`transitions2.png`).
**Không có thiết kế:** menu avatar (dropdown tài khoản) — chỉ có chú thích "Avatar > Cài đặt", "Avatar > Chỉnh sửa hồ sơ".

### Luồng 02 · Bảng tin & tương tác (F13, F14, F16, F17, F20, F22, F23)
| # | Màn hình (tile) | Route / file | TT | Component |
|---|---|---|---|---|
| 1 | Bảng tin 3 cột: sidebar trái (user, Bạn bè, Nhóm [3], Chợ đồ cũ, Đã lưu, Bài đăng của tôi, Chat với AI, Báo cáo của tôi, "Lối tắt của bạn" = nhóm), ô soạn bài (Ảnh/video · Quét thông số · AI gợi ý giá), PostCard × n, cột phải (Hỏi AI tư vấn mua máy, Gợi ý theo dõi, Người liên hệ) — `flow02_s1.png` | `/` · `pages/Feed.jsx`, `components/FeedPost.jsx`, `MainNav.jsx` | ✅ / ⚠️ (gợi ý theo dõi, badge Nhóm, chip thông số, lượt xem/lưu) | AppHeader, SideNav, Composer, PostCard, AiPromptCard, UserRow, ContactRow |
| 1a | Khách bấm Bình luận/Lưu/Nhắn tin → "Đăng nhập để tiếp tục" — `flow02_s1_state1.png` | | 🆕 (thay toast hiện tại) | EmptyState/ConfirmDialog (icon "?"), Button primary + secondary |
| 1b | Bảng tin trống — `flow02_s1_state2.png` | | ✅ | EmptyState + "Khám phá nhóm" (soft) + "Tới Chợ" (primary) |
| 2 | Chi tiết bài dạng modal 1160×909: trái nền tối (1/6, ảnh lớn, 5 thumbnail), phải (người bán + "Theo dõi", tiêu đề 20, giá 24 + badge, hộp thông số, mô tả, "Nhắn tin người bán" + "Lưu" + share + flag, Bình luận (12) + "Mới nhất", ô bình luận) — `flow02_s2.png` | `/posts/:id` (PostModal khi có `background`, trang khi không) · `pages/PostDetail.jsx`, `components/Comments.jsx` | ✅ | Modal, KeyValueList, Button, IconButton, CommentItem, CommentComposer (⚠️ đính ảnh bình luận) |
| 2a | Bài đã xoá/ẩn/không có quyền — `flow02_s2_state1.png` | | ✅ | EmptyState (eye-off, warning), Button "Về Bảng tin" |
| 2b | Có quan hệ chặn → "Bạn không thể bình luận bài đăng này" — `flow02_s2_state2.png` | | ✅ (403 BLOCKED_RELATIONSHIP) | input bị khoá (pill surface-2 + icon ban) |
| 2c | Bài đã bán — `flow02_s2_state3.png` | | ✅ | StatusBadge neutral "Đã bán", giá muted, Alert warning (tag) |
| 3 | Modal Báo cáo bài đăng 540: xem trước bài, lý do (radio), mô tả, ảnh bằng chứng 1/2, Huỷ + "Gửi báo cáo" danger — `flow02_s3.png` | `components/common.jsx#ReportButton` | ✅ | Modal, Radio list (mục chọn nền primary-soft r10), TextArea, ImageTile/UploadTile |
| 3a | Đã báo cáo, đang chờ xử lý — `flow02_s3_state1.png` | | ⚠️ không có API kiểm tra "đã báo cáo"; dựa vào lỗi trùng nếu có | Alert warning, Button danger disabled |
| 3b | Ảnh > 5MB / quá 2 ảnh — `flow02_s3_state2.png` | | ✅ (kiểm tra client) | ImageTile lỗi (viền 2 danger, icon danger) |

Lý do báo cáo trong thiết kế (5): "Lừa đảo, yêu cầu đặt cọc", "Hàng giả / không đúng mô tả", "Giá ảo, spam", "Nội dung phản cảm", "Khác"; backend có 6 mã `SCAM|FAKE_INFO|PROHIBITED_ITEM|SPAM|HARASSMENT|OTHER` → Q7.

### Luồng 03 · Hồ sơ & quan hệ (F09, F10, F14, F15, F16, F18, F19)
| # | Màn hình (tile) | Route / file | TT | Component |
|---|---|---|---|---|
| 1 | Trang cá nhân người khác: bìa 220 surface-2, avatar 128 viền trắng, tên 28, sao + "4.8 · 23 đánh giá · 312 người theo dõi · 18 bài đang bán", badge "Bạn bè", khu vực + ngày tham gia; nút "Đang theo dõi" / "Nhắn tin" / "Đánh giá" (soft) / ••• ; tab Bài đăng · Đánh giá (23) · Giới thiệu; trái: Giới thiệu + Đánh giá (4.8 + thanh); phải: "Bài đang bán" + chip Tất cả/Đang bán/Đã bán + lưới ProductCard 3 cột — `flow03_s1.png` | `/users/:id` · `pages/Profile.jsx` | ✅ / ⚠️ ("Phản hồi trong vài phút", "Tham gia 09/2025" — `PublicProfile` không có `createdAt`) | Avatar xl, Tabs, Chip, ProductCard, RatingSummary |
| 1a | Người dùng không tồn tại / chặn nhau — `flow03_s1_state1.png` | | ✅ | EmptyState (user, warning) |
| 2 | Modal "Đánh giá người bán" 520: avatar 56, sao lớn 40, "Tốt — 4/5 sao", ô nhận xét, "Xoá đánh giá" (ghost danger), Huỷ, "Gửi đánh giá" — `flow03_s2.png` | `Profile.jsx#RateModal` | ✅ | Modal, RatingStars input |
| 2a | Chưa chọn sao — `flow03_s2_state1.png` | | ✅ | |
| 2b | Đã đánh giá trước đó (Sửa/Xoá) — `flow03_s2_state2.png` | | ✅ (`GET /users/{id}/rating/me`) | Alert info (star), Button secondary |
| 3 | Menu ••• (Chia sẻ trang cá nhân · Báo cáo người dùng · Chặn) + hộp "Chặn Nguyễn Minh Anh?" với 3 gạch đầu dòng — `flow03_s3.png` | `Profile.jsx` (đang dùng `confirm()`) | ✅ / ⚠️ "Chia sẻ trang cá nhân" (không có API, có thể chỉ copy link) | PopoverMenu, ConfirmDialog(bullets) |
| 4 | Bạn bè: tiêu đề + ô tìm, tab Bạn bè (48) · Đang theo dõi (120) · Người theo dõi (312) · Đã chặn (2), lưới UserCard 3 cột — `flow03_s4.png` | `/friends` · `Me.jsx#Friends` (+ `Blocks` đang ở `/me?tab=blocks`) | ✅ / ⚠️ phụ đề "18 bài đang bán", "3 bạn chung" | SideNav, Tabs, UserCard |
| 4a | Tab Đã chặn + "Bỏ chặn không tự theo dõi lại" — `flow03_s4_state1.png` | | ✅ | UserRow, Alert warning |
| 5 | Modal "Chỉnh sửa hồ sơ" 640: ảnh bìa + "Đổi ảnh bìa", avatar 128 + "Tải ảnh lên", Họ tên, Giới thiệu, SĐT, Khu vực, Email (khoá) — `flow03_s5.png` | hiện là trang `/me?tab=profile` (`Me.jsx#ProfileTab`) → 🆕 thành modal | ✅ | Modal, TextField, TextArea, UploadTile |
| 5a | Ảnh sai định dạng / > 5MB — `flow03_s5_state1.png` | | ✅ | Alert danger (image) |
| 5b | Bỏ trống họ tên — `flow03_s5_state2.png` | | ✅ | |
| 6 | Đã lưu: "12 mục", chip Tất cả/Laptop/Điện thoại/Tablet, ListingRow ("Nhắn tin" primary sm, "Bỏ lưu" secondary sm, •••) — `flow03_s6.png` | `/saved` · `Me.jsx#Saved` | ✅ / ⚠️ lọc theo danh mục, "Đã lưu 2 ngày trước" (`savedAt`) | ListingRow, Chip |
| 6a | Chưa lưu bài nào — `flow03_s6_state1.png` | | ✅ | EmptyState (bookmark) |

### Luồng 04 · Đăng bán & quản lý bài (F21, F22, F24, F26, F36, F44)
| # | Màn hình (tile) | Route / file | TT | Component |
|---|---|---|---|---|
| 1 | Modal "Quét thông số từ ảnh" 820 (icon scan nền ai): ảnh xem trước nền tối, bảng "Thông số nhận diện được" (badge AI), "Chọn ảnh khác", Huỷ, "Điền vào biểu mẫu" (ai) — `flow04_s1.png` | 🆕 | ⚠️ **không có API OCR** | Modal, KeyValueList, StatusBadge ai |
| 1a | Không nhận diện được — `flow04_s1_state1.png` | | ⚠️ | Alert warning (scan) |
| 2 | "Bài niêm yết mới": cột form 460 trắng (người đăng + "Đăng vào: Trang cá nhân" + "Đổi", ảnh 1–10, nút soft "Quét thông số từ ảnh (OCR)", Tiêu đề, Danh mục, Thương hiệu/Model, Thông số 2 cột, Giá + `PriceSuggestion`, Khu vực/Phụ kiện, Mô tả, "Ai có thể xem bài này?" RadioCard ×2, "Đăng"), cột phải "Xem trước" — `flow04_s2.png` | `/posts/new`, `/posts/:id/edit` · `pages/PostForm.jsx`, `components/PriceHint.jsx` | ✅ (giá AI ✅, OCR ⚠️) | TextField, Select, UploadTile, PriceSuggestion, RadioCard, PostPreview |
| 2a | Thiếu ảnh/tiêu đề/giá ≤ 0 — `flow04_s2_state1.png` | | ✅ | UploadTile lỗi (viền nét đứt danger), TextField error |
| 2b | Thiếu Danh mục/Model/Tình trạng → chưa gợi ý giá — `flow04_s2_state2.png` | | ✅ | Alert ai |
| 3 | "Bài đăng của tôi": nút "Đăng bán", tab Đang bán (3) · Đã bán (5) · Đã ẩn (1), ListingRow (thumbnail 120×90, meta "Đăng 2 giờ trước · 245 lượt xem · 12 bình luận", badge) + "Đánh dấu đã bán" + "Sửa" + ••• → menu (Sửa bài đăng · Chế độ hiển thị · Ẩn bài · Đánh dấu đã bán · Xoá bài) — `flow04_s3.png` | `/my-posts` · `Me.jsx#MyPosts` | ✅ / ⚠️ lượt xem trên `PostSummary` | Tabs, ListingRow, PopoverMenu |
| 3a | Xác nhận xoá — `flow04_s3_state1.png` | | ✅ | ConfirmDialog danger |
| 3b | Bài bị QTV ẩn do vi phạm — `flow04_s3_state2.png` | | ✅ (status REMOVED) / ⚠️ lý do | StatusBadge danger, Alert danger (shield) |
| 3c | Chưa có bài — `flow04_s3_state3.png` | | ✅ | EmptyState (tag) |

Chuyển màn: "Bấm Điền vào biểu mẫu" → form; "Bấm Đăng > Menu Bài đăng của tôi".

### Luồng 05 · Chợ & trợ lý AI (F25, F27)
| # | Màn hình (tile) | Route / file | TT | Component |
|---|---|---|---|---|
| 1 | "Chợ": sidebar 340 (ô tìm, "Duyệt tất cả", "Từ người tôi theo dõi", "Tạo bài niêm yết", Bộ lọc: Khu vực, Danh mục, Thương hiệu/Model, Giá từ–đến, Tình trạng chip, Sắp xếp; "Xoá lọc"), nội dung: "Kết quả cho “macbook m1”" + "128 bài đăng", AiBanner, lưới ProductCard 4 cột — `flow05_s1.png` | `/search` · `pages/Search.jsx` (header tab "Chợ" trỏ về đây) | ✅ / ⚠️ "Từ người tôi theo dõi" (không có tham số) | SideNav wide, Select, TextField, Chip, AiBanner, ProductCard |
| 1a | Không có bài phù hợp — `flow05_s1_state1.png` | | ✅ | EmptyState (search) + "Xoá bộ lọc" + "Hỏi AI" (ai) |
| 1b | Giá từ > giá đến — `flow05_s1_state2.png` | | ✅ (client) | TextField error |
| 2 | Trợ lý AI: trái "Lịch sử hỏi đáp" (mục chọn nền ai-soft), header "Trợ lý AI TechSwap" + "Cuộc trò chuyện mới", bong bóng người dùng (primary), bong bóng AI (trắng viền r18) + "Nguồn tham khảo" (thẻ bài), gợi ý (chip), ô nhập pill + nút gửi tròn ai — `flow05_s2.png` | `/assistant` · `pages/AiAssistant.jsx`, `api/ai.js` | ✅ | ChatLayout, MessageBubble, ProductMiniCard, Chip |
| 2a | Khách hết 10 câu/ngày — `flow05_s2_state1.png` | | ⚠️ AI chat yêu cầu đăng nhập, không có hạn mức theo ngày cho khách | Alert ai |
| 2b | AI tạm gián đoạn — `flow05_s2_state2.png` | | ✅ | Alert danger, Button secondary "Thử lại" |

### Luồng 06 · Nhắn tin (F28–F30)
| # | Màn hình (tile) | Route / file | TT | Component |
|---|---|---|---|---|
| 1 | 3 cột: "Đoạn chat" (360, ô tìm, chip Tất cả/Chưa đọc, ConversationItem), giữa (header avatar + "Đang hoạt động", nút tìm + •••, PostContextCard "Đang hỏi về", nhãn thời gian, bong bóng, đang gõ), phải 300 (avatar 128, tên, "★ 4.8 · 23 đánh giá", Xem trang cá nhân, Tin nhắn tự huỷ: Tắt, File phương tiện, Chặn, Báo cáo) — `flow06_s1.png` | `/messages/:id` · `pages/Messages.jsx` | ✅ / ⚠️ tìm trong tin nhắn, tìm hội thoại, lọc chưa đọc, "File phương tiện" | ConversationItem, MessageBubble, PostContextCard, SearchInput, IconButton |
| 1a | Có quan hệ chặn — `flow06_s1_state1.png` | | ✅ | ô nhập khoá (ban) |
| 1b | Khách bấm "Nhắn tin" — `flow06_s1_state2.png` | | ✅ | Alert info (lock) + Button "Đăng nhập" |
| 2 | Lịch sử chat + tự huỷ 24 giờ (ảnh, "Đã xem", placeholder "Aa · tự huỷ sau 24 giờ") — `flow06_s2.png` | như trên | ✅ (ttlSeconds theo từng tin) | |
| 2a | Mất kết nối realtime — `flow06_s2_state1.png` | | ✅ (`RealtimeContext.connected`) | Alert warning (refresh) |
| 2b | Tin > 2.000 ký tự — `flow06_s2_state2.png` | | ✅ | ô nhập viền danger + bộ đếm "2.148 / 2.000 ký tự" + nút "Gửi" disabled |

### Luồng 07 · Nhóm (F31–F37)
| # | Màn hình (tile) | Route / file | TT | Component |
|---|---|---|---|---|
| 1 | "Nhóm": sidebar 340 (ô tìm, "Bảng tin của bạn", "Khám phá" active, "+ Tạo nhóm mới" soft, "Nhóm bạn đã tham gia" + "Xem tất cả"), "Khám phá nhóm" + "Gợi ý cho bạn" + lưới GroupCard 3 cột — `flow07_s1.png` | `/groups` · `pages/Groups.jsx#Groups` | ✅ / ⚠️ "Hoạt động 5 phút trước" | NavItem, GroupCard, GroupAvatar |
| 1a | Người ngoài mở nhóm riêng tư — `flow07_s1_state1.png` | `/groups/:id` | ✅ | Alert info (lock), Button "Gửi yêu cầu tham gia" |
| 1b | Đã bị cấm khỏi nhóm — `flow07_s1_state2.png` | | ✅ (lỗi khi join) | Alert danger (ban), Button disabled |
| 2 | Modal "Tạo nhóm" 560: Tên, Mô tả, ô tải ảnh bìa nét đứt, Quyền riêng tư (RadioCard Công khai/Riêng tư), Toggle "Tự động duyệt thành viên" — `flow07_s2.png` | `Groups.jsx#CreateGroup` | ✅ | Modal, RadioCard, Toggle, UploadTile |
| 2a | Bỏ trống tên — `flow07_s2_state1.png` | | ✅ | |
| 3 | Chi tiết nhóm – Thảo luận: bìa 240, tên 28, "Nhóm Công khai · 12,4K thành viên", dải avatar, "Đã tham gia ▾" + "Đăng bài trong nhóm"; tab Thảo luận · Thành viên · Yêu cầu tham gia (3) · Cài đặt; ô soạn + PostCard (biến thể nhóm) + thẻ Giới thiệu (Rời nhóm) — `flow07_s3.png` | `/groups/:id` · `GroupDetail` | ✅ | Tabs, PostCard, Composer |
| 3a | Chủ nhóm bấm "Rời nhóm" — `flow07_s3_state1.png` | | ✅ | ConfirmDialog warning |
| 3b | Chưa là thành viên bấm "Đăng bài" — `flow07_s3_state2.png` | | ✅ | Alert info + Button "Tham gia nhóm" |
| 4 | Tab "Yêu cầu tham gia · 3" + "Duyệt tất cả" + Duyệt/Từ chối — `flow07_s4.png` | `Groups.jsx#Requests` | ✅ / ⚠️ "Duyệt tất cả" (gọi lần lượt) | UserRow, Button sm, StatusBadge ai "Bạn là Chủ nhóm" |
| 5 | Tab "Thành viên · 12.418" + tìm, badge vai trò (Chủ nhóm ai / Quản trị viên success / Thành viên neutral), nút "↓ Thành viên", "Chuyển quyền chủ nhóm", "↑ Quản trị viên" soft, "Xoá", "Cấm" danger — `flow07_s5.png` | `Groups.jsx#Members` | ✅ | UserRow, StatusBadge, Button sm |
| 5a | QTV thao tác với QTV khác/Chủ nhóm — `flow07_s5_state1.png` | | ✅ | Button disabled, Alert warning (shield) |
| 6 | Tab "Cài đặt": Thông tin nhóm (Tên, Mô tả, "Đổi ảnh bìa", "Lưu"), Quyền riêng tư & duyệt (Chuyển sang riêng tư, Toggle tự duyệt, "Thành viên bị cấm · 2 [Quản lý]"), thẻ "Chủ nhóm" viền danger (Chuyển quyền, "Giải tán nhóm") — `flow07_s6.png` | `Groups.jsx#Settings` | ✅ / ⚠️ danh sách bị cấm (không có `GET bans`) | Card panel, Toggle, Button |
| 6a | Chuyển riêng tư → công khai — `flow07_s6_state1.png` | | ✅ | ConfirmDialog (globe, warning) |
| 6b | Giải tán nhóm — `flow07_s6_state2.png` | | ✅ | ConfirmDialog danger |

### Luồng 08 · Thông báo
| # | Màn hình (tile) | Route / file | TT | Component |
|---|---|---|---|---|
| 1 | Thẻ 680 giữa trang: "Thông báo" + "Đánh dấu tất cả đã đọc", chip Tất cả/Chưa đọc, nhóm "Mới" / "Trước đó", NotificationItem — `flow08_s1.png` | `/notifications` · `pages/Notifications.jsx` | ✅ (`unreadOnly`, `read-all`) | Chip, NotificationItem |
| 1a | Chưa có thông báo — `flow08_s1_state1.png` | | ✅ | EmptyState (bell) |

### Luồng 09 · Quản trị hệ thống (F12, F38–F43)
| # | Màn hình (tile) | Route / file | TT | Component |
|---|---|---|---|---|
| 1 | Tổng quan: AdminHeader, sidebar 260 (Tổng quan, Báo cáo vi phạm [14], Người dùng, Danh mục & model, Dữ liệu định giá, Knowledge Base), "7 ngày qua ▾", 4 StatCard, biểu đồ cột "Sử dụng AI 7 ngày qua" (ai/primary), "Báo cáo mới" — `flow09_s1.png` | `/admin` · `pages/Admin.jsx#Stats` | ✅ (`/admin/stats` có `chatbotQueries`, `priceSuggestions`) | StatCard, BarChart (CSS), StatusBadge |
| 2 | Báo cáo vi phạm: tab Chờ xử lý (14) · Đã xử lý · Đã bỏ qua, "Lọc theo loại", DataTable + panel "Chi tiết báo cáo" (xem trước đối tượng, lý do, người báo cáo, trích dẫn, ảnh, Hành động radio, Ghi chú nội bộ, "Xác nhận xử lý") — `flow09_s2.png` | `/admin/reports` · `Reports`, `ReportDetail` | ✅ | Tabs, DataTable, Radio, TextArea |
| 2a | Báo cáo vừa được QTV khác xử lý — `flow09_s2_state1.png` | | ✅ (409) | Alert warning |
| 3 | Người dùng (bảng bị modal che) + modal "Khoá tài khoản Hoang Vu" (Lý do, Khoá đến, Hoặc "Vô thời hạn", cảnh báo, "Khoá tài khoản" danger) — `flow09_s3.png` | `/admin/users` · `Users`, `UserDetail` | ✅ | DataTable, Modal, Alert warning |
| 3a | Không thể khoá tài khoản quản trị viên — `flow09_s3_state1.png` | | ✅ | Alert warning (shield), Button disabled |
| 4 | Danh mục & model: tab Danh mục · Thương hiệu · Model, bảng (Model, Thương hiệu, Danh mục, Năm ra mắt, Số bài, Sửa/Ẩn/Xoá) + form "Thêm model" — `flow09_s4.png` | `/admin/catalog` · `Catalog` | ✅ / ⚠️ cột "Số bài" | DataTable, TextField, Select |
| 4a | Không thể xoá model đang có bài — `flow09_s4_state1.png` | | ✅ (lỗi xoá) | ConfirmDialog warning + "Ẩn model" |
| 5 | Dữ liệu huấn luyện định giá: thẻ mô hình (MAE, số mẫu, lần huấn luyện cuối, "Đang dùng v1.4"), "Nhập CSV", "Huấn luyện lại" (ai), bảng dữ liệu, "Lịch sử phiên bản" — `flow09_s5.png` | 🆕 | ⚠️ **không có API** | |
| 5a | CSV sai định dạng — `flow09_s5_state1.png`; 5b Huấn luyện lại thất bại — `flow09_s5_state2.png` | | ⚠️ | Alert danger |
| 6 | Knowledge Base chatbot: "Thêm tài liệu", thẻ "Vector bài đăng · 3.264 bài … · Đồng bộ lại" (ai), bảng tài liệu — `flow09_s6.png` | 🆕 | ⚠️ chỉ có `POST /admin/ai/reindex` (= "Đồng bộ lại") | |
| 6a | Tài liệu không hỗ trợ / đồng bộ lỗi — `flow09_s6_state1.png` | | ⚠️ | Alert danger (book) |

Màn admin hiện có nhưng **không có thiết kế**: "Khoá nhóm" (`/admin/groups`), "Nhật ký thao tác" (`/admin/audit`), trang chi tiết người dùng (`UserDetail`).

---

## 6. Tính năng app đang có nhưng thiết kế không có

Theo yêu cầu chủ dự án: **không bỏ tính năng nào**; dựng theo "khuôn chung" của thiết kế (cùng token và component). Đề xuất vị trí:

| Tính năng hiện có | File | Đề xuất khi dựng theo khuôn chung |
|---|---|---|
| **Chia sẻ bài** (lên trang cá nhân/nhóm, kèm lời bình) + thẻ "X đã chia sẻ" (`SharedPost`), xoá lượt chia sẻ | `FeedPost.jsx#ShareButton/SharedPost`, `ShareController` | Thiết kế thẻ bài chỉ có 3 hành động; chi tiết bài có nút tròn `share`. Đề xuất: đưa "Chia sẻ" vào menu ••• của thẻ bài + giữ nút `share` trong chi tiết; modal chia sẻ dùng `Modal` + `Select` + `TextArea`; thẻ chia sẻ = `Card` chứa header người chia sẻ + `PostCard` lồng (Q5) |
| Sửa bài từ thẻ bài (chủ bài) | `FeedPost.jsx` | Đưa vào menu ••• (giống menu "Bài đăng của tôi") |
| Bình luận mở rộng ngay trong bảng tin | `FeedPost.jsx` | Thiết kế: bấm "Bình luận" mở chi tiết bài (modal) → đề xuất mở modal chi tiết, cuộn tới ô bình luận (Q6) |
| Sửa/xoá bình luận, xem trả lời | `Comments.jsx` | Thêm "Sửa · Xoá" vào hàng meta "15 phút · Trả lời · Báo cáo" |
| Gợi ý cho bạn (AI recommendations, chế độ đồ thị thử nghiệm) | `Feed.jsx#Recommendations`, `AiProductCard.jsx` | Thẻ `Card` + lưới `ProductCard` thu nhỏ, đặt trong cột bảng tin hoặc cột phải dưới "Hỏi AI"; checkbox "thử nghiệm" dùng `Checkbox` |
| Gợi ý nhóm ở cột phải | `Feed.jsx#RightSidebar` | Thiết kế cột phải không có → dùng `UserRow`-kiểu cho nhóm (GroupAvatar) dưới "Người liên hệ" hoặc bỏ khỏi bảng tin vì đã có ở "Khám phá nhóm" (Q5) |
| Trạng thái hoạt động "Hoạt động 5 phút trước" trên hồ sơ | `Profile.jsx#ProfilePresence` | Dòng meta 13 muted dưới tên |
| Tab "Người theo dõi" / "Đang theo dõi" và "Bài viết (timeline)" trên hồ sơ | `Profile.jsx` | Thiết kế có Bài đăng · Đánh giá · Giới thiệu. Danh sách người theo dõi đã có ở trang Bạn bè (tab). Đề xuất giữ 2 tab cũ theo `Tabs` hoặc link số "312 người theo dõi" sang danh sách (Q5) |
| Nút "＋ Tạo bài đăng", "Chỉnh sửa trang cá nhân" trên hồ sơ của mình | `Profile.jsx` | Thiết kế chỉ có hồ sơ người khác → hàng nút: "Chỉnh sửa hồ sơ" (secondary, mở modal F03-5) + "Đăng bán" (primary) |
| Báo cáo của tôi (bảng) | `/my-reports` · `Me.jsx#MyReports` | Nav có mục "Báo cáo của tôi" nhưng không có màn → `DataTable` theo khuôn admin + `StatusBadge` |
| Tab cài đặt "Hồ sơ cá nhân", "Người đã chặn" | `Me.jsx` | Settings nav thiết kế: Hồ sơ cá nhân · Mật khẩu & bảo mật · Quyền riêng tư & chặn · Thông báo · Đăng xuất. Hồ sơ → modal F03-5 hoặc thẻ panel; Chặn → panel danh sách `UserRow`; "Thông báo" ⚠️ không có backend |
| Đánh dấu đã bán **chọn người mua** (`buyer-candidates`) | `PostDetail.jsx#MarkSold` | Menu "Đánh dấu đã bán" mở `Modal` nhỏ với `Select` người mua |
| Gỡ bài trong nhóm, khoá nhóm (admin), mở cấm bằng ID | `Groups.jsx`, `Admin.jsx#GroupLock` | Dùng `DataTable` + `ConfirmDialog`; trang admin "Khoá nhóm" + "Nhật ký thao tác" thêm vào sidebar admin với icon có sẵn (`users`, `book`/`clock`) (Q5) |
| Xoá hội thoại AI, chi tiết bằng chứng (constraints, evidence, channels) của AI | `AiAssistant.jsx` | Đặt trong thẻ trả lời AI dạng `KeyValueList`/`StatusBadge`; xoá hội thoại qua ••• của mục lịch sử |
| Đồng hồ đếm ngược tin tự huỷ, menu chọn TTL theo tin, báo cáo tin nhắn, đang gõ, đã xem | `Messages.jsx` | TTL: nút `clock` cạnh ô nhập (đúng như thiết kế) mở `PopoverMenu`; báo cáo tin: ••• trên bong bóng |
| Toast thông báo | `ToastContext.jsx` | Không có thiết kế → hộp `Alert` nổi góc dưới (Q8) |
| Pager (phân trang offset), "Đang tải…", "Bạn đã xem hết bài viết", "Tải lỗi — thử lại" | `common.jsx` | `Button secondary sm`, chữ 13 muted |
| Gợi ý xem Mailpit (dev) | `Auth.jsx#MailHint` | Giữ dạng `Alert info` chỉ khi môi trường dev |
| Trang 404 "Không tìm thấy trang" | `App.jsx` | `EmptyState` (eye-off/warning) giống F03-1a |
| Responsive (màn hẹp) | `styles.css` | Không có thiết kế → giữ hành vi co cột tối thiểu (Q4) |

---

## 7. Phần tử thiết kế chưa có backend hỗ trợ

Đã kiểm `webapp/backend/src/main/java/com/techmarket/**/controller/*Controller.java` và DTO. **Không tự bịa dữ liệu**; mặc định: phần tử thiếu dữ liệu thì **ẩn** (render có điều kiện) và ghi `TODO(backend)`; màn mới hoàn toàn thì dựng UI nhưng ẩn lối vào sau cờ `FEATURES` cho tới khi có API (Q2).

| Phần tử | Màn | Hiện trạng backend |
|---|---|---|
| Chip thông số (CPU, RAM·ổ) + "Like new **99%**" + mô tả trên thẻ bài | Bảng tin, nhóm | `PostSummary` không có `specs`, `conditionPercent`, `description` (chỉ `PostDetail` có) |
| "245 lượt xem", "8 lượt lưu" trên thẻ bài; "245 lượt xem" ở Bài của tôi | Bảng tin, Bài của tôi | `PostSummary` không có `viewCount`/`saveCount` (`PostDetail` có `viewCount`) |
| "Gợi ý theo dõi" (người dùng) + "3 bạn chung", "Chuyên MacBook" | Cột phải bảng tin, Bạn bè | Không có endpoint gợi ý người dùng/bạn chung |
| Badge số trên nav "Nhóm (3)" | Sidebar | Không rõ đếm gì; không có endpoint |
| Phụ đề "18 bài đang bán" trên thẻ bạn bè | Bạn bè | `UserSummary` chỉ có `ratingAvg` |
| "Tham gia 09/2025", "Phản hồi trong vài phút", "Đã xác thực email" trên hồ sơ người khác | Hồ sơ | `PublicProfile` không có `createdAt`/thời gian phản hồi |
| Lọc Đã lưu theo danh mục; "Đã lưu 2 ngày trước" | Đã lưu | `GET /users/me/saved-posts` không có `categoryId`; không có `savedAt` |
| "Từ người tôi theo dõi" | Chợ | `GET /posts/search` không có tham số này |
| OCR "Quét thông số từ ảnh" | Đăng bài, ô soạn bài | Không có API OCR (backend và ai-service) |
| Danh sách phiên đăng nhập theo thiết bị + đăng xuất từng thiết bị | Cài đặt | Chỉ có `POST /auth/logout` (`allDevices`) |
| "Ghi nhớ đăng nhập" | Đăng nhập | `Login` không có tham số |
| Số lần thử còn lại ("Còn 2 lần thử", "Bạn còn 3 lần thử") | Đăng nhập, OTP | Lỗi không kèm số lần còn lại |
| Cài đặt "Thông báo" | Cài đặt | Không có API tuỳ chọn thông báo |
| Tìm trong tin nhắn, tìm đoạn chat, lọc "Chưa đọc", "File phương tiện" | Tin nhắn | `GET /conversations` chỉ phân trang; không có tìm/lọc/media |
| "Tin nhắn tự huỷ: Tắt/24 giờ" **theo hội thoại** | Tin nhắn | Backend hỗ trợ `ttlSeconds` **theo từng tin** (UI hiện tại cũng vậy) → hiển thị là lựa chọn đang dùng cho ô nhập |
| Hạn mức 10 câu/ngày cho khách | Trợ lý AI | `/ai/chat` yêu cầu đăng nhập; chỉ có rate-limit 10/phút |
| Đính ảnh vào bình luận (icon ảnh trong ô bình luận) | Chi tiết bài | `CreateComment` chỉ có `content`, `parentId` |
| "Mới nhất ▾" sắp xếp bình luận | Chi tiết bài | Không rõ `PageQuery.sort` có hỗ trợ cho bình luận |
| Kiểm tra "bạn đã báo cáo bài này" trước khi mở form | Báo cáo | Không có API kiểm tra; chỉ có `/reports/me` |
| "Hoạt động 5 phút trước" của nhóm | Nhóm | `GroupItem` không có hoạt động gần nhất |
| Danh sách "Thành viên bị cấm · 2 [Quản lý]" | Cài đặt nhóm | Chỉ có `POST/DELETE bans`, không có `GET bans` |
| "Duyệt tất cả" yêu cầu tham gia | Nhóm | Không có API hàng loạt (có thể gọi lần lượt) |
| Chia sẻ trang cá nhân | Menu hồ sơ | Không có API (có thể chỉ sao chép đường dẫn — Q5) |
| Cột "Số bài" theo model/danh mục | Admin danh mục | `ModelItem`/`CategoryItem` không có đếm bài |
| Ô tìm toàn cục "Tìm người dùng, bài đăng…" | Admin header | Chỉ có tìm người dùng (`/admin/users?q=`) |
| Dữ liệu huấn luyện định giá (MAE, mẫu, CSV, huấn luyện lại, phiên bản) | Admin | Không có API |
| Knowledge Base tài liệu (thêm/xoá, số đoạn) | Admin | Chỉ có `POST /admin/ai/reindex` (dùng cho "Đồng bộ lại") |
| Lý do ẩn bài do vi phạm hiển thị cho chủ bài | Bài của tôi | `PostSummary` không có lý do |
| Delta "+8,2% tuần này" | Admin | Không có sẵn; có thể tự tính từ `series` của `/admin/stats` |

---

## 8. Điểm không nhất quán trong thiết kế (đã chọn phương án gần nhất)

| Vấn đề | Chọn |
|---|---|
| Thẻ bài: sheet Components r16 + viền border; màn luồng 02/07 r12, không viền, không bóng | Theo màn luồng (r12, không viền); `TODO(design)` |
| Mục nav active: r10 cao 52 (bảng tin/Chợ/Nhóm) vs r12 cao 48 (Cài đặt) | Một `NavItem`, prop `density="compact"` cho Cài đặt |
| Sidebar bảng tin không có mục "Bảng tin", các trang Bạn bè/Đã lưu thì có | Luôn hiện "Bảng tin" trừ khi đang ở `/` (giữ đúng từng màn) |
| Lớp phủ modal 0.55 (đa số) vs 0.5 (admin) | 0.55 |
| Ô tìm kiếm trong "App header" của sheet Components tô đen (lỗi mask khi export) | Theo màn luồng: nền surface-2 |
| Logo "TS" và chữ "TechSwap" vs sản phẩm TechMarket | Xem Q1 |
| Biểu tượng "Quét thông số" màu cam (`#D97706`) trên ô soạn bài, chỗ khác là AI tím | Giữ cam như thiết kế |
| Danh sách lý do báo cáo 5 mục vs backend 6 mã | Xem Q7 |
| "Tình trạng" ở Chợ có 4 chip (Mới, Như mới, Tốt, Khá) vs backend 5 (thêm POOR "Kém") | Thêm chip "Kém" cùng kiểu (Q7) |

---

## 9. Câu hỏi mở (cần chủ dự án)

| # | Câu hỏi | Phương án tạm chọn (code ghi `TODO(design)`) |
|---|---|---|
| **Q1** | Tên thương hiệu: "TechSwap"/"TS" (thiết kế) hay "TechMarket"/"TM" (app, README)? | Một hằng `BRAND` trong `src/brand.js`; tạm giữ **TechMarket / TM**, hình thức logo theo thiết kế |
| **Q2** | Phần tử/màn chưa có backend (mục 7): ẩn, hiển thị vô hiệu, hay chờ backend? | Ẩn phần tử thiếu dữ liệu; dựng sẵn màn OCR / Dữ liệu định giá / KB nhưng tắt lối vào bằng `FEATURES` |
| Q3 | Độ đậm chữ: Style tile ghi Bold/Regular nhưng đo thấy SemiBold (và có thể Medium) | Nạp 400/500/600/700 như mục 2.2 |
| Q4 | Có cần giao diện mobile/tablet? | Chỉ desktop ≥ 1280 như thiết kế; dưới 1280 co cột, không thiết kế riêng |
| **Q5** | Vị trí cho tính năng không có trong thiết kế (Chia sẻ, tab người theo dõi, gợi ý nhóm, admin Khoá nhóm/Nhật ký…) | Theo bảng mục 6 |
| Q6 | Bấm "Bình luận" trên thẻ bài: mở modal chi tiết (theo luồng) hay mở bình luận ngay dưới thẻ (hiện tại)? | Mở modal chi tiết |
| Q7 | Danh sách lý do báo cáo và tình trạng máy: theo thiết kế (5 lý do, 4 tình trạng) hay theo backend (6 / 5)? | Hiển thị đủ mã backend, nhãn thiết kế cho các mã trùng nghĩa |
| Q8 | Toast, phân trang, loading không có thiết kế | `Alert` nổi; `Button secondary sm`; chữ muted |
| **Q9** | Màu tim khi đã thả (thiết kế không có): đỏ `--color-danger` (kiểu Instagram) hay xanh `--color-primary`? Có hiển thị tim trong modal chi tiết bài? | Tim đặc màu `--color-danger`; có hiển thị trong chi tiết (nút đầu hàng hành động) |
| Q10 | Chỉ báo "đang gõ" (bong bóng •••) | 3 chấm `more-horizontal` muted trong bong bóng surface-2 |
| Q11 | Ô soạn bài trong bảng tin có "Quét thông số" và "AI gợi ý giá" — bấm vào đi đâu? | Mở `/posts/new` (OCR tắt theo Q2; "AI gợi ý giá" cuộn tới ô giá) |
| Q12 | "Story card" (thẻ tối có vòng avatar, giá) trong sheet Components không dùng ở màn nào — có cần? | Không làm |
| Q13 | Ảnh minh hoạ 2 thẻ sản phẩm ở hero auth là dữ liệu mẫu | Lấy 2 bài mới nhất từ `/feed` (khách xem được); không có thì ẩn khối |
| Q14 | Menu tài khoản (avatar) chưa có thiết kế | `PopoverMenu` chứa: hồ sơ, Chỉnh sửa hồ sơ, Cài đặt, Bài đăng của tôi, Đã lưu, Trang quản trị (admin), Đăng xuất |

---

## 10. Cần chủ dự án export / chụp thêm

1. **Bảng Người dùng admin không bị che** (Luồng 09, màn 3): modal khoá tài khoản che các cột giữa; cần frame không có modal để biết đủ cột và bộ lọc trạng thái.
2. **Menu avatar/tài khoản** (dropdown) và **header khi đang ở trang admin cho người dùng thường** — nếu có trong Figma.
3. **Tab "Đánh giá", "Giới thiệu"** của trang cá nhân. (Hồ sơ của chính mình: đã chốt — dựng theo đúng bố cục trang cá nhân người khác, chỉ đổi hàng nút.)
4. **Trang "Báo cáo của tôi"**, **thanh tìm kiếm header khi có gợi ý** (dropdown) — nếu có.
5. **Thông số chữ chính xác**: nếu có thể, export bản SVG **không** chuyển chữ thành path (Figma: bỏ "Outline text") hoặc gửi bảng text style (cỡ, độ đậm, line-height, letter-spacing). Hiện cỡ chữ là suy ra, sai số ±1px.
6. **Trạng thái hover/active/focus** của nút, nav, thẻ (hiện không có).
7. Nếu có: **thiết kế mobile**, **theme tối** (hiện xác nhận là không có).
8. Logo đồ hoạ (nếu thương hiệu khác chữ "TS").
