# Kiểm tra máy GPU trước khi quyết định train — 07/11/2026

Máy dự kiến RAM16GB/GPU khoảngRTX3050, chưa rõ VRAM. Đây là hướng dẫn chẩn đoán, **chưa phải kế hoạch train chính Amazon Electronics đã sẵn sàng**. Gói `rag/.cache/transfer/gpu_device_check_2026_11_07.zip` chỉ có mã cần thiết, split điện thoại nhỏ và features tính sẵn; không có key, `.env`, `.venv`, encoder hoặc ảnh gốc. Không cần Gemini.

## 1. Xác nhận môi trường

Mở terminal tại thư mục giải nén (bên trong có thư mục `rag`). Chạy:

```powershell
nvidia-smi
python --version
```

Ghi tên card, bộ nhớ GPU, driver, Python; kiểm tra máy cho phép cài package/lưu kết quả. Số16GB RAM hệ thống không phải VRAM. Nếu không có NVIDIA driver hoặc không cài được PyTorch CUDA, không tiếp tục như một job GPU đã sẵn sàng.

Tạo môi trường riêng bằng phiên bản Python tương thích với bản PyTorch CUDA được chọn. Với bản stable hiện tại, nguồn PyTorch yêu cầu Python3.11 trở lên; nên dùng Python3.11/3.12 nếu có. Dữ liệu/features NumPy không cần copy môi trường Python3.10 CPU cũ.

```powershell
python -m venv rag/.venv
.\rag\.venv\Scripts\python.exe -m pip install numpy==2.2.6
```

Sau đó lấy lệnh cài **Windows/Pip/Python/CUDA** phù hợp từ [trình chọn chính thức PyTorch](https://pytorch.org/get-started/locally/), thay `pip` trong lệnh bằng `.\rag\.venv\Scripts\python.exe -m pip`. Không dùng lệnh cài torch với `--index-url .../cpu` của hướng dẫn CPU cũ. Không bảo đảm wheel của một version CPU hiện có luôn tồn tại cho CUDA; dùng môi trường mới có ghi phiên bản đầy đủ.

## 2. Kiểm tra các phép toán thực sự dùng trong mô hình

```powershell
.\rag\.venv\Scripts\python.exe -B rag/scripts/check_training_device.py --device cuda --output gpu_device_check.json
```

Lệnh kiểm tra CUDA, VRAM và một bước forward/backward/Adam cho LightGCN, VBPR, BM3, graph text/MM/GCL. Có sparse graph và contrastive path thực, dùng chế độ deterministic giống runner. Không tạo checkpoint, không thay artefact đã có, không gọi model sinh. Exit0 và `all_passed=true` chỉ nghĩa cấu hình kiểm tra nhỏ chạy được.

Nếu exit1 hoặc `all_passed=false`, giữ `gpu_device_check.json` và lỗi terminal để xử lý. Không coi fallback CPU là GPU hoạt động. Các lỗi kernel/deterministic có thể cần xử lý tương thích trước khi train, không tắt kiểm tra cho đẹp kết quả. Đổi tên output khi chạy lại để giữ lịch sử.

Script đã kiểm tra ở CPU, chưa chạy trên RTX3050 thật. Kết quả không cam kết đủ VRAM cho graph/query joint lớn hơn, không chứng minh resume GPU chính xác hoặc benchmark nhanh hơn CPU.

## 3. Điều kiện bắt đầu train chính

Phải có cùng lúc: split Electronics được duyệt nội bộ, SBERT/CLIP/spec features đúng ID, kiểm tra leakage và ảnh thiếu, run plan/config/seed/validation selection, runner vượt smoke CUDA. Hiện tại chỉ split nhỏ nguồn phụ Electronics tồn tại; feature và suite chính chưa hoàn tất.

Không `--resume` run CPU dưới CUDA hoặc đổi source/hyperparameter rồi gọi đó là cùng thí nghiệm. Run mới phải có tên mới và ghi môi trường riêng. Sao lưu checkpoint/kết quả trước khi trả máy; không bảo đảm quán giữ dữ liệu sau restart.

GPU phục vụ chủ yếu encode dữ liệu lớn và train GNN/GCL/heads; không cần train LLM hoặc CLIP từ đầu để đáp ứng đề cương. Khi đã có runtime/chi phí đo được từ pilot và validation protocol cố định, mới quyết định chạy hết baseline×seed hoặc mở rộng dữ liệu.

Theo [báo cáo rà soát](RESEARCH_AUDIT_2026_11_07.md), ưu tiên hiện tại là chuẩn bị đúng thí nghiệm và chương1–2. Việc thuê máy ngay để chạy lại tập điện thoại cũ chưa xử lý thiếu hụt chính.
