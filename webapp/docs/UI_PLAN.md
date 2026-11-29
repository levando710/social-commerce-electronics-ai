# UI_PLAN — Kế hoạch dựng lại giao diện TechMarket theo thiết kế "Mint Trust"

> Đọc trước: `webapp/docs/DESIGN_INVENTORY.md` (token, icon, component, bản đồ luồng, khoảng trống backend, câu hỏi mở).
> Stack giữ nguyên: React 18 + Vite, **JavaScript (JSX)**, **CSS thuần**, react-router 6. Không TypeScript, không Tailwind, không thư viện icon/UI.
> Mỗi gói (WP) đủ nhỏ cho một coding agent; làm **tuần tự** WP1 → WP7, sau đó các gói luồng WP8–WP16 có thể làm song song (trừ ghi chú phụ thuộc), WP17 cuối cùng.

Thư mục tile (ảnh tham chiếu) — viết tắt `TILES` trong tài liệu này, **mọi đường dẫn ảnh dưới đây đều là đường dẫn tuyệt đối đầy đủ**:
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\`
SVG gốc: `C:\Users\Khanh\Downloads\giao diện FE\`. Đo chính xác bằng script trong thư mục scratchpad (xem DESIGN_INVENTORY mục 0), ví dụ:
`python -I "C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\dump.py" "02 ·" 1700 296 1280 1000 20`
(lưu ý: script tìm file SVG theo chuỗi con của tên, ví dụ `"02 ·"`, `"Components"`; toạ độ in ra là tương đối so với góc trên-trái vùng nội dung dưới header).

---

## A. Quy ước chung cho mọi gói

1. **Token:** chỉ dùng `var(--…)` từ `src/styles/tokens.css`. Không viết mã màu hex/rgb, `px` cỡ chữ, bán kính, bóng trong component CSS/JSX.
   Ngoại lệ được phép: `0`, `1px` đường kẻ khi đã có `--border-width`, `100%`, `auto`, giá trị layout grid (`fr`, `minmax`) và kích thước ảnh/khung được định nghĩa bằng token layout.
2. **Icon:** chỉ `<Icon name="…" />`. Cấm emoji/ký tự làm icon (⌂ 👥 ✉ 🔔 🔖 ⚑ ⚙ ▤ ⎋ ✦ ☺ ＋ 🔍 📍 …). Ký tự văn bản hợp lệ: `★`, `←`, `↑`, `↓`, `·` (xem DESIGN_INVENTORY mục 3).
3. **Không thêm gì ngoài thiết kế**: không animation/transition/hover màu mới, không gradient, không font khác. Chỗ thiết kế không quy định → chọn phương án gần nhất và ghi chú thích `// TODO(design): …` (JSX) hoặc `/* TODO(design): … */` (CSS) kèm mã câu hỏi (Q1…Q14). Thiếu API → `// TODO(backend): …` và **ẩn** phần tử, không dùng dữ liệu giả.
4. **Không bỏ tính năng đang có**: giữ nguyên mọi lời gọi API, state, điều hướng; chỉ thay phần trình bày. Tính năng không có thiết kế → dựng bằng component dùng chung theo DESIGN_INVENTORY mục 6.
5. **Cấu trúc file mới**
   ```
   src/styles/tokens.css      ← token duy nhất (WP1)
   src/styles/base.css        ← reset + phần tử gốc (WP1)
   src/brand.js               ← BRAND {name, short} (WP5, Q1)
   src/features.js            ← FEATURES {ocr:false, pricingAdmin:false, knowledgeBase:false, sessions:false} (WP5, Q2)
   src/components/ui/         ← component cơ sở: <Name>.jsx + <Name>.css (import CSS ngay trong JSX)
   src/components/layout/     ← AppHeader, AccountMenu, SideNav, AuthLayout, AdminShell, PageLayouts
   src/components/post/       ← PostCard, PhotoGrid, PostActions, ReactionButton, Composer, ProductCard, ListingRow, CommentItem…
   src/components/social/     ← UserCard, UserRow, ContactRow, GroupCard, NotificationItem, ConversationItem, MessageBubble…
   src/assets/icons/*.svg     ← đã có (54 file) — KHÔNG sửa path
   ```
6. **Tên class:** tiền tố `ui-` + BEM nhẹ (`ui-btn`, `ui-btn--primary`, `ui-post-card__title`) để không đụng CSS cũ (`.btn`, `.card`, `.fb-*`) trong lúc chuyển đổi.
7. **Mỗi gói phải chạy được** `npm run build` (trong `webapp/frontend`) không lỗi, và app chạy `npm run dev` không lỗi console.
8. **Kiểm tra chung trước khi bàn giao gói** (chạy trong `webapp/frontend/src`):
   - Không có màu cứng ngoài token: `grep -rnE "#[0-9a-fA-F]{3,8}\b|rgba?\(" --include=*.css --include=*.jsx components pages styles | grep -v "styles/tokens.css"` → rỗng với các file đã chuyển đổi trong gói.
   - Không có emoji icon trong file đã chuyển đổi: `grep -nP "[\x{1F300}-\x{1FAFF}\x{2600}-\x{27BF}]" <file>` → rỗng.
   - So mắt với tile ở viewport 1280px (DevTools, zoom 100%): vị trí, kích thước, màu, bán kính, khoảng cách khớp ±2px.
9. Không commit trừ khi chủ dự án yêu cầu.

---

## B. Danh sách gói

| Gói | Nội dung | Phụ thuộc | Ước lượng |
|---|---|---|---|
| WP1 | Token + font + base CSS + vô hiệu hoá style phần tử cũ | — | S |
| WP2 | `Icon` + registry | WP1 | S |
| WP3 | Component cơ sở: nút, badge, chip, avatar, form controls, tabs, alert, empty, card | WP2 | L |
| WP4 | Lớp phủ: Modal, ConfirmDialog, PopoverMenu, Toast | WP3 | M |
| WP5 | Khung trang: AppHeader, AccountMenu, SideNav, layouts, AuthLayout, AdminShell, brand/features, định dạng tiền | WP4 | M |
| WP6 | Component bài đăng & thẻ nội dung: PostCard, PhotoGrid, PostActions, Composer, ProductCard, ListingRow, Comment… | WP5 | L |
| WP7 | **Reaction (thả tim)** | WP6 | S |
| WP8 | Luồng 01 — Auth + Cài đặt + phiên hết hạn | WP5 | M |
| WP9 | Luồng 02 — Bảng tin, chi tiết bài, báo cáo | WP7 | L |
| WP10 | Luồng 03 — Hồ sơ, đánh giá, chặn, bạn bè, sửa hồ sơ, đã lưu | WP6 | L |
| WP11 | Luồng 04 — Đăng/sửa bài, bài của tôi, (OCR ẩn) | WP6 | L |
| WP12 | Luồng 05 — Chợ (tìm kiếm) + Trợ lý AI | WP6 | M |
| WP13 | Luồng 06 — Nhắn tin | WP5 | M |
| WP14 | Luồng 07 — Nhóm | WP7 | L |
| WP15 | Luồng 08 — Thông báo + Báo cáo của tôi + 404 | WP5 | S |
| WP16 | Luồng 09 — Admin (+ Khoá nhóm, Nhật ký; Định giá/KB ẩn) | WP5 | L |
| WP17 | Dọn dẹp: xoá CSS cũ, rà icon/màu, rà TODO | tất cả | S |

S ≈ ½ ngày agent, M ≈ 1 ngày, L ≈ 1½–2 ngày.

---

## WP1 — Token, font, base CSS

**Tạo:** `src/styles/tokens.css`, `src/styles/base.css`.
**Sửa:** `index.html` (font), `src/main.jsx` (thứ tự import: `tokens.css` → `base.css` → CSS cũ), `src/styles.css`, `src/social.css`, `src/ai.css` (chỉ bọc selector phần tử, không đổi giao diện cũ).

Việc cần làm
1. `tokens.css`: khai báo trên `:root` **đúng** các token ở DESIGN_INVENTORY mục 2.1–2.5 (tên và giá trị). Không khai báo theme tối. Thêm chú thích nguồn (Style tile / đo SVG) cho từng nhóm.
2. `index.html`: `<link rel="preconnect" href="https://fonts.googleapis.com">`, `<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>`, `<link href="https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700&display=swap&subset=vietnamese" rel="stylesheet">`.
3. `base.css`: `html, body` dùng `--font-family-base`, `--font-size-body`, `--line-height-base`, `color: var(--color-text)`, `background: var(--color-bg)`; reset `button` (không nền, không viền, `font: inherit`, `color: inherit`, `cursor: pointer`), `input/select/textarea` (`font: inherit`), `a` (màu kế thừa), `img` (block, max-width 100%), `h1–h6`/`p` margin 0. `:focus-visible` dùng viền `--border-width-strong` `--color-primary` (`TODO(design)` — thiết kế không có focus ring).
4. CSS cũ: bọc **mọi selector phần tử** (`body`, `a`, `a:hover`, `h1…`, `p`, `hr`, `label`, `input…`, `button…`, `table`, `th`, `td`, `img`) bằng `:where(…)` để độ ưu tiên = 0 — ví dụ `button:hover, .btn:hover {…}` → `:where(button):hover, .btn:hover {…}`; `button.secondary` → `:where(button.secondary)`. Mục tiêu: trang cũ trông như cũ, nhưng class `ui-*` mới luôn thắng. Bỏ `font-family` cũ ở `:root` của `styles.css` (để font mới áp dụng).

Tham chiếu: `C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\png\style.png`, `C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\components_part1.png`.

Chấp nhận
- `tokens.css` là file **duy nhất** chứa mã màu (`grep -rnE "#[0-9a-fA-F]{6}" src/styles` chỉ ra `tokens.css`; CSS cũ được phép còn biến `--c-*` tới WP17).
- DevTools → Computed của `body`: font "Be Vietnam Pro", màu `rgb(14, 31, 26)`, nền `rgb(246, 250, 248)`.
- Không có `@media (prefers-color-scheme: dark)` trong dự án.
- Mọi trang cũ vẫn mở được, không vỡ bố cục (chỉ đổi font/nền).

---

## WP2 — Icon

**Tạo:** `src/components/ui/Icon.jsx`, `src/components/ui/Icon.css`, `src/components/ui/icons.js` (registry).
**Không sửa** file trong `src/assets/icons/` (54 file đã tách; danh sách tên ở DESIGN_INVENTORY mục 3).

Thiết kế
- `icons.js`: `const files = import.meta.glob('../../assets/icons/*.svg', { query: '?raw', import: 'default', eager: true });` → map `{ [name]: innerMarkup }` (cắt bỏ thẻ `<svg …>` ngoài, giữ nguyên `<path>`). Xuất `ICON_NAMES`.
- `<Icon name size="sm|md|lg" title className />`: render `<svg class="ui-icon ui-icon--{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden={!title} role={title ? 'img' : undefined}>` + `dangerouslySetInnerHTML` (nội dung là file tĩnh trong repo, an toàn). Tên không tồn tại → `console.warn` ở dev, render `null`.
- Kích thước bằng token: thêm vào `tokens.css` `--icon-size-sm: 16px; --icon-size-md: 20px; --icon-size-lg: 24px; --icon-size-xs: 12px` (chip thông số). Màu = `currentColor` (kế thừa từ chữ).
- Biến thể đặc: `heart-filled` (tự vẽ, có `TODO(design)` trong `icons.js`), `star-filled` (từ thiết kế).

