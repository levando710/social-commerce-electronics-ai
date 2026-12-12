# Giải thích thực nghiệm chọn hệ số (bản dễ đọc)

Bản này giải thích các con số trong `THUC_NGHIEM_HE_SO.md` bằng lời thường, để cả nhóm hiểu và trả lời được khi hội đồng hỏi. Số liệu lấy nguyên từ bản đầy đủ.

---

## 1. Thực nghiệm này làm gì?

Web có nhiều "hệ số", tức các con số chỉnh độ mạnh yếu của từng phần khi xếp hạng kết quả. Trước đây nhóm tự đặt các con số này (ví dụ 1 / 0,5 / 1 / 1). Thầy yêu cầu mỗi hệ số phải có bằng chứng.

Nên mình làm như sau:
1. Lấy dữ liệu có sẵn đáp án đúng: câu hỏi nào thì sản phẩm nào là đúng.
2. Thử rất nhiều bộ hệ số khác nhau.
3. Chọn bộ tốt nhất trên một phần dữ liệu (**validation**).
4. Kiểm lại **một lần duy nhất** trên phần dữ liệu khác chưa dùng để chọn (**test**).

Tách validation và test giống ôn bằng đề cương rồi thi bằng đề khác. Nếu chọn rồi chấm luôn trên cùng một bộ thì kết quả đẹp giả, gọi là "học thuộc đề".

Mọi luật chọn được ghi vào file protocol **trước khi chạy**. Như vậy không ai chỉnh luật sau khi đã thấy kết quả.

## 2. Dữ liệu dùng để thử

| Phần | Dữ liệu |
|---|---|
| Tìm kiếm | 3.000 tin tiếng Việt và 8.856 tin tiếng Anh (điện thoại, laptop, tai nghe). Mỗi ngôn ngữ có 300 câu hỏi để chọn (validation) và 780 câu để kiểm (test). |
| Tìm bằng ảnh | 735 câu test tiếng Việt kèm một ảnh của sản phẩm cần tìm. |
| Gợi ý bài | Lịch sử người dùng thật từ Amazon (1.149 người test) và RetailRocket (202 người test). |
| Gợi ý giá | Tin rao Chợ Tốt, chia 70% học, 15% chọn, 15% kiểm. |

Tin tiếng Việt là bản dịch từ dữ liệu Amazon, không phải tin thật của người dùng web. Đây là hạn chế cần nói thẳng nếu bị hỏi.

## 3. Các chỉ số nghĩa là gì?

### NDCG@10: chỉ số chính của tìm kiếm và gợi ý

Mỗi câu hỏi có **một sản phẩm đích** (đáp án). Chỉ số này cho điểm theo vị trí của đích trong 10 kết quả đầu:

| Đích đứng ở | Điểm câu đó |
|---|---:|
| Hạng 1 | 1,00 |
| Hạng 2 | 0,63 |
| Hạng 3 | 0,50 |
| Hạng 5 | 0,39 |
| Hạng 10 | 0,29 |
| Ngoài top 10 | 0 |

NDCG@10 là **điểm trung bình của tất cả câu hỏi**. Đích càng lên cao thì điểm càng gần 1.

**Vì sao điểm trông thấp (khoảng 0,2)?** Mỗi câu chỉ có 1 đích trong 3.000 tin. Rất nhiều tin khác cũng đúng ý người hỏi (cùng loại, cùng màu, cùng tầm giá) nhưng không được tính điểm. Vì vậy chỉ nên **so các bộ hệ số với nhau**, không đọc con số tuyệt đối như "điểm 10".

### Các chỉ số phụ

- **Recall@10 / HR@10:** bao nhiêu phần trăm câu hỏi có đích nằm trong top 10. Ví dụ 0,3462 nghĩa là 34,6% câu có đích trong 10 kết quả đầu.
- **MRR:** gần giống NDCG, nhưng điểm là 1/hạng (hạng 1 được 1, hạng 2 được 0,5, hạng 4 được 0,25…).
- **Tỷ lệ thỏa:** trong top 10, bao nhiêu phần trăm bài đúng yêu cầu của câu hỏi (ví dụ đúng RAM, đúng giá, đúng màu).
- **Độ đa dạng:** top 10 gợi ý có khác nhau không, hay toàn bài na ná.

### APE: sai số của gợi ý giá

