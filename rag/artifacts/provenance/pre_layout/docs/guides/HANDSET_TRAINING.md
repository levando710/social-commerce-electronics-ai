# Train riêng cho điện thoại trên CPU

Dataset hiện hành: `external_datasets/benchmarks/handsets_only_v2`; 1.002 ứng viên điện thoại tự động, 10.405 user review, 11.403 train, 152 validation và 152 test. Nhãn loại sản phẩm vẫn cần con người kiểm tra; không gọi đây là catalog đã được duyệt thủ công.

## Máy hiện tại

Pipeline chuẩn bị đặc trưng, train, kiểm chứng và tạo runtime:

```powershell
.\rag\scripts\run_handset_research.ps1
```

Lệnh này dùng ảnh có sẵn đã giải mã/kiểm hash, không tải ảnh/encoder mới. MiniLM/CLIP phải có trong cache nếu cần tạo features. Features đã đóng băng thì không cần encoder cho bước train. Chỉ CPU, hai threads, batch 1.024, dim 16, hai layers, 100 epoch, ba seed. Mỗi epoch lưu checkpoint đầy đủ để tiếp tục.

## Chuyển máy chỉ để train

Bundle `.cache/transfer/handsets_multimodal_v1.zip` chứa split phone-only, features đã tính sẵn, 15 selected model của VBPR/BM3/graph text/graph multimodal/GCL và nguồn runner. Không có ảnh gốc, encoder, API key hay `.venv`. Bundle này khác các bundle hỗn hợp cũ; ưu tiên bộ điện thoại cho phạm vi hiện tại.

Giải nén giữ nguyên thư mục `rag`, mở PowerShell tại thư mục giải nén. Tạo môi trường mới bằng Python 3.10 và các phiên bản đã dùng trong thực nghiệm:

```powershell
py -3.10 -m venv rag/.venv
.\rag\.venv\Scripts\python.exe -m pip install numpy==2.2.6
.\rag\.venv\Scripts\python.exe -m pip install torch==2.14.1 --index-url https://download.pytorch.org/whl/cpu
.\rag\scripts\run_handset_training.ps1 -Resume
```

`-Resume` dùng lại các run đã hoàn thành và tái dựng checkpoint để so vector. Muốn train mới, đổi tên run:

```powershell
.\rag\scripts\run_handset_training.ps1 -RunName handset_cpu_new
```

Không đổi source/config/device giữa chừng của một run. Exact resume phụ thuộc cùng phiên bản môi trường và thiết bị. Runner hiện cố định CPU; chưa kiểm tra nhánh điện thoại trên ASUS TUF hoặc CUDA. LightGCN ba seed được lưu riêng tại `handsets_lightgcn_v1`, không thuộc 15 model trong bundle đa phương thức; có thể train lại bằng `train_recsys_portable.py --methods lightgcn` với cùng split phone-only.

## Giới hạn bundle

Gói train không phải gói chatbot đầy đủ. Tạo giao diện còn cần ảnh/encoder và runtime local; không chạy `run_handset_research.ps1` trong bundle train thiếu ảnh/metadata nguồn gốc để yêu cầu tái tạo toàn bộ pipeline. Dùng `run_handset_training.ps1` cho phần train có vector sẵn.

Đánh giá ở đây là dự đoán review tích cực, không phải hội thoại thật hoặc chất lượng câu trả lời RAG. Query head mới chưa được train do chưa có bộ hội thoại điện thoại đủ cohort. Phạm vi và kế hoạch: `RESEARCH_SCOPE.md`, `data_discovery/HANDSET_PLAN_2026_10_29.md` trong dự án gốc.