Tham chiếu: `C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\icons_contact.png`, `C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\icons_original_row.png`, `C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\components_part1.png`.

Chấp nhận
- Trang tạm (hoặc story trong dev) render đủ 54 icon, so với `icons_contact.png` giống hệt hình dạng.
- `ICON_NAMES.length === 54`; `<Icon name="heart" />` trong thẻ có `color: var(--color-danger)` hiển thị đỏ.
- Không còn package icon nào trong `package.json`.

---

## WP3 — Component cơ sở

**Tạo** trong `src/components/ui/` (mỗi cái `.jsx` + `.css`): `Button`, `IconButton`, `CountBadge`, `Chip`, `StatusBadge`, `SpecChip`, `Avatar` (thay thế `Avatar`/`PresenceAvatar` trong `common.jsx` — giữ export cũ bằng cách re-export để không vỡ import), `GroupAvatar`, `Toggle`, `Checkbox`, `Radio`, `RadioCard`, `TextField`, `TextArea`, `Select`, `SearchInput`, `OtpInput`, `PasswordRules`, `Tabs`, `Alert`, `EmptyState`, `Card`, `KeyValueList`, `index.js` (xuất tất cả).
**Sửa:** `src/components/common.jsx` — `Avatar`, `PresenceAvatar`, `Field` chuyển sang dùng component mới (API giữ nguyên).

Số đo (từ sheet Components và màn luồng; đơn vị px; bán kính/màu/bóng lấy theo token tương ứng)

| Component | Đo |
|---|---|
| Button md | cao 36, padding ngang 16, chữ `--font-size-label` 600, pill, khoảng icon–chữ 6–8, icon `sm` |
| Button sm | cao 29 (outline 30 do viền), padding ngang 12, chữ `--font-size-meta` 600 |
| Button biến thể | primary: nền `--color-primary`, chữ `--color-on-primary` · secondary: nền surface, viền 1px `--color-border`, chữ text · ai: nền `--color-ai` · soft: nền `--color-primary-soft`, chữ primary · danger: nền `--color-danger`, chữ trắng · ghost: trong suốt, chữ primary 600 (biến thể `ghost-danger` chữ danger cho "Xoá đánh giá") · disabled: `opacity: var(--opacity-disabled)` |
| IconButton | 40×40 tròn, nền `--color-surface-2`, icon `md` màu text; `ai`: nền ai, icon trắng; size `sm` 36 |
| CountBadge | 20×18, `--radius-pill`, nền danger, chữ trắng 11 bold, viền 2px trắng; đặt lệch trên-phải nút (x +25, y −3 so với nút 40) |
| Chip | cao 32 (outline 33), padding ngang 14, chữ 13; chưa chọn: nền surface + viền border; chọn: nền primary-soft, chữ primary 600, không viền |
| StatusBadge | cao 21, padding ngang 8, chữ 11 600, pill; tone theo DESIGN_INVENTORY 4.1 |
| SpecChip | cao 25, padding ngang 8, `--radius-sm`, nền surface-2, icon `xs` màu primary, chữ 12 text |
| Avatar | 24/32/40/56/128; nền surface-2; chữ cái primary bold (cỡ ≈ 0.42×đường kính: 10/13/16/22/56 → map sang token cỡ chữ gần nhất); ảnh `object-fit: cover`; presence: chấm 9px primary viền 2px trắng ở góc dưới-phải; `ring`: viền 5px surface (hồ sơ) |
| Toggle | 36×20, núm 16 trắng cách mép 2; bật nền primary, tắt nền border |
| Checkbox | 18×18 `--radius-xs`; chọn: nền primary + `check` trắng; chưa: nền surface, viền 1.5 border |
| Radio | 16×16 tròn; chọn: viền 2 primary + chấm 8 primary; chưa: viền 1.5 border |
| RadioCard | cao 58, `--radius-lg`, viền 1 border, padding 12–16, icon `md` trái, tiêu đề 14 600 + mô tả 12 muted, radio phải; chọn: viền primary + nền primary-soft |
| TextField | nhãn 13 600 cách ô 8; ô cao 43, `--radius-lg`, viền 1 border, padding ngang 14, icon trái `md` muted cách chữ 10; focus: viền 1.5 primary; lỗi: viền 1.5 danger + thông báo 12 danger cách 6; readOnly: icon `lock`, chữ muted |
| TextArea | như TextField, cao tối thiểu 67 (báo cáo) / 83 (hồ sơ), padding 14 |
| Select | như TextField + `chevron-down` `md` phải (native `<select>` với `appearance: none`) |
| SearchInput | pill cao 40 (header 240 rộng; 38 trong tin nhắn), nền surface-2, không viền, icon `search` `sm` muted, chữ 14, placeholder muted |
| OtpInput | 6 ô 51×59, cách 11, `--radius-lg`, viền 1 border, số 24 bold căn giữa; ô đang nhập viền 1.5 primary; lỗi: viền + số danger |
| PasswordRules | hộp nền surface-2 `--radius-lg` padding 12–16; dòng 12: `check` primary / `x` danger, cách dòng 23 |
| Tabs | chữ 14, cách nhau 32; active: primary 600 + gạch dưới cao 3px bo `--radius-pill` rộng bằng chữ; chưa chọn: muted; đếm "(48)" cùng dòng |
| Alert | `--radius-lg`, padding 12 16, icon `md` màu tone, tiêu đề 14 600 màu tone, nội dung 13 text; tone: danger (danger-soft), warning (warning-soft), info (surface-2, tiêu đề màu text, icon primary), ai (ai-soft, chữ ai) |
| EmptyState | căn giữa; icon tròn 64 (primary-soft/icon primary hoặc warning-soft/icon warning); tiêu đề 18 bold cách icon 24; mô tả 14 muted; hàng nút cách 16 |
| Card | `plain`: surface `--radius-lg`; `raised`: + `--shadow-card`; `panel`: surface `--radius-2xl` viền 1 border, padding 20 |
| KeyValueList | 2 cột (nhãn 13 muted 120–130px / giá trị 14 600), hàng cách 26 |

Tham chiếu:
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\components_part1.png`,
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\components_part2.png`,
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow01_s1.png` (input, PasswordRules, checkbox),
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow01_s2.png` (OTP),
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow01_states_sheet.png` (lỗi, alert, nút mờ),
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow03_states_sheet.png` (EmptyState),
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow07_s2.png` (RadioCard, Toggle).

Chấp nhận
- Một trang dev tạm `/__ui` (chỉ trong `import.meta.env.DEV`, xoá ở WP17) hiển thị mọi biến thể; đặt cạnh `components_part1.png`/`components_part2.png` khớp màu, cao, bán kính.
- Mọi control dùng được bằng bàn phím (Checkbox/Radio/Toggle dùng `<input>` thật ẩn trực quan; Tabs dùng `role="tablist"`).
- `Avatar`/`PresenceAvatar` cũ vẫn hoạt động ở các trang chưa chuyển.

---

## WP4 — Lớp phủ

**Tạo:** `src/components/ui/Modal.jsx/.css`, `ConfirmDialog.jsx/.css`, `PopoverMenu.jsx/.css`, `src/components/ui/Toast.css`.
**Sửa:** `src/components/common.jsx#Modal` (chuyển sang Modal mới, giữ chữ ký `{title, onClose, children}`), `src/context/ToastContext.jsx` (chỉ phần render).

Số đo
- Modal: overlay `--color-overlay` phủ toàn màn (dưới header? — thiết kế phủ cả vùng dưới header, header vẫn hiện; chọn phủ toàn bộ viewport, `TODO(design)`), hộp surface `--radius-modal` `--shadow-modal`, padding 24; tiêu đề 20 bold; nút đóng `IconButton sm` (36) icon `x` ở góc phải, căn giữa theo tiêu đề; footer căn phải, nút cách 10; độ rộng qua prop: 480 (xác nhận), 520 (đánh giá), 540 (báo cáo), 560 (tạo nhóm), 640 (sửa hồ sơ), 820 (OCR), 1160 (chi tiết bài, padding 0). Cách mép trên 32–40.
  Tiêu đề có icon (OCR, khoá tài khoản): icon trong tròn 36 (nền ai hoặc danger-soft), cách chữ 10.
- ConfirmDialog: rộng 480, icon tròn 56 (danger-soft/warning-soft, icon `lg` màu tone) — thẻ trạng thái dùng 64 → chọn 56 cho dialog, `TODO(design)`; tiêu đề 20 bold cách icon 16; mô tả 14 muted; `bullets`: dòng có `check` primary; nút: "Huỷ" secondary + xác nhận (danger/primary).
- PopoverMenu: surface `--radius-xl` `--shadow-popover`, padding 6, rộng 260–280; mục cao 40, padding ngang 12, icon `md` + chữ 14 (mục có dòng phụ 12 muted); mục `danger`: chữ + icon danger, khi active nền danger-soft `--radius-md`. Đóng khi click ngoài / Esc. Định vị dưới-phải nút mở.
- Toast (không có thiết kế, Q8): `Alert` tone info/danger nổi góc dưới-trái, rộng 360, `--shadow-popover`.

Tham chiếu:
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow02_s3.png`,
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow03_s2.png`,
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow03_s3.png`,
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow04_s3.png`,
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow07_states_sheet.png`.

Chấp nhận
- Modal khoá cuộn `body`, Esc đóng, focus vào hộp khi mở và trả focus khi đóng; `PostModal` hiện tại vẫn khôi phục vị trí cuộn (giữ cơ chế `document.body.style.overflow`).
- Mọi `confirm()` của trình duyệt trong code (chặn, xoá chia sẻ, …) **chưa** cần thay ở gói này — các gói luồng sẽ thay bằng `ConfirmDialog`.

---

## WP5 — Khung trang

**Tạo:** `src/brand.js`, `src/features.js`, `src/components/layout/AppHeader.jsx/.css`, `AccountMenu.jsx`, `SideNav.jsx/.css` (+ `NavItem`), `PageLayouts.jsx/.css` (`FeedLayout` 3 cột, `NavPageLayout` 2 cột, `SidebarLayout` sidebar trắng 340 cao hết trang, `CenteredLayout` thẻ giữa 680), `AuthLayout.jsx/.css`, `AdminShell.jsx/.css`.
**Sửa:** `src/App.jsx` (thay `TopBar`, `AccountMenu`), `src/components/MainNav.jsx` (dùng `SideNav`, giữ export `MainNav`, `NavPage`), `src/utils.js#money` → định dạng `16.200.000đ`.

Số đo
- **AppHeader** (cao 56, nền surface, viền dưới 1px border, nội dung rộng 1280 căn giữa):
  logo tròn 40 primary, chữ `BRAND.short` trắng 14 bold, x=16; `SearchInput` 240×40 x=64 ("Tìm trên " + `BRAND.name`), submit → `/search?q=`;
  4 tab icon giữa (mỗi ô 104 rộng, cách 4, bắt đầu x=426 trong khung 1280): `home` → `/`, `shopping-bag` → `/search` (Chợ), `users` → `/groups`, `user-check` → `/friends`; icon `lg` (24) màu text-muted, active màu primary + gạch 3px primary đáy header;
  phải (x=1032, cách 8): `IconButton` `plus` → `/posts/new`; `IconButton ai` `sparkles` → `/assistant`; `message-square` + CountBadge (`unreadMessages`); `bell` + CountBadge (`unreadNotifications`); avatar 40 mở `AccountMenu`.
  Khách: `IconButton ai` + "Đăng nhập" (Button secondary sm, 91×30) + "Đăng ký" (Button primary sm) — theo `components_part2.png`.
  Giữ tooltip trạng thái realtime (`title`) như hiện tại.