APE = |giá đoán − giá thật| / giá thật. Ví dụ laptop APE 12,5% nghĩa là thông thường giá đoán lệch khoảng 12,5% so với giá rao. Để so sánh, nếu chỉ đoán bừa bằng giá giữa của cả loại hàng thì lệch khoảng 49%.

## 4. Làm sao biết "tốt hơn thật" chứ không phải may?

- **Chênh lệch:** điểm bộ mới trừ điểm bộ cũ, trên cùng câu hỏi.
- **CI95 (khoảng tin cậy 95%):** khoảng mà chênh lệch thật gần như chắc chắn nằm trong. Nếu cả khoảng **nằm trên 0** thì bộ mới tốt hơn thật. Nếu khoảng **chứa 0** thì chưa kết luận được.
- **p:** xác suất thấy chênh lệch lớn như vậy chỉ do may rủi. **p < 0,05** được coi là có ý nghĩa.
- **Holm:** kiểm 4 phép cùng lúc thì dễ "trúng may" một phép. Holm nhân p lên để bù cho việc đó, nên khó đạt hơn và kết luận chắc chắn hơn.

## 5. Kết quả chính và ý nghĩa

| Phần | Điểm cũ → mới | Chênh lệch [CI95] | p Holm | Kết luận |
|---|---|---|---:|---|
| Tìm kiếm tiếng Việt | 0,2031 → 0,2272 | +0,024 [+0,012; +0,037] | 0,0004 | **Đổi bộ hệ số tìm kiếm** |
| Tìm bằng ảnh | 0,3129 → 0,3994 | +0,087 [+0,071; +0,102] | 0,00004 | **Tăng trọng số ảnh chụp từ 1 lên 4** |
| Gợi ý Amazon | 0,0161 → 0,0226 | +0,006 [+0,003; +0,010] | 0,0007 | Tốt hơn trên Amazon… |
| Gợi ý RetailRocket | 0,0046 → 0,0031 | −0,001 [−0,004; 0] | 1 | …nhưng không đạt trên RetailRocket, nên **giữ bộ gợi ý cũ** |
| Tìm kiếm tiếng Anh (kiểm phụ) | 0,1319 → 0,1442 | +0,012 [+0,003; +0,022] | — | Bộ mới không chỉ hợp tiếng Việt |

Đọc thành lời:
- **Tìm kiếm:** bộ mới đưa đích lên cao hơn khoảng 12% so với bộ cũ (0,2031 → 0,2272). Số câu có đích trong top 10 tăng từ 32,2% lên 34,6%.
- **Ảnh:** khi người dùng gửi ảnh, tăng trọng số ảnh làm điểm tăng khoảng 28% (0,3129 → 0,3994). Số câu có đích trong top 10 tăng từ 44,2% lên 58,1%. Đây là cải thiện lớn nhất.
- **Gợi ý bài:** protocol yêu cầu bộ mới phải thắng trên **cả hai** tập. Nó thắng Amazon nhưng thua RetailRocket, nên giữ bộ cũ. Giữ bộ cũ ở đây là làm đúng luật đã đặt trước, không phải bỏ dở.
- **Giá:** bỏ "cổng từ chối", tức trước đây web không đưa giá khi tin thiếu thông tin. Nay luôn đưa giá kèm cảnh báo. Lý do: kể cả với tin thiếu thông tin, giá đoán vẫn sát hơn đoán bừa ở cả ba loại hàng (gộp lại 14,0% so với 61,3%).

## 6. Các hệ số web đang dùng và ý nghĩa

### Tìm kiếm (ranking 1.12.0)

Tìm kiếm chạy nhiều "kênh" song song rồi trộn kết quả:

| Kênh | Trọng số | Nghĩa |
|---|---:|---|
| BM25 | 2 | Khớp từ khóa, kiểu tìm kiếm truyền thống. Quan trọng nhất với câu chữ. |
| Văn bản (MiniLM) | 0,25 | Hiểu nghĩa câu, ví dụ "máy chơi game" gần với "laptop gaming". |
| Ảnh theo chữ (CLIP) | 0,25 | Lấy chữ của câu hỏi so với ảnh tin đăng, ví dụ "màu xanh" so với ảnh. |
| Ảnh chụp | 4 | Khi người dùng gửi ảnh, so ảnh đó với ảnh tin đăng. |

