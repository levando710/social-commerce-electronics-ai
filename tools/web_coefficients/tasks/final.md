# Bước cuối: quyết định, sửa cấu hình, viết báo cáo hệ số

Bạn làm trong repo D:\DATN. Trả lời và viết báo cáo bằng tiếng Việt đơn giản, câu ngắn.

## Đầu vào (chỉ đọc, không sửa)
- Protocol đã chốt: `config/experiments/web_coefficients_v1.json`. Không sửa file này.
- Kết quả:
  - `rag/artifacts/evaluation/web_coefficients_v1/search/`: tuning.json, test.json, equivalence.json, summary.md.
  - `rag/artifacts/evaluation/web_coefficients_v1/recommend/`: tuning.json, test.json, equivalence.json, summary.md.
  - `rag/artifacts/evaluation/web_coefficients_v1/price/`: results.json, summary.md.
  - Dữ liệu RetailRocket: `rag/data/external/retailrocket` và log trong `tools/web_coefficients/logs/retailrocket.final.txt`.
- Nghiên cứu cũ để dẫn chứng:
  - `rag/artifacts/evaluation/retrieval_study_v1/`.
  - `group_study_v1` (tìm trong `rag/artifacts/evaluation/`).
- Mã web: `webapp/ai-service/` (`config/ranking.json`, `search/ranking.py`, `search/retrieval.py`, `recommend/`, `listing/price.py`) và `webapp/docs/AI_INTEGRATION.md`.

## Việc cần làm

1. **Tính Holm chung cho 4 phép so sánh.** Bốn phép là: tìm kiếm tiếng Việt, ảnh tiếng Việt, gợi ý Amazon, gợi ý RetailRocket. Dùng p thô trong các test.json; nếu `recommend/run.py --refresh-holm` đã ghi Holm thì đối chiếu lại. Ghi bảng p thô, p Holm và CI95.

2. **Áp quy tắc `adoption.rule` của protocol cho từng phần.**
   - Tìm kiếm: gồm bộ BM25, trộn kênh và C1. Phép test tiếng Anh dùng làm phép canh: kết quả tiếng Anh không được giảm có ý nghĩa.
   - Trọng số kênh ảnh chụp.
   - Bộ gợi ý: xét như một phần. Bộ gộp phải đạt trên cả hai tập thì mới đổi. Nếu không đạt trên RetailRocket thì giữ toàn bộ bộ hiện tại. Ghi rõ lý do này. Ghi thêm, như một nhận xét không làm thay đổi quyết định, rằng trên Amazon bộ mới tốt hơn có ý nghĩa.
   - Cổng gợi ý giá: theo mục `price_gate` của protocol. Nguyên tắc là chỉ từ chối ở chỗ mô hình không tốt hơn cách đoán bằng trung vị của loại hàng. Validation và test nằm trong price/summary.md. Nếu protocol dẫn tới bỏ cổng hoặc đổi cổng, sửa `listing/price.py` cho khớp, cập nhật hoặc thêm test, và giữ hai hằng FEW_SIMILAR và ROUGH_ERROR chỉ để báo cáo.

3. **Chỉ sửa web cho phần nào đạt.**
   - Tăng version trong `webapp/ai-service/config/ranking.json` (hiện là 1.10.0) và ghi ghi chú nguồn.
   - BM25 k1 và b đang hard-code trong `search/retrieval.py` (`BM25_SATURATION`, `BM25_LENGTH_NORMALIZATION`). Nếu bộ tìm kiếm đạt, đổi chúng theo giá trị đã chọn, hoặc đưa vào ranking.json nếu việc đó gọn và an toàn.
   - Kiểm tra: trọng số bằng 0 phải không làm hỏng chuẩn hóa `top=sum(weights)/(k0+1)`. Kênh có trọng số 0 thì vẫn được bỏ qua đúng cách.
   - Cập nhật comment trong code và `webapp/docs/AI_INTEGRATION.md` (khoảng dòng 119–127, đoạn đang nói trọng số kênh chưa được kiểm chứng) theo kết quả mới.
   - Chạy toàn bộ test của ai-service. Python env: thử `.venvs/notebook/Scripts/python.exe -m pytest` trong `webapp/ai-service`; nếu thiếu gói thì tìm venv phù hợp trong `.venvs/` hoặc trong ai-service. Test hỏng do thay đổi của mình thì sửa test cho đúng giá trị mới, không xóa test.

4. **Viết `docs/reports/THUC_NGHIEM_HE_SO.md`.** Người đọc là giảng viên hướng dẫn. Câu hỏi của giảng viên là: các hệ số như 1/0.5/1/1, 60+rank, +0.2 −0.1 −0.8 có bằng chứng thực nghiệm hay nghiên cứu nào không.
   - Liệt kê mọi hệ số web đang dùng, gồm cả hệ số trong ranking.json, hằng trong code, encoder và cổng giá. Với mỗi hệ số ghi:
     - giá trị cũ;
     - giá trị mới;
     - nguồn: thực nghiệm lần này / nghiên cứu cũ trong repo / tài liệu khoa học / lựa chọn thiết kế / không kiểm được và lý do.
   - Tài liệu khoa học chỉ dẫn khi chắc chắn, ví dụ:
     - Cormack, Clarke & Büttcher 2009 cho RRF với k=60;
     - Robertson & Zaragoza 2009 cho khoảng k1 1.2–2.0 và b 0.75 của BM25;
     - Carbonell & Goldstein 1998 cho MMR.
     Không bịa nguồn.
   - Có các mục:
     - dữ liệu và cách làm;
     - lưới đã thử;
     - kết quả validation;
     - kết quả test kèm CI95, p, Holm;
     - quyết định;
     - những gì đã sửa trong web;
     - hạn chế.
   - Phần hạn chế phải nêu:
     - dữ liệu tiếng Việt là bản dịch tổng hợp, và 3 tin do Claude dịch tay vì Codex lệch số (`tools/web_coefficients/search/manual_listings.json`);
     - giá giữ theo đơn vị gốc;
     - mẫu RetailRocket nhỏ (202 người dùng test);
     - search_weight và search_limit không có dữ liệu;
     - ảnh người mua được mô phỏng bằng ảnh phụ của sản phẩm.
   - Mọi con số phải lấy từ file kết quả. Không làm tròn sai, không bịa.

## Cấm
- Không sửa protocol hoặc các artifact đã chốt của `retrieval_study_v1` và `group_study_v1`.
- Không commit, không push.
- Không thêm dòng Co-Authored-By.
- Không điền nhãn `human_*`.
- Không bịa số.

## Kết thúc
In ra bản tóm tắt ngắn bằng tiếng Việt, gồm:
- quyết định cho từng phần;
- danh sách file đã sửa;
- kết quả chạy test.