- **AccountMenu** (Q14): `PopoverMenu` — avatar + tên (link hồ sơ), "Chỉnh sửa hồ sơ" (`pencil`), "Cài đặt" (`lock` — thiết kế không có icon bánh răng; dùng icon của mục "Mật khẩu & bảo mật", `TODO(design)`), "Bài đăng của tôi" (`tag`), "Đã lưu" (`bookmark`), "Trang quản trị" (`bar-chart`, chỉ admin), "Đăng xuất" (`log-out`).
- **SideNav** (rộng 300, x=16, mục cao 52, `--radius-md`, cách nhau 2): mục đầu = avatar 32 + tên 15 600 (link hồ sơ); mục: icon trong tròn 36 (nền primary-soft, icon `md` primary-ish/text) + nhãn 15; active: nền primary-soft hàng, tròn icon nền primary + icon trắng, nhãn primary 600; "Chat với AI": tròn nền ai, icon trắng; badge `CountBadge` 22×17 phải. Danh sách: (Bảng tin khi không ở `/`), Bạn bè, Nhóm, Chợ đồ cũ (`/search`), Đã lưu, Bài đăng của tôi, Chat với AI, Báo cáo của tôi; **giữ** mục cũ không có trong thiết kế: "Cài đặt tài khoản" (`lock`), "Trang quản trị" (admin, `bar-chart`) (DESIGN_INVENTORY mục 6). Đường kẻ 1px border rộng 300; tiêu đề "Lối tắt của bạn" 16 muted; nhóm: `GroupAvatar` 36 r10 + tên 14.
- **FeedLayout**: khung 1280, cột trái 300 (x=16), giữa 600 (x=340), phải 300 (x=964), cách 24, padding trên 16.
- **NavPageLayout**: trái 300 + nội dung (x=340, rộng 880), tiêu đề trang 24 bold.
- **SidebarLayout** (Chợ, Nhóm): sidebar 340 nền surface cao hết vùng, padding 16; nội dung x=364.
- **AuthLayout**: không có AppHeader; thanh trên (cao 72): logo vuông 36×36 `--radius-md` nền primary, chữ `BRAND.short` trắng 13 bold, x=32 + chữ `BRAND.name` 18 bold cách 10, phải: chữ 13 muted + Button secondary sm; khối hero 600×636 `--radius-hero` nền primary-soft ở x=82, padding 40: nhãn nhỏ (`sparkles` + 12 600 primary), tiêu đề 36 bold, mô tả 15 muted, 2 `ProductCard` mini (192×190), 3 dòng tính năng (icon tròn 32 surface + chữ 14); thẻ form 460 rộng `--radius-hero` viền 1 border `--shadow-auth`, padding 37, x=738.
- **AdminShell**: header 56 (logo 40 + "`BRAND.name` Admin" 18 bold; SearchInput 280 phải; avatar 40), sidebar 260 surface (mục cao 40 r10, icon trần `md` + chữ 15, active nền primary-soft chữ primary 600, badge đếm 27×17).

Tham chiếu:
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\components_part2.png`,
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow02_s1.png`,
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow03_s4.png`,
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow05_s1.png`,
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow01_s1.png`,
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow09_s1.png`.

Chấp nhận
- Header khớp `flow02_s1.png` (y 0–56) ±2px; đổi `BRAND` một chỗ đổi được mọi nơi.
- Tab active đúng theo route (`/`, `/search`, `/groups*`, `/friends`); badge đếm realtime còn chạy.
- `money(16200000) === '16.200.000đ'`.
- Mọi route cũ vẫn truy cập được.

---

## WP6 — Component bài đăng & thẻ nội dung

**Tạo** trong `src/components/post/`: `PostCard.jsx/.css`, `PostHeader.jsx`, `PhotoGrid.jsx/.css`, `PostActions.jsx/.css`, `SpecChips.jsx`, `Composer.jsx/.css`, `SharedPostCard.jsx`, `ProductCard.jsx/.css`, `ListingRow.jsx/.css`, `CommentItem.jsx/.css`, `CommentComposer.jsx`;
trong `src/components/social/`: `UserRow.jsx`, `UserCard.jsx`, `ContactRow.jsx`, `GroupCard.jsx`, `AiPromptCard.jsx` (+ `.css`).
**Sửa:** `src/components/FeedPost.jsx` (giữ export `FeedPost`, `PostFeed`, `PostLink`, `PostHead`, `PhotoGrid`, `GroupAvatar`, `useMessageSeller`, `SharedPost`, `ShareButton` — bên trong gọi component mới), `src/components/Comments.jsx`, `src/pages/Feed.jsx#Composer`.

Số đo — `PostCard` (rộng 600, surface, `--radius-lg`, không viền/bóng — DESIGN_INVENTORY mục 8)
- Header: padding 14 16; avatar 40; tên 14 600 (biến thể nhóm: tên nhóm, dòng meta "Người đăng · 45 phút"); meta 12 muted "2 giờ · Công khai · ★ 4.8" + `globe` `xs`; phải: `StatusBadge success` "Đang bán" (70×21) + nút ••• (`more-horizontal` `md` muted, 28) → `PopoverMenu` (Chia sẻ, Sửa bài — chủ bài, Báo cáo).
- Tiêu đề 17 bold (y+68 từ đỉnh thẻ), giá 20 bold `--color-price` (cách 8), hàng `SpecChip` (cách 12, chip cách 6) — chỉ render chip có dữ liệu: tình trạng (`shield`, `CONDITIONS`), khu vực (`map-pin`); CPU/RAM khi `PostSummary` có `specs` (`TODO(backend)`).
- Mô tả 14 (chỉ khi có `description`, `TODO(backend)`).
- `PhotoGrid`: ảnh 1 = 400×320, 2 ảnh phải 197×158.5, khe 3px, nền placeholder surface-2 + icon `image` `lg` primary; ô cuối "+N" (icon `image` + chữ 20 bold primary). 1 ảnh: full 600×320; 2 ảnh: 2 cột (`TODO(design)`).
- Hàng thống kê: cao 36, padding 0 16, chữ 12 muted: trái "12 bình luận" (+ "· 245 lượt xem" khi có), phải "8 lượt lưu" khi có.
- `PostActions`: viền trên 1px border, cao 44, các nút chia đều, mỗi nút icon `md` + chữ 14 600 muted cách 8: **[ReactionButton — WP7]**, Bình luận (`message-circle`), Lưu (`bookmark`; đã lưu → `bookmark` màu primary, nhãn "Đã lưu", `TODO(design)`), Nhắn tin (`message-square`; ẩn với chủ bài/bài không còn bán như hiện tại).
- `SharedPostCard`: `Card` cùng kích thước, header người chia sẻ (avatar 40 + "X đã chia sẻ một bài viết" 14 + meta), lời bình 14, `PostCard` lồng có viền 1px border `--radius-lg` cách lề 16.
- `Composer` (600×120, `--shadow-card`): avatar 40 + ô giả pill 518×41 surface-2 "Bạn muốn bán gì hôm nay, {tên}?" 15 muted; đường kẻ; 3 nút: `image` primary "Ảnh/video", `scan` warning "Quét thông số", `sparkles` ai "AI gợi ý giá" (14 600 muted) — tất cả đi tới `/posts/new` (Q11). Khách: `Card` + văn bản + link đăng nhập theo khuôn (giữ tính năng cũ).
- `ProductCard`: nền surface, viền 1px border, `--radius-xl` (đo 13.5 ≈ 14); rộng theo lưới — 192 (hero auth), 263 (hồ sơ, 3 cột), 204 (Chợ, 4 cột); cao 190; ảnh placeholder cao 104, cách mép 8, `--radius-xl`, nền surface-2; badge góc phải-trên ảnh: pill trắng cao 19, chữ 11 600 text ("Like new", "99%", "Đã bán"); giá 15 bold price (cách ảnh 12), tên 14, meta 12 muted ("Cầu Giấy · 2 giờ").
- `ListingRow` (880 rộng, cao 115–119, surface `--radius-lg` `--shadow-card`): thumbnail 120×90 `--radius-md` surface-2 (Bài của tôi). Ở màn Đã lưu, ô ảnh trong tile chỉ là một dải 140×24 nền surface-2 (lỗi khung ảnh trong file thiết kế) → dùng 120×90 cho cả hai (`TODO(design)`); tiêu đề 16 bold, giá 15 bold price, meta 13 muted, dòng phụ 12 muted; hành động phải.
- `CommentItem`: avatar 32; bong bóng surface-2 `--radius-xl` padding 8 12, tên 13 600, nội dung 14; meta 12 muted "15 phút" + "Trả lời" + "Báo cáo" 12 600 muted (cách 14) + "Sửa · Xoá" khi `canDelete` (giữ tính năng); trả lời lùi 40.
- `CommentComposer`: avatar 32 + pill 431×37 nền `--color-surface-subtle` viền border, placeholder "Viết bình luận…", icon `image` muted phải (⚠️ ẩn — không có API ảnh bình luận) + nút `send` primary.
- `UserRow`: avatar 40, tên 14 600, phụ 12 muted, nút phải (Button soft sm 97×29 "Theo dõi" + icon `user-plus`).
- `UserCard` (282×189, `--shadow-card`, `--radius-lg`): avatar 56 căn giữa, tên 15 600, phụ 12 muted, 2 nút sm: "Nhắn tin" soft (icon `message-square`) + "Bỏ theo dõi" secondary.
- `ContactRow`: avatar 32 + presence, tên 14 500, cao 46.
- `GroupCard` (277×220, panel `--radius-2xl`): bìa 110 surface-2 + icon `users` `lg` primary; tên 15 bold; phụ 12 muted; nút full width sm (soft/secondary).
- `AiPromptCard` (300×102, surface, viền 1 ai, `--radius-lg`, `--shadow-card`): icon tròn 36 ai, tiêu đề 14 bold, phụ 12 muted, Button ai sm full width "Hỏi AI ngay".

Tham chiếu:
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\components_part3.png`,
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\components_part4.png`,
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow02_s1.png`,
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow02_s2.png` (bình luận),
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow03_s1.png` (ProductCard),
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow03_s4.png` (UserCard),
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow03_s6.png`, `C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow04_s3.png` (ListingRow),
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow07_s1.png` (GroupCard),
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow07_s3.png` (PostCard biến thể nhóm).

Chấp nhận
- `PostCard` đặt cạnh `components_part3.png` khớp vị trí/khoảng cách ±2px (trừ hàng hành động có thêm tim).
- Lưu/bỏ lưu, mở bài (overlay giữ trang nền), nhắn người bán, chia sẻ, sửa bài, bình luận (thêm/sửa/xoá/trả lời/báo cáo) vẫn chạy.
- Không còn emoji trong `FeedPost.jsx`, `Comments.jsx`, `Feed.jsx#Composer`.

---

## WP7 — Reaction (thả tim)

**Hợp đồng backend** (agent backend đang làm; `ReactionController` đã có trong repo):
`PUT /api/v1/posts/{postId}/reactions` và `DELETE /api/v1/posts/{postId}/reactions` → `data: { postId, isReacted, reactionCount }`; mọi phản hồi bài đăng (`PostSummary`, `PostDetail`) có thêm `reactionCount`, `isReacted`. (`GET …/reactions` liệt kê người thả — không có thiết kế, không làm UI.)