Các hệ số khác:
- **k0 = 100:** hằng số khi trộn thứ hạng các kênh (RRF). Số lớn thì các hạng gần nhau được đối xử đều hơn.
- **BM25 k1 = 1,2, b = 0,9:** chỉnh cách BM25 đếm từ lặp lại và phạt tin dài.
- **C1 a = 0,8 / b = 0,2 / c = 3,2:** sau khi trộn, cộng 0,8 nếu tin thỏa yêu cầu, trừ 0,2 nếu chưa rõ, trừ 3,2 nếu vi phạm (ví dụ hỏi RAM 16GB mà tin ghi 8GB). Phạt vi phạm nặng nên tin sai yêu cầu gần như bị đẩy khỏi top.

### Gợi ý bài (giữ nguyên)

- Mỗi bài được biểu diễn bằng nửa vector chữ (MiniLM) và nửa trung bình vector các ảnh (CLIP).
- Hồ sơ người dùng là tổng có trọng số của các bài đã tương tác: **xem 1, thích 2, lưu 3, nhắn tin 4**. Hành động càng thể hiện ý muốn mua thì càng nặng. Tương tác cũ giảm dần: sau 20 lượt mới hơn, sức nặng còn một nửa.
- Bộ 1/2/3/4 là **thiết kế tay**. Thực nghiệm có thử bộ khác (đề cử từ RetailRocket là lưu 1, nhắn tin 4) nhưng không vượt qua phép kiểm, nên giữ bộ cũ.

## 7. Riêng kênh "ảnh theo chữ": vì sao là 0,25 chứ không phải 0?

Protocol chọn **0** cho kênh này. Nhóm quyết định dùng **0,25** vì nếu để 0 thì web mất hẳn phần đa phương thức: màu, vết trầy, kiểu dáng thường chỉ thấy trong ảnh. Đây là **lựa chọn thiết kế** và đã được kiểm thêm ba lần:

1. **Trên dữ liệu gốc:** 0,25 không kém 0 có ý nghĩa (test tiếng Việt 0,2272 → 0,2217, p = 0,12, CI95 chứa 0). Nghĩa là bật kênh ảnh không làm hỏng kết quả.

2. **Xóa hết màu khỏi mọi tin** (giả sử người bán không ghi màu):
   - Có màu trong tin: 9,36/10 bài trong top 10 đúng màu.
   - Xóa màu, kênh ảnh = 0: còn 2,56/10.
   - Xóa màu, kênh ảnh = 0,25: lên 2,78/10 (p < 0,001).
   - Kênh ảnh giúp thật, nhưng ít. Ô màu trong tin vẫn quan trọng hơn nhiều.

3. **Xóa màu theo tỷ lệ thật của Chợ Tốt** (mới làm 12/12/2026):
   - Đếm trên hơn 24.000 tin Chợ Tốt, tỷ lệ tin không ghi màu ở đâu cả: điện thoại 10,7% (form có ô chọn màu), **laptop 73,6%** và tai nghe 27,5% (form không có ô màu).
   - Xóa màu theo đúng các tỷ lệ này rồi chọn lại trên validation trong các mức 0; 0,25; 0,5; 1.
   - Kết quả: 0,5 cao nhất nhưng không hơn 0,25 có ý nghĩa (p = 0,49), nên **giữ 0,25**. Mức 1 thì làm kết quả kém đi rõ (p = 0,005).

**Câu trả lời ngắn khi bị hỏi:** "Protocol chọn 0, nhóm giữ 0,25 vì cần kênh ảnh cho màu và ngoại hình. Đã kiểm cho thấy 0,25 không làm kết quả chung kém đi, giúp tìm đúng màu khi tin không ghi màu, và vẫn là lựa chọn đúng khi mô phỏng tỷ lệ thiếu màu thật của Chợ Tốt."

## 8. Hạn chế nên tự nói trước

- Tin tiếng Việt là bản dịch tổng hợp, chưa phải người dùng thật.
- Mỗi câu hỏi chỉ có một đích, nên điểm tuyệt đối thấp. Chỉ nên so tương đối.
- RetailRocket ít người (202 người test) và không có hành động "thích".
- Không có log tìm kiếm thật, nên chưa kiểm được trọng số lịch sử tìm kiếm trong gợi ý.
- Phép đếm màu trên Chợ Tốt dùng danh sách từ chỉ màu, nên chỉ là ước lượng.

---

Bản đầy đủ có bảng chi tiết và nguồn: `docs/reports/THUC_NGHIEM_HE_SO.md`.