**Tạo:** `src/components/post/ReactionButton.jsx` (+ CSS trong `PostActions.css`), `src/api/reactions.js` (`react(postId)`, `unreact(postId)` dùng `api.put` / `api.del`).
**Sửa:** `src/components/post/PostActions.jsx` (ReactionButton là **mục đầu tiên**), `src/pages/PostDetail.jsx` (đặt `ReactionButton` dạng icon-only đầu hàng hành động — theo Q9, có `TODO(design)`), nơi cập nhật cache danh sách (`useCursorList.setItems` / `invalidateLists`).

Hành vi
- Hiển thị: icon `heart` (chưa thả) / `heart-filled` (đã thả) cỡ `md` + số `reactionCount` (14 600). Chưa thả: màu như các nút khác (`--color-text-muted`); đã thả: icon + số màu `--color-danger` (`TODO(design)` Q9). Số = 0 → chỉ hiện icon (như kiểu Instagram; `TODO(design)`), có `aria-label="Thích (n)"`, `aria-pressed`.
- Bấm: **cập nhật lạc quan** (đảo `isReacted`, ±1 số), gọi `PUT` khi thả / `DELETE` khi bỏ; thành công → lấy `isReacted`, `reactionCount` từ phản hồi (nguồn sự thật); lỗi → hoàn tác + `toast.error`. Khoá nút trong lúc chờ (tránh bấm đúp gửi 2 lệnh). Không thêm animation (thiết kế không có).
- Khách (chưa đăng nhập): không gọi API, mở hộp "Đăng nhập để tiếp tục" (`flow02_s1_state1.png`; component do WP9 dựng — trước WP9 dùng `toast.push('Đăng nhập để thả tim')` + `TODO`).
- Đồng bộ: sau khi đổi, gọi `onChanged?.({ isReacted, reactionCount })` để `PostFeed` cập nhật phần tử trong `list.items` (để quay lại danh sách không thấy số cũ); modal chi tiết cập nhật state riêng và cập nhật bài tương ứng trong cache danh sách nếu có.
- `SharedPostCard`: tim thuộc **bài gốc** (postId gốc).
- Bài không còn khả dụng (404/403) → hoàn tác, hiển thị lỗi bằng toast.

Tham chiếu:
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\components_part3.png` (hàng hành động gốc),
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow02_s1.png`,
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow02_s1_state1.png`,
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\icons_contact.png` (heart / heart-filled).

Chấp nhận
- Hàng hành động: [♥ n] [Bình luận] [Lưu] [Nhắn tin] chia đều 4 cột trong thẻ 600px, cùng cỡ chữ/màu với 3 nút còn lại.
- Thả tim → icon đặc đỏ, số +1 ngay; tải lại trang vẫn đúng (từ `isReacted` của API); bỏ tim → về outline, −1.
- Bấm nhanh 5 lần không tạo lệnh chồng (Network tab: tối đa 1 request đang chờ).
- Tắt mạng → bấm → hoàn tác + thông báo lỗi.
- Khách bấm → hộp đăng nhập, không có request.
- Tim hiển thị ở bảng tin, bảng tin nhóm, timeline hồ sơ, bài được chia sẻ, chi tiết bài.

---

## WP8 — Luồng 01: Auth, Cài đặt, phiên hết hạn

**Sửa:** `src/pages/Auth.jsx` (Login, Register, VerifyEmail, ForgotPassword, ResetPassword), `src/pages/Me.jsx` (layout Cài đặt + `Security`, `Blocks`, tab hồ sơ), `src/App.jsx` (đăng ký `onSessionExpired` → `ConfirmDialog`).
**Tạo:** `src/components/layout/SettingsNav.jsx` (dùng `NavItem` compact), `src/components/SessionExpiredDialog.jsx`.

Màn & số đo
- Đăng ký (`flow01_s1.png`): thẻ form: tiêu đề 26 bold; mô tả 14 muted; TextField có icon (`user`, `mail`, `lock`); `PasswordRules` hiện khi gõ mật khẩu (quy tắc: ≥ 8 ký tự, hoa + thường, ≥ 1 số — đối chiếu validate backend); Checkbox điều khoản; Button primary block "Tạo tài khoản". Thanh trên: "Đã có tài khoản? [Đăng nhập]".
  Trạng thái: `flow01_s1_state1.png` (email đã đăng ký → lỗi dưới ô email), `flow01_s1_state2.png` (lỗi mật khẩu + không khớp; nút mờ khi form chưa hợp lệ).
- Xác thực email (`flow01_s2.png`): icon `mail` trong tròn 64 primary-soft; tiêu đề; "Nhập mã 6 số vừa gửi tới m*****h@gmail.com" (che email); `OtpInput`; hàng: `clock` + "Mã hết hạn sau" + đếm ngược 600 primary (từ `otpExpiresIn`), phải "Gửi lại mã sau 45s" (từ `retryAfter`; hết đếm → Button ghost "Gửi lại mã"); Button "Xác thực & kích hoạt"; ghost "← Đổi email đăng ký". Trạng thái `flow01_s2_state1.png` (lỗi `OTP_INVALID`: ô đỏ + Alert danger; bỏ dòng "Bạn còn n lần thử" — `TODO(backend)`), `flow01_s2_state2.png` (`OTP_EXPIRED`/`OTP_TOO_MANY_ATTEMPTS`: Alert warning `clock` + Button `send` "Gửi mã mới" + chú thích 12 muted). Giữ `MailHint` (dev) dạng Alert info.
- Đăng nhập (`flow01_s3.png`): Checkbox "Ghi nhớ đăng nhập" (⚠️ không có tham số — ẩn, `TODO(backend)`), ghost "Quên mật khẩu?" phải; divider "hoặc" (đường 1px + chữ 12 muted); Button secondary block `eye` "Xem bảng tin với tư cách khách" → `/`. Trạng thái: `flow01_s3_state1.png` (`INVALID_CREDENTIALS` → ô mật khẩu đỏ + dòng lỗi, không có số lần), `flow01_s3_state2.png` (`LOGIN_TEMPORARILY_LOCKED` → Alert danger `lock` + đếm ngược từ `retryAfter` + nút mờ + ghost "Quên mật khẩu?"), `flow01_s3_state3.png` (PENDING_VERIFY → Alert warning `mail` + Button secondary `send` "Gửi lại mã xác thực"), `flow01_s3_state4.png` (`ACCOUNT_LOCKED` → Alert danger `ban`, "Khoá đến {lockedUntil}", lý do nếu payload có).
- Quên mật khẩu (`flow01_s4.png`), Đặt mật khẩu mới (`flow01_s5.png`, `flow01_s5_state1.png`).
- Cài đặt (`flow01_s6.png`): `NavPageLayout` với **SettingsNav** (panel 300 `--radius-2xl` viền; tiêu đề "Cài đặt" 20 bold; mục cao 48 `--radius-lg`, icon tròn 34: Hồ sơ cá nhân `user` · Mật khẩu & bảo mật `lock` · Quyền riêng tư & chặn `ban` · Thông báo `bell` (⚠️ ẩn) · đường kẻ · Đăng xuất `log-out`). Nội dung 871 rộng, các panel cách 21:
  "Thông tin tài khoản" (KeyValueList: Email, Vai trò `StatusBadge neutral`, Ngày tham gia; phải `StatusBadge success` trạng thái);
  "Đổi mật khẩu" (mô tả 13 muted; Mật khẩu hiện tại full; Mới + Nhập lại 2 cột; "Cập nhật mật khẩu" primary + "Huỷ" secondary) — trạng thái `flow01_s6_state1.png`, `flow01_s6_state2.png`;
  "Phiên đăng nhập": Button danger sm `log-out` "Đăng xuất mọi thiết bị" (✅ `POST /auth/logout {allDevices:true}`); danh sách thiết bị ⚠️ ẩn sau `FEATURES.sessions`.
  Tab "Hồ sơ cá nhân" → panel chứa form hồ sơ (cùng nội dung modal F03-5; WP10 dựng modal, gói này dùng lại component form `ProfileForm`). "Quyền riêng tư & chặn" → panel danh sách đã chặn (`UserRow` + "Bỏ chặn").
- Phiên hết hạn (`flow01_s6_state3.png`): `ConfirmDialog` tone warning, icon `clock`, "Phiên đăng nhập đã hết hạn", "Vui lòng đăng nhập lại để tiếp tục.", nút primary "Đăng nhập lại" → `/login` (lưu `from`).

Tham chiếu (đầy đủ):
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow01_s1.png` … `flow01_s6.png` (cùng thư mục: `flow01_s2.png`, `flow01_s3.png`, `flow01_s4.png`, `flow01_s5.png`, `flow01_s6.png`),
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow01_states_sheet.png` và từng thẻ `flow01_s1_state1.png`, `flow01_s1_state2.png`, `flow01_s2_state1.png`, `flow01_s2_state2.png`, `flow01_s3_state1.png` … `flow01_s3_state4.png`, `flow01_s5_state1.png`, `flow01_s6_state1.png` … `flow01_s6_state3.png` (cùng thư mục),
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\transitions2.png`.

Chấp nhận
- 5 màn auth khớp tile ±2px ở 1280×(chiều cao màn); hero dùng 2 bài thật từ `/feed` hoặc ẩn (Q13).
- Mọi mã lỗi backend ở trên hiển thị đúng trạng thái tương ứng.
- Refresh token hỏng → hộp "Phiên đăng nhập đã hết hạn".
- Cài đặt: đổi mật khẩu, đăng xuất mọi thiết bị, bỏ chặn, sửa hồ sơ, đổi avatar/ảnh bìa vẫn chạy; link cũ `/me?tab=…` vẫn đúng.

---

## WP9 — Luồng 02: Bảng tin, chi tiết bài, báo cáo

**Sửa:** `src/pages/Feed.jsx`, `src/pages/PostDetail.jsx` (cả `PostModal`), `src/components/common.jsx#ReportButton` (→ `src/components/ReportDialog.jsx`), `src/App.jsx` (route overlay giữ nguyên).
**Tạo:** `src/components/LoginRequiredDialog.jsx` (dùng chung cho tim, lưu, bình luận, nhắn tin, theo dõi — thay các `toast.push('Đăng nhập để …')`).

Màn & số đo
- Bảng tin (`flow02_s1.png`): `FeedLayout`; cột trái `SideNav` (+ "Lối tắt của bạn" = nhóm đã tham gia); giữa: `Composer`, (giữ) "Gợi ý cho bạn" (recommendations) dạng `Card` + lưới `ProductCard` 3 cột + Checkbox thử nghiệm (DESIGN_INVENTORY mục 6), `PostFeed`, `LoadMore`; cột phải: `AiPromptCard` → `/assistant`, đường kẻ, "Gợi ý theo dõi" ⚠️ ẩn (`TODO(backend)`), "Người liên hệ" (tiêu đề 16 muted + `search` + •••; `ContactRow` từ `/users/me/friends` + presence), (giữ) "Gợi ý nhóm" theo `UserRow`/`GroupAvatar` dưới cùng (Q5).
  Trạng thái: `flow02_s1_state1.png` (LoginRequiredDialog: tròn 64 primary-soft chứa "?" 24 bold primary, tiêu đề 18 bold, mô tả, "Đăng nhập" primary + "Tạo tài khoản" secondary), `flow02_s1_state2.png` (EmptyState `users` + "Khám phá nhóm" soft + "Tới Chợ" primary `shopping-bag`).
- Chi tiết bài modal (`flow02_s2.png`): Modal 1160×(cao tới 909), nền phải surface; **trái 620** nền `--color-media-bg`: "1 / 6" 14 600 trắng (x+20,y+20), nút `x` trắng phải; ảnh 580×440 `--radius-lg`; hàng thumbnail 82×62 `--radius-md`, đang chọn viền 2 primary; ảnh thật `object-fit: contain`.
  **Phải** (padding 20): người bán (avatar 40, tên 14 600, "★ 4.8 (23 đánh giá) · 2 giờ" 12 muted) + Button soft sm `user-plus` "Theo dõi" (ẩn với chủ bài/đã theo dõi → "Đang theo dõi") + •••; tiêu đề 20 bold; giá 24 bold price + `StatusBadge success` + `StatusBadge neutral` (quyền xem); hộp thông số 500×202 `--color-surface-subtle` `--radius-lg` (KeyValueList: Danh mục, Thương hiệu, Model, Cấu hình, Tình trạng, Phụ kiện, Khu vực + mọi spec có trong `orderedSpecs`); mô tả 14; hàng hành động: **ReactionButton icon-only 40 (Q9)** + "Nhắn tin người bán" primary 320 (`message-square`) + "Lưu" secondary + `IconButton` `share` + `IconButton` `flag` (icon danger) — chủ bài: thay bằng "Sửa bài" + "Đánh dấu đã bán" (giữ `MarkSold` chọn người mua trong Modal); đường kẻ; "Bình luận (12)" 16 bold + ghost "Mới nhất ▾" (⚠️ nếu không có sort thì ẩn); `CommentItem` list; `CommentComposer` ghim đáy.
  Trang `/posts/:id` (mở trực tiếp, không overlay): cùng bố cục nhưng là thẻ 1160 giữa trang (`TODO(design)`).
  Trạng thái: `flow02_s2_state1.png` (EmptyState warning `eye-off` + "Về Bảng tin" secondary), `flow02_s2_state2.png` (ô bình luận khoá: pill surface-2 + `ban` + chữ muted, khi lỗi `BLOCKED_RELATIONSHIP`), `flow02_s2_state3.png` (SOLD: badge neutral "Đã bán", giá màu muted, Alert warning `tag` "Sản phẩm đã được bán").
- Báo cáo (`flow02_s3.png`): Modal 540: tiêu đề "Báo cáo {bài đăng|bình luận|người dùng|nhóm|tin nhắn}"; khối xem trước 492×68 `--color-surface-subtle` (thumbnail 48 surface-2 r10 + tiêu đề 14 600 + phụ 12 muted); "Lý do báo cáo" 14 600; danh sách Radio (mục cao 40, chọn nền primary-soft `--radius-md`) — đủ 6 mã backend (Q7); "Mô tả chi tiết" TextArea; "Ảnh bằng chứng" + "1/2" phải; UploadTile 120×96 (ô tải nét đứt 1.5 border, `upload` primary + "Thêm ảnh" 12 600 primary); footer "Huỷ" + "Gửi báo cáo" danger `flag`. Trạng thái `flow02_s3_state1.png` (lỗi trùng báo cáo → Alert warning + nút mờ; ⚠️ không kiểm tra trước), `flow02_s3_state2.png` (ảnh > 5MB/sai định dạng: ô lỗi viền 2 danger + icon danger + dòng 13 danger).

Tham chiếu:
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow02_s1.png`,
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow02_s2.png`,
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow02_s3.png`,
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow02_states_sheet.png`
(từng thẻ: `flow02_s1_state1.png`, `flow02_s1_state2.png`, `flow02_s2_state1.png`, `flow02_s2_state2.png`, `flow02_s2_state3.png`, `flow02_s3_state1.png`, `flow02_s3_state2.png` cùng thư mục).

Chấp nhận
- 3 màn khớp tile; mở bài từ bảng tin ra modal, đóng modal giữ vị trí cuộn (như hiện tại); F5 trên `/posts/:id` vẫn xem được.
- Báo cáo gửi đúng payload `{targetType, targetId, reason, description, imageUrls}`; tối đa 2 ảnh.
- Mọi hành động cần đăng nhập dùng `LoginRequiredDialog`.

---

## WP10 — Luồng 03: Hồ sơ, đánh giá, chặn, bạn bè, sửa hồ sơ, đã lưu

**Sửa:** `src/pages/Profile.jsx` (+ `RateModal`, `Ratings`, `UserList`), `src/pages/Me.jsx` (`Friends`, `Blocks`, `Saved`, `ProfileTab`).
**Tạo:** `src/components/profile/ProfileHeader.jsx/.css`, `RatingStars.jsx`, `RatingSummary.jsx`, `EditProfileModal.jsx` (+ `ProfileForm.jsx` dùng chung với Cài đặt), `BlockConfirmDialog.jsx`.

Màn & số đo
- Hồ sơ (`flow03_s1.png`): khối trắng full width (viền dưới 1 border, cao 453 tính cả bìa); bìa cao 220 nền surface-2 (ảnh thật `object-fit: cover`, placeholder icon `image` `lg` primary); avatar 128 + viền 5px surface (tổng 138) ở x=33, đỉnh cách đáy bìa 16 — **không chồng lên bìa**; tên 28 bold (x=192, ngang tâm avatar); dòng sao (5 `star-filled` `sm` rating) + "4.8 · 23 đánh giá" 13 600 + "· 312 người theo dõi · 18 bài đang bán" 13 muted; dòng badge "Bạn bè" (StatusBadge success) + khu vực 13 muted; nút phải (cao 36–37): "Đang theo dõi" secondary `user-check` / "Theo dõi" primary `user-plus`, "Nhắn tin" primary `message-square`, "Đánh giá" soft `star` (disabled + tooltip khi `!canRate`), IconButton ••• → PopoverMenu (`share` Chia sẻ trang cá nhân — sao chép link, `flag` Báo cáo người dùng, `ban` Chặn danger). Hồ sơ của mình (chủ dự án đã chốt): dùng **đúng bố cục trang cá nhân người khác** (bìa, avatar, tên, tab, hai cột), chỉ thay hàng nút bằng "Chỉnh sửa hồ sơ" secondary `pencil` + "Đăng bán" primary `plus`; không có Theo dõi / Nhắn tin / Đánh giá / Chặn / Báo cáo.
  Tabs (x=37, gạch dưới đáy khối): Bài đăng · Đánh giá (n) · Giới thiệu · (giữ) Người theo dõi · Đang theo dõi (Q5).
  Thân (nền bg, padding 32): trái 339 — panel "Giới thiệu" (bio 14, dòng icon `map-pin` khu vực, (giữ) presence "Hoạt động …", `shield` "Đã xác thực email" ⚠️ ẩn nếu không có dữ liệu) + panel "Đánh giá" (số 40 bold, sao, "23 lượt đánh giá" 13 muted, thanh 5★/4★/3★(/2★/1★) cao 8 `--radius-pill` warning trên surface-2 + số phải, từ `summary.distribution`); phải: "Bài đang bán" 20 bold + Chip Tất cả/Đang bán/Đã bán + lưới `ProductCard` 3 cột (278×190, khe 8). Trạng thái `flow03_s1_state1.png`.
  Timeline (bài dạng PostCard) giữ ở tab "Bài đăng" khi chọn chip "Tất cả"? → giữ hiện tại: lưới cho Đang bán/Đã bán, timeline cho Tất cả (`TODO(design)`).
- Modal đánh giá (`flow03_s2.png`): 520; avatar 56 giữa; tên 15 600; 5 sao 40 (`star-filled` rating / `star` border); nhãn "Tốt — 4/5 sao" 14 600 rating (1 Rất tệ · 2 Tệ · 3 Bình thường · 4 Tốt · 5 Tuyệt vời — `TODO(design)` nhãn 1–3,5); TextArea 110 cao; footer: ghost-danger "Xoá đánh giá" trái (khi đã có), "Huỷ", "Gửi đánh giá". Trạng thái `flow03_s2_state1.png`, `flow03_s2_state2.png` (Alert info `star` "Bạn đã đánh giá 4 sao" + trích + ngày; "Sửa đánh giá" secondary `pencil`, "Xoá" secondary `trash`).
- Chặn (`flow03_s3.png`): PopoverMenu 260 + ConfirmDialog 480 (icon `ban` danger, "Chặn {tên}?", 3 bullet `check` primary, "Huỷ" + "Chặn" danger `ban`).
- Bạn bè (`flow03_s4.png`): `NavPageLayout`; tiêu đề 24 + SearchInput 259×39 viền border nền surface (khác header!) phải; Tabs: Bạn bè (n) · Đang theo dõi (n) · Người theo dõi (n) · Đã chặn (n) — đếm từ `totalItems`; lưới `UserCard` 3 cột (282×189, khe 16). Tab Đã chặn (`flow03_s4_state1.png`): `UserRow` + Button secondary sm "Bỏ chặn" + Alert warning.
- Sửa hồ sơ (`flow03_s5.png`): Modal 640: bìa 592×150 surface-2 `--radius-lg` + Button secondary sm `camera` "Đổi ảnh bìa" góc dưới-phải; avatar 128 + "Ảnh đại diện" 14 600 + "JPG, PNG, WEBP · tối đa 5 MB" 12 muted + Button soft sm `upload` "Tải ảnh lên"; Họ và tên; Giới thiệu (TextArea 83); SĐT + Khu vực (`map-pin`) 2 cột; Email readOnly (`lock`); "Huỷ" + "Lưu thay đổi". Mở từ AccountMenu và nút trên hồ sơ mình; `/me?tab=profile` vẫn dùng `ProfileForm`. Trạng thái `flow03_s5_state1.png`, `flow03_s5_state2.png`.
- Đã lưu (`flow03_s6.png`): tiêu đề 24 + "12 mục" 13 muted phải; Chip lọc danh mục ⚠️ ẩn (`TODO(backend)`); `ListingRow` (Nhắn tin primary sm, Bỏ lưu secondary sm `bookmark`, ••• → menu "Chia sẻ", "Báo cáo"). Trạng thái `flow03_s6_state1.png`.

Tham chiếu:
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow03_s1.png`, `C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow03_s2.png`, `C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow03_s3.png`, `C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow03_s4.png`, `C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow03_s5.png`, `C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow03_s6.png`,
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow03_states_sheet.png` (từng thẻ `flow03_s1_state1.png`, `flow03_s2_state1.png`, `flow03_s2_state2.png`, `flow03_s4_state1.png`, `flow03_s5_state1.png`, `flow03_s5_state2.png`, `flow03_s6_state1.png` cùng thư mục).

Chấp nhận
- Theo dõi/bỏ, nhắn tin, đánh giá (tạo/sửa/xoá), chặn/bỏ chặn, báo cáo người dùng, sửa hồ sơ + ảnh, bỏ lưu — chạy như trước.
- Không còn `confirm()`/`alert()` trong `Profile.jsx`, `Me.jsx`.

---

## WP11 — Luồng 04: Đăng/sửa bài, Bài của tôi, OCR (ẩn)

**Sửa:** `src/pages/PostForm.jsx`, `src/components/PriceHint.jsx` (→ `PriceSuggestion`), `src/pages/Me.jsx#MyPosts`, `src/pages/PostDetail.jsx#MarkSold` (tách ra `src/components/post/MarkSoldDialog.jsx` dùng chung).
**Tạo:** `src/components/post/PostPreview.jsx/.css`, `src/components/post/OcrScanModal.jsx` (chỉ render khi `FEATURES.ocr`), `src/components/post/PostOwnerMenu.jsx`.

Màn & số đo
- Form (`flow04_s2.png`): 2 cột full width dưới header: **trái 460** nền surface, padding 20, cuộn riêng; **phải** nền bg, padding 24, `PostPreview` sticky.
  Trái: hàng tiêu đề: IconButton 36 `x` (thoát → quay lại) + "Bài niêm yết mới"/"Sửa bài đăng" 22 bold; người đăng (avatar 40 + tên 14 600 + "Đăng vào: Trang cá nhân|Nhóm X" 12 muted) + Button secondary sm `chevron-down` "Đổi" (chọn nhóm đã tham gia, thay `?groupId`); "Ảnh sản phẩm · 1–10 ảnh" 15 bold; ô ảnh 88×88 `--radius-lg` (thumbnail) + UploadTile nét đứt "+ 3/10"; Button soft block `scan` "Quét thông số từ ảnh (OCR)" (chỉ khi `FEATURES.ocr`); đường kẻ; Tiêu đề; Danh mục (Select); Thương hiệu + Model 2 cột; "Thông số" 15 bold + lưới 2 cột từ `SPEC_FIELDS` (giữ nguyên trường hiện có); Tình trạng (Select) + Độ mới (%) 2 cột; Giá (VNĐ) (focus) + `PriceSuggestion` (420×122 ai-soft viền 1 ai `--radius-lg`: `sparkles` + "Giá gợi ý từ AI" 14 600 ai, Button ai sm "Áp dụng" phải; giá 24 bold + "khoảng 15,0 – 16,8 triệu" 13 muted; ghi chú 12 muted; cảnh báo `WARNINGS` của PriceHint giữ dạng dòng 12); Khu vực (`map-pin`) + Phụ kiện 2 cột; Mô tả; "Ai có thể xem bài này?" 15 bold + `RadioCard` Công khai (`globe`, "Mọi người, kể cả khách") / Bạn bè (`users`, "Chỉ người theo dõi chéo với bạn") — bài trong nhóm: ẩn (luôn công khai); Button primary block `send` "Đăng"/"Lưu".
  `PostPreview`: thẻ surface `--radius-lg` `--shadow-card`: ảnh 772×430 surface-2 (ảnh bìa đầu tiên), "Xem trước" 13 muted, tiêu đề 22 bold, giá 22 bold price, badge "Đang bán" + quyền xem, meta 13 muted; "Thông số" 16 bold + KeyValueList (Tình trạng, Cấu hình, Màn hình); đường kẻ; hàng người bán (avatar 40 + tên + "★ … · khu vực") + Button primary sm "Nhắn tin" (không bấm được trong preview).
  Trạng thái `flow04_s2_state1.png` (UploadTile lỗi nét đứt danger + dòng lỗi; tiêu đề/giá lỗi; nút mờ), `flow04_s2_state2.png` (Alert ai "Chưa thể gợi ý giá").
- OCR (`flow04_s1.png`) — **ẩn** (`FEATURES.ocr=false`, `TODO(backend)`): Modal 820, tiêu đề có icon `scan` tròn ai; mô tả; trái ảnh 320×380 nền media-bg; phải "Thông số nhận diện được" + hàng 428×40 surface-subtle `--radius-md` (nhãn muted / giá trị 600 / `StatusBadge ai` "AI"); footer "Chọn ảnh khác" secondary `image`, "Huỷ", "Điền vào biểu mẫu" ai `sparkles`. Trạng thái `flow04_s1_state1.png`.
- Bài của tôi (`flow04_s3.png`): `NavPageLayout`; tiêu đề 24 + Button primary `plus` "Đăng bán" phải; Tabs Đang bán (n) · Đã bán (n) · Đã ẩn (n) (status `AVAILABLE|SOLD|HIDDEN`; giữ cả `REMOVED` — hiển thị trong tab "Đã ẩn" với badge danger "Đã bị ẩn", `flow04_s3_state2.png`); `ListingRow` 880×119: thumbnail 120×90, tiêu đề 16 bold, giá 16 bold price, meta 13 muted "Đăng 2 giờ trước · 12 bình luận" (lượt xem ⚠️ ẩn), badge trạng thái + quyền xem (neutral: Công khai/Bạn bè/Nhóm); phải: "Đánh dấu đã bán" secondary sm `check`, "Sửa" secondary sm `pencil`, IconButton 36 ••• → PopoverMenu 280: Sửa bài đăng `pencil`; Chế độ hiển thị `globe` + dòng phụ "Đang: Công khai › đổi sang Bạn bè"; Ẩn bài `eye-off` (hoặc "Hiện bài" khi đang ẩn — `TODO(design)`); Đánh dấu đã bán `check` (→ `MarkSoldDialog` chọn người mua); Xoá bài `trash` danger → ConfirmDialog (`flow04_s3_state1.png`). Empty `flow04_s3_state3.png`.

Tham chiếu:
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow04_s1.png`, `C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow04_s2.png`, `C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow04_s3.png`,
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow04_states_sheet.png` (từng thẻ `flow04_s1_state1.png`, `flow04_s2_state1.png`, `flow04_s2_state2.png`, `flow04_s3_state1.png`, `flow04_s3_state2.png`, `flow04_s3_state3.png` cùng thư mục).

Chấp nhận
- Tạo bài, sửa bài, đăng vào nhóm (`?groupId`), gợi ý giá AI + "Áp dụng", đổi quyền xem, ẩn/hiện, đánh dấu đã bán (chọn người mua), xoá — chạy như trước; validate hiển thị theo trạng thái thiết kế.
- `PostPreview` cập nhật theo form theo thời gian thực.
- Không có nút OCR khi `FEATURES.ocr === false`.

---

## WP12 — Luồng 05: Chợ + Trợ lý AI

**Sửa:** `src/pages/Search.jsx`, `src/pages/AiAssistant.jsx`, `src/components/AiProductCard.jsx`, `src/ai.css` (chuyển sang token; xoá ở WP17).
**Tạo:** `src/components/market/FilterPanel.jsx`, `src/components/ai/AiBanner.jsx`, `src/components/ai/ChatBubble.jsx` (hoặc dùng `MessageBubble` của WP13 nếu đã có — phối hợp: tạo `src/components/social/MessageBubble.jsx` ở gói nào đến trước).

Màn & số đo
- Chợ (`flow05_s1.png`): `SidebarLayout` 340: "Chợ" 24 bold; SearchInput 308×40; NavItem "Duyệt tất cả" (`shopping-bag`, active) · "Từ người tôi theo dõi" (`users`, ⚠️ ẩn) · "Tạo bài niêm yết" (`plus` → `/posts/new`); đường kẻ; "Bộ lọc" 18 bold + ghost "Xoá lọc"; Khu vực (Select — hiện là ô text tự do: dùng `TextField` cùng kích thước, `TODO(design)`), Danh mục (Select), Thương hiệu + Model (Select 148 ×2), Giá từ/đến (TextField 148 ×2), Tình trạng (Chip: đủ 5 giá trị `CONDITIONS`), Sắp xếp (Select). Nội dung (x=364): "Kết quả cho “q”" 24 bold + "128 bài đăng" 13 muted phải (`totalItems`); `AiBanner` 891×62 (viền 1 ai `--radius-xl`, icon tròn 36 ai, tiêu đề 14 bold, phụ 12 muted, Button ai sm "Hỏi AI" → `/assistant?q=`); lưới `ProductCard` 4 cột 204×190 khe 16; `Pager` dưới.
  Trạng thái `flow05_s1_state1.png` (EmptyState `search` + "Xoá bộ lọc" secondary + "Hỏi AI" ai), `flow05_s1_state2.png` (lỗi giá: viền danger 2 ô + dòng 13 danger, không gọi API).
- Trợ lý AI (`flow05_s2.png`): trái 300 surface ("Lịch sử hỏi đáp" 18 bold; mục cao 38 `--radius-md` `message-square` + chữ 14; chọn: nền ai-soft, chữ 600, icon ai; ••• xoá hội thoại — giữ tính năng); phải nền bg: header 69 (icon tròn 40 ai + "Trợ lý AI {BRAND.name}" 16 bold + "Tư vấn dựa trên bài đăng công khai đang bán" 12 muted; Button secondary sm `plus` "Cuộc trò chuyện mới"); vùng chat padding 24: bong bóng người dùng nền primary chữ trắng 14 `--radius-bubble` (góc dưới-phải `--radius-bubble-tail`? — đo: bong bóng người dùng r18 đều 4 góc → dùng r18), bong bóng AI 620 rộng nền surface viền 1 border r18, avatar tròn 32 ai `sparkles` bên trái; trong bong bóng AI: văn bản 14, "Nguồn tham khảo" 12 600 muted, thẻ nguồn 299×77 viền border `--radius-lg` (thumbnail 56 surface-2, tên 14 600, giá 14 bold price, "#P1024 · Đồng Đa" 12 muted, `chevron-right`) cuộn ngang; giữ phần bằng chứng/ràng buộc hiện có (`ResultCard`, `Turn`) bằng `KeyValueList`/`StatusBadge`; chip gợi ý (Chip, cao 33) dưới bong bóng; ô nhập: pill 939×57 surface viền border + nút gửi tròn 40 ai `send`.
  Trạng thái `flow05_s2_state1.png` (⚠️ không áp dụng — khách bị chuyển tới đăng nhập như hiện tại; giữ component Alert ai cho lỗi 429 rate-limit, `TODO(backend)`), `flow05_s2_state2.png` (Alert danger + "Thử lại" secondary `refresh`).

Tham chiếu:
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow05_s1.png`, `C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow05_s2.png`,
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow05_states_sheet.png` (từng thẻ `flow05_s1_state1.png`, `flow05_s1_state2.png`, `flow05_s2_state1.png`, `flow05_s2_state2.png` cùng thư mục).

Chấp nhận
- Mọi tham số tìm kiếm cũ (q, danh mục, thương hiệu, model, giá, tình trạng nhiều lựa chọn, khu vực, sắp xếp, trang) vẫn đồng bộ với URL.
- Chat AI stream, lịch sử, xoá hội thoại, chọn hội thoại cũ vẫn chạy.

---

## WP13 — Luồng 06: Nhắn tin

**Sửa:** `src/pages/Messages.jsx`, `src/social.css` (phần chat → chuyển sang component CSS).
**Tạo:** `src/components/social/ConversationItem.jsx`, `MessageBubble.jsx`, `PostContextCard.jsx`, `ChatInfoPanel.jsx`, `TypingBubble.jsx` (+ CSS).

Màn & số đo (`flow06_s1.png`, `flow06_s2.png`) — 3 cột cao hết vùng dưới header:
- Trái 360 surface: "Đoạn chat" 24 bold + IconButton 36 ••• (⚠️ không có hành động — ẩn nếu rỗng); SearchInput 344×38 (⚠️ tìm hội thoại: lọc phía client trên trang đã tải, `TODO(backend)`); Chip "Tất cả" / "Chưa đọc" (lọc client theo `unreadCount`); `ConversationItem` 344×76 `--radius-lg` (active nền primary-soft): avatar 56 + presence, tên 14 600, xem trước 13 muted "Bạn: … · 1 phút" (chưa đọc: chữ text 600 + chấm 10 primary phải); giữ "đang gõ…".
- Giữa 620 nền bg: header 60 surface viền dưới (avatar 40, tên 15 bold, "Đang hoạt động" 12 primary / presenceText; IconButton 36 `search` ⚠️ ẩn, ••• → menu: Báo cáo, Chặn); `PostContextCard` 579×74 surface viền border `--radius-lg` (thumbnail 48 r8, "Đang hỏi về" 11 muted, tiêu đề 14 bold, giá 13 bold price, Button secondary sm "Xem bài"); nhãn ngày giờ 12 600 muted giữa; `MessageBubble` (padding 10 14, chữ 14; mình: nền primary chữ trắng, căn phải, góc dưới-phải r4; người kia: avatar 24 + nền surface-2, góc dưới-trái r4; khoảng cách 10; ảnh 220×160 r16), "Đã xem" 11 muted dưới tin cuối của mình; tin tự huỷ: giữ `Countdown` (12 muted kèm `clock` `xs`); `TypingBubble` (bong bóng surface-2 chứa `more-horizontal`).
  Ô soạn (cao 60, viền trên): IconButton 36 `image` (gửi ảnh), IconButton 36 `clock` (menu TTL — `PopoverMenu` các lựa chọn `TTL_OPTIONS`, đang chọn có `check`), ô pill 450×40 surface-2 (placeholder "Aa" / "Aa · tự huỷ sau 24 giờ"), nút gửi tròn 36 primary `send`.
- Phải 300 surface: avatar 128 giữa, tên 18 bold, "★ 4.8 · 23 đánh giá" 13 muted; đường kẻ; mục hành động (icon tròn 36 surface-2 + chữ 14 600): `user` Xem trang cá nhân; `clock` "Tin nhắn tự huỷ: {Tắt|24 giờ}" (mở cùng menu TTL); `image` File phương tiện (⚠️ ẩn); đường kẻ; `ban` Chặn (danger) → ConfirmDialog chặn (WP10); `flag` Báo cáo (danger) → ReportDialog USER.
- Trạng thái: `flow06_s1_state1.png` (ô nhập khoá khi `BLOCKED_RELATIONSHIP`), `flow06_s1_state2.png` (khách bấm Nhắn tin → LoginRequiredDialog biến thể Alert info `lock`), `flow06_s2_state1.png` (`connected === false` → Alert warning `refresh` "Đang kết nối lại…" trên ô soạn), `flow06_s2_state2.png` (> 2000 ký tự: viền danger, bộ đếm "2.148 / 2.000 ký tự" 12 600 danger, nút gửi mờ — hiện `maxLength=2000` chặn gõ; đổi sang cho gõ và báo lỗi theo thiết kế).

Tham chiếu:
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow06_s1.png`, `C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow06_s2.png`,
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow06_states_sheet.png` (từng thẻ `flow06_s1_state1.png`, `flow06_s1_state2.png`, `flow06_s2_state1.png`, `flow06_s2_state2.png` cùng thư mục),
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\components_part4.png` (Messaging).

Chấp nhận
- Gửi/nhận realtime, đang gõ, đã đọc, tin tự huỷ + đếm ngược, gửi ảnh, mở hội thoại từ bài (`postId`), báo cáo tin — chạy như trước.
- `/messages` (chưa chọn hội thoại) hiển thị EmptyState `message-square` ở cột giữa (`TODO(design)`).

---

## WP14 — Luồng 07: Nhóm

**Sửa:** `src/pages/Groups.jsx` (Groups, JoinedGroupsFeed, DiscoverGroups, CreateGroup, GroupDetail, GroupPosts, Members, Requests, Settings).
**Tạo:** `src/components/group/GroupHeader.jsx/.css`, `CreateGroupModal.jsx`, `MemberRow.jsx`, `GroupSettingsPanels.jsx`.

Màn & số đo
- Nhóm (`flow07_s1.png`): `SidebarLayout` 340: "Nhóm" 24 bold, SearchInput 308×40, NavItem "Bảng tin của bạn" (`home`) / "Khám phá" (`layout-grid`, active), Button soft block sm `plus` "Tạo nhóm mới" (308×36), đường kẻ, "Nhóm bạn đã tham gia" 16 bold + ghost "Xem tất cả", mục nhóm (GroupAvatar 44 r10 + tên 14 600 + phụ 12 muted: vai trò "Bạn là quản trị viên"/"Thành viên"; "Hoạt động …" ⚠️ ẩn). Nội dung: "Khám phá nhóm" 24 bold, "Gợi ý cho bạn" 15 600 muted, lưới `GroupCard` 3 cột 277 khe 17. Tab "Bảng tin của bạn" = `JoinedGroupsFeed` (PostCard).
  Trạng thái `flow07_s1_state1.png` (nhóm riêng tư — header rút gọn: GroupAvatar 56 + tên 20 bold + "`lock` Nhóm Riêng tư · 3,1K thành viên" + Alert info `lock` + Button primary block `user-plus` "Gửi yêu cầu tham gia"), `flow07_s1_state2.png` (bị cấm: Alert danger `ban` + nút mờ).
- Tạo nhóm (`flow07_s2.png`): Modal 560: Tên, Mô tả, UploadTile ảnh bìa 512×120 nét đứt (`image` + "Tải ảnh bìa nhóm" 13 600 primary), "Quyền riêng tư" + RadioCard Công khai (`globe`) / Riêng tư (`lock`), hàng "Tự động duyệt thành viên" 14 600 + phụ 12 muted + Toggle phải (✅ `autoApprove` trong `CreateGroup`? — kiểm tra DTO; nếu không có thì gửi qua `PATCH /settings` sau khi tạo), "Huỷ" + "Tạo nhóm". Trạng thái `flow07_s2_state1.png`.
- Chi tiết nhóm (`flow07_s3.png`): khối trắng: bìa 240 surface-2 (icon `users` 40 primary khi không có ảnh), tên 32? (đo 28–32 bold, dùng `--font-size-display-sm`), "`globe` Nhóm Công khai · 12,4K thành viên" 14 muted, dải avatar 28 chồng −6 (5 thành viên đầu); phải: Button secondary `chevron-down` "Đã tham gia" (menu: Rời nhóm) / primary "Tham gia nhóm"/"Đã gửi yêu cầu · Huỷ"; Button primary `plus` "Đăng bài trong nhóm"; quản lý: `StatusBadge ai` "Bạn là Chủ nhóm|Quản trị viên". Tabs: Thảo luận · Thành viên · Yêu cầu tham gia (n) · Cài đặt (2 tab cuối chỉ cho quản lý). Thảo luận: cột 600 (Composer rút gọn 600×65 "Đăng bán trong nhóm…" + PostCard biến thể nhóm; quản lý: menu ••• có "Gỡ khỏi nhóm") + cột 380 panel "Giới thiệu" (mô tả, `globe` Công khai + phụ, `check` Tự động duyệt + phụ, Button secondary block `log-out` "Rời nhóm").
  Trạng thái `flow07_s3_state1.png` (chủ nhóm rời → ConfirmDialog warning `alert-triangle` "Bạn đang là chủ nhóm" + "Để sau" / "Chuyển quyền" → tab Cài đặt), `flow07_s3_state2.png`.
- Yêu cầu tham gia (`flow07_s4.png`): panel 820 `--shadow-card` `--radius-lg`: "Yêu cầu tham gia · 3" 18 bold + Button soft sm `check` "Duyệt tất cả" (gọi lần lượt); hàng 89: avatar 56, tên 15 bold, "★ 4.9 · Gửi 10 phút trước" 13 muted, lời nhắn (giữ), "Duyệt" primary sm + "Từ chối" secondary sm.
- Thành viên (`flow07_s5.png`): panel 820: "Thành viên · 12.418" 18 bold + SearchInput 240; `MemberRow` 69: avatar 40, tên 15 bold + `StatusBadge` vai trò (Chủ nhóm ai / Quản trị viên success / Thành viên neutral), "Tham gia 09/2025" 12 muted; hành động theo quyền: "Bạn" 13 muted; "↓ Thành viên" secondary sm; "Chuyển quyền chủ nhóm" secondary sm; "↑ Quản trị viên" soft sm; "Xoá" secondary sm; "Cấm" danger sm (→ ConfirmDialog có TextArea lý do). Trạng thái `flow07_s5_state1.png`.
- Cài đặt (`flow07_s6.png`): 3 panel 820: "Thông tin nhóm" (Tên, Mô tả, Button secondary sm `camera` "Đổi ảnh bìa" + primary sm "Lưu"); "Quyền riêng tư & duyệt thành viên" (hàng: "Quyền riêng tư: Công khai" + Button secondary sm `lock` "Chuyển sang riêng tư"; "Tự động duyệt thành viên" + Toggle; "Thành viên bị cấm · n" + Button secondary sm "Quản lý" — ⚠️ không có `GET bans`: giữ form bỏ cấm theo ID hiện tại trong Modal "Quản lý", `TODO(backend)`); panel "Chủ nhóm" viền `--color-danger-border` (Chuyển quyền sở hữu + Button secondary sm "Chuyển quyền" → Modal chọn quản trị viên (dùng danh sách thành viên ADMIN thay ô nhập ID); Giải tán nhóm + Button danger sm `trash`). Trạng thái `flow07_s6_state1.png` (ConfirmDialog `globe` warning), `flow07_s6_state2.png` (ConfirmDialog danger `trash`).

Tham chiếu:
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow07_s1.png`, `C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow07_s2.png`, `C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow07_s3.png`, `C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow07_s4.png`, `C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow07_s5.png`, `C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow07_s6.png`,
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow07_states_sheet.png` (từng thẻ `flow07_s1_state1.png`, `flow07_s1_state2.png`, `flow07_s2_state1.png`, `flow07_s3_state1.png`, `flow07_s3_state2.png`, `flow07_s5_state1.png`, `flow07_s6_state1.png`, `flow07_s6_state2.png` cùng thư mục).

Chấp nhận
- Tạo, tham gia/huỷ yêu cầu, duyệt/từ chối, đổi vai trò, chuyển quyền, xoá/cấm/bỏ cấm, đổi cài đặt, giải tán, rời, đăng bài trong nhóm, gỡ bài — chạy như trước; không còn ô nhập "ID người dùng" lộ ra ngoài (chỉ trong modal "Quản lý" bị cấm cho tới khi có API).

---

## WP15 — Luồng 08: Thông báo (+ Báo cáo của tôi, 404, toast)

**Sửa:** `src/pages/Notifications.jsx`, `src/pages/Me.jsx#MyReports`, `src/App.jsx` (route `*`).
**Tạo:** `src/components/social/NotificationItem.jsx/.css`, `src/components/ui/DataTable.jsx/.css` (dùng lại ở WP16 — gói nào đến trước tạo).

Số đo (`flow08_s1.png`): `CenteredLayout`: thẻ 680 surface `--radius-lg` `--shadow-card` cách header 24, padding 20 12; "Thông báo" 24 bold + ghost "Đánh dấu tất cả đã đọc" 13 600 phải; Chip Tất cả / Chưa đọc (`unreadOnly`); nhóm "Mới" / "Trước đó" 15 bold (chia theo `isRead`? — thiết kế: "Mới" = chưa đọc, `TODO(design)`); `NotificationItem` 656×76 `--radius-lg`: avatar 56 (actor; không có actor → chữ cái của loại, ví dụ "Y" yêu cầu nhóm), câu 14 (`notificationText`), thời gian 12 (chưa đọc: primary 600; đã đọc: muted), chấm 10 primary phải khi chưa đọc, nền primary-soft khi chưa đọc; khoảng 2. Bấm → đánh dấu đã đọc + điều hướng (giữ logic). Empty `flow08_s1_state1.png`.
Báo cáo của tôi: `NavPageLayout` + tiêu đề 24 + `DataTable` (header surface-2 13 600 muted; cột #, Đối tượng, Lý do, Trạng thái `StatusBadge` warning "Chờ xử lý" / success "Đã xử lý" / neutral "Đã bỏ qua", Gửi lúc, Xử lý lúc) + EmptyState `flag`.
404: EmptyState warning `eye-off` "Không tìm thấy trang" + "Về Bảng tin".

Tham chiếu:
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow08_s1.png`, `C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow08_s1_state1.png`, `C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\components_part4.png`, `C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow09_s2.png` (DataTable).

Chấp nhận: đánh dấu đã đọc từng cái/tất cả, lọc chưa đọc, cuộn vô hạn, badge header giảm đúng.

---

## WP16 — Luồng 09: Admin

**Sửa:** `src/pages/Admin.jsx` (Stats, Reports, ReportDetail, Users, UserDetail, GroupLock, Catalog, Audit).
**Tạo:** `src/components/admin/StatCard.jsx`, `BarChart.jsx` (CSS thuần, không thư viện), `ReportDetailPanel.jsx`, `LockUserModal.jsx`, `AdminPricing.jsx` + `AdminKnowledgeBase.jsx` (chỉ render khi `FEATURES.pricingAdmin` / `FEATURES.knowledgeBase`).

Màn & số đo (khung `AdminShell`, nội dung x=284, rộng 972, tiêu đề trang 28? — đo 26–28 bold → `--font-size-display-sm`):
- Tổng quan (`flow09_s1.png`): hàng phải Button secondary sm `chevron-down` "7 ngày qua" (chọn khoảng `from/to`); 4 `StatCard` 230×149 panel `--radius-2xl` (icon vuông 36 r10 primary-soft, nhãn 14 muted, số 28 bold, delta 12 600 primary — tính từ `series`, ẩn nếu không tính được); "Sử dụng AI 7 ngày qua" panel 596×248 `--radius-lg` (tiêu đề 16 bold, chú giải chấm 10 ai "Lượt hỏi chatbot" / primary "Lượt gợi ý giá" 13 muted, cột rộng 16 bo trên `--radius-sm`, cặp cột cách 4, nhãn T2…CN 12 muted) từ `series.chatbotQueries`/`priceSuggestions`; "Báo cáo mới" 360×219 (tiêu đề 16 bold + ghost "Xem tất cả"; hàng: tiêu đề 14 600, "Lừa đảo · 10 phút" 12 muted, StatusBadge warning/success).
  (Giữ) biểu đồ người dùng & bài mới hiện có → panel thứ 2 cùng kiểu (`TODO(design)`).
- Báo cáo vi phạm (`flow09_s2.png`): Tabs Chờ xử lý (n) · Đã xử lý · Đã bỏ qua; Button secondary sm `filter` "Lọc theo loại" → PopoverMenu loại đối tượng; `DataTable` 596 (cột Đối tượng [icon `tag`/`message-circle`/`user`/`users` + loại 14 600], Nội dung · Lý do, Thời gian, Trạng thái badge; hàng chọn nền primary-soft); `ReportDetailPanel` 360 surface `--radius-lg`: "Chi tiết báo cáo" 18 bold + IconButton 36 `x`; xem trước đối tượng 328×68 surface-subtle r10 (thumbnail 48 + tiêu đề + phụ + Button secondary sm "Xem"); KeyValueList (Lý do, Người báo cáo); trích mô tả 14; ảnh 100×76 r10; đường kẻ; "Hành động" 15 bold + Radio list theo `ReportTargetType` (mục chọn nền primary-soft r8; "Khoá tài khoản người bán" chữ danger) + "Khoá đến" khi chọn LOCK_USER (giữ); "Ghi chú nội bộ" TextArea 63; Button primary block `check` "Xác nhận xử lý" (+ "Bỏ qua" = reject, theo radio "Bỏ qua"). Trạng thái `flow09_s2_state1.png` (409 → Alert warning `refresh` + Button secondary block "Tải lại danh sách").
- Người dùng (`flow09_s3.png`): tiêu đề + "12.480 tài khoản" 13 muted; SearchInput "Email hoặc tên" + Chip trạng thái (Tất cả / ACTIVE / LOCKED / PENDING_VERIFY) + (giữ) lọc vai trò; `DataTable` (Người dùng: avatar 32 + tên 14 600 + email 12 muted; vai trò badge; trạng thái badge; Bài; Báo cáo (giữ); Ngày tham gia; hành động: "Khoá" secondary sm `lock` / "Mở khoá" soft sm; admin: "—"). **Bảng phía sau modal bị che trong tile — xem DESIGN_INVENTORY mục 10, dựng theo `DataTable` chung, `TODO(design)`.** `LockUserModal` 480: tiêu đề có icon tròn 36 danger-soft `lock`; Lý do (TextArea 70); "Khoá đến" (date) + "Hoặc" Select "Vô thời hạn"; Alert warning; "Huỷ" + "Khoá tài khoản" danger `lock`. Trạng thái `flow09_s3_state1.png`. (Giữ) `UserDetail` mở bằng click hàng → Modal 640 với KeyValueList + lịch sử khoá.
- Danh mục & model (`flow09_s4.png`): Tabs Danh mục · Thương hiệu · Model; `DataTable` 686 (Model, Thương hiệu, Danh mục, Năm ra mắt, Số bài ⚠️ ẩn cột, hành động "Sửa" secondary sm `pencil` + "Ẩn" secondary sm `eye-off` / "Hiện" + "Xoá" secondary sm `trash`); panel phải 270 "Thêm model" (TextField, Select ×2, Năm, Button primary block `plus` "Thêm mới"); Thương hiệu có upload logo (giữ). Trạng thái `flow09_s4_state1.png` (lỗi xoá do đang dùng → ConfirmDialog warning "Không thể xoá …" + "Huỷ" + "Ẩn model").
- Dữ liệu định giá (`flow09_s5.png`) và Knowledge Base (`flow09_s6.png`): **dựng UI tĩnh sau cờ**, mặc định không có mục sidebar. Riêng thẻ "Vector bài đăng · Đồng bộ lại" (Button ai sm `refresh`) gọi được `POST /admin/ai/reindex` → đặt vào trang Tổng quan hoặc giữ trong KB khi bật cờ (`TODO(design)` Q2). Trạng thái `flow09_s5_state1.png`, `flow09_s5_state2.png`, `flow09_s6_state1.png`.
- (Giữ) "Khoá nhóm" và "Nhật ký thao tác": thêm vào sidebar admin (`users` "Khoá nhóm", `clock` "Nhật ký thao tác"), nội dung = `DataTable` + SearchInput + ConfirmDialog.

Tham chiếu:
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow09_s1.png`, `C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow09_s2.png`, `C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow09_s3.png`, `C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow09_s4.png`, `C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow09_s5.png`, `C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow09_s6.png`,
`C:\Users\Khanh\AppData\Local\Temp\claude\b672a957c691cead\12d0122a-cd18-4fb1-8a46-a20a00a06591\scratchpad\tiles\flow09_states_sheet.png` (từng thẻ `flow09_s2_state1.png`, `flow09_s3_state1.png`, `flow09_s4_state1.png`, `flow09_s5_state1.png`, `flow09_s5_state2.png`, `flow09_s6_state1.png` cùng thư mục).

Chấp nhận
- Thống kê, xử lý/bỏ qua báo cáo (đủ hành động theo loại), khoá/mở khoá người dùng, CRUD danh mục/thương hiệu/model + ẩn/hiện, khoá nhóm, nhật ký — chạy như trước.
- Trang admin không dùng `AppHeader` của người dùng (dùng `AdminHeader`); link "Về trang chủ" đặt trong menu avatar admin (`TODO(design)`).

---

## WP17 — Dọn dẹp và kiểm toàn bộ

**Sửa/xoá:** `src/styles.css`, `src/social.css`, `src/ai.css` (xoá phần không còn class nào dùng; mục tiêu xoá hẳn 3 file), trang dev `/__ui`, biến `--c-*`.

Kiểm
1. `grep -rnE "#[0-9a-fA-F]{3,8}\b|rgba?\(" src --include=*.css --include=*.jsx --include=*.js | grep -v "src/styles/tokens.css"` → rỗng.
2. `grep -rnE "font-size:\s*[0-9]|border-radius:\s*[0-9]|box-shadow:\s*[0-9]" src --include=*.css | grep -v tokens.css` → rỗng (chỉ còn `var(--…)`).
3. Không còn emoji/ký tự làm icon: rà `grep -rnP "[\x{1F300}-\x{1FAFF}\x{2600}-\x{27BF}\x{FF0B}]" src` → rỗng (cho phép `★` U+2605? — có trong dải 2600–27BF: kiểm tay, chỉ cho phép trong chuỗi meta đánh giá).
4. `grep -rn "<svg" src --include=*.jsx` → chỉ trong `components/ui/Icon.jsx` (và `BarChart.jsx` nếu dùng SVG cho cột — ưu tiên div).
5. `grep -rn "TODO(design)\|TODO(backend)" src` → lập danh sách gửi chủ dự án (đối chiếu Q1–Q14 và mục 7 của DESIGN_INVENTORY).
6. `npm run build` sạch; mở lần lượt mọi route (bảng ở DESIGN_INVENTORY mục 5) ở 1280px và so tile.
7. Không có dark theme, không có `transition`/`animation` trong CSS (trừ spinner nếu có — không có trong thiết kế nên không có).

---

## C. Rủi ro và lưu ý cho agent

- **Cỡ chữ là suy ra** (±1px) — ưu tiên token, không "chỉnh mắt" từng màn bằng px lẻ. Nếu chủ dự án gửi text style (DESIGN_INVENTORY mục 10.5), chỉ cần sửa `tokens.css`.
- **CSS cũ có selector phần tử toàn cục** (`button`, `input`, `label`, `table`, `h1`…). WP1 đã hạ độ ưu tiên bằng `:where()`; nếu thấy style lạ trên component mới, kiểm selector cũ trước khi thêm `!important` (cấm `!important`).
- **`useCursorList` cache** danh sách: mọi thay đổi trạng thái bài (tim, lưu, xoá, ẩn) phải cập nhật `items` hoặc gọi `invalidateLists` như code hiện tại để Back không hiện dữ liệu cũ.
- **Overlay chi tiết bài** dựa vào `location.state.background` — không đổi cơ chế routing.
- Backend reaction do agent khác làm song song: nếu API chưa sẵn, WP7 vẫn code theo hợp đồng; lỗi 404/405 → hoàn tác + toast.
- Không đụng `src/assets/icons/*.svg` (đã kiểm hình). Cần icon mới → hỏi chủ dự án; nếu bắt buộc vẽ, theo quy tắc 24×24, stroke 2, round, ghi `TODO(design)` và cập nhật DESIGN_INVENTORY mục 3.
