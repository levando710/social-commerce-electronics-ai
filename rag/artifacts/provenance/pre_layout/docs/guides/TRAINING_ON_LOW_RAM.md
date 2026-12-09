# Chạy thực nghiệm trên máy RAM thấp và chuyển máy

## Bổ sung 29/10/2026: joint training từ câu hỏi

Đã chạy thêm 9 run CPU (ba biến thể × ba seed × 100 epoch), tổng thời gian trong vòng train khoảng 24,9 phút trên máy hiện tại. Peak working set của process khoảng 360 MiB; số này không bao gồm RAM Windows, IDE, encoder hay ứng dụng khác, không phải cam kết tổng RAM cho mọi máy 8 GB.

Bundle `.cache/transfer/conversational_joint_v1.zip` chứa dữ liệu train, đặc trưng item, vector câu hỏi đã tính sẵn và checkpoint đã chọn. Không cần tải MiniLM/CLIP, ảnh gốc, GPU hoặc khóa Gemini để chạy lại phần train này. Sau khi cài môi trường theo phần dưới, kiểm chứng/reuse run có sẵn bằng:

```powershell
.\rag\scripts\run_conversational_joint.ps1 -Resume
```

Chạy thí nghiệm mới với `train_conversational_joint.py --models <thư_mục_mới> --output <thư_mục_mới>`; không ghi đè hoặc thay cấu hình giữa chừng của run đã đóng băng. Runner hiện dành cho CPU; chưa kiểm thử CUDA của nhánh hội thoại này. Cấu hình nhỏ đã chạy được, nhưng kết quả joint chưa tốt hơn đối chứng; thêm máy mạnh không tự giải quyết vấn đề tổng quát hóa. Chi tiết: [CONVERSATIONAL_JOINT_METHOD.md](docs/CONVERSATIONAL_JOINT_METHOD.md).

## Phạm vi đã sẵn sàng

Tập `external_datasets/benchmarks/connected_phones_v1` có 1.546 user, 4.435 item; train/validation/test là 6.259/1.228/1.229. Catalog gồm điện thoại và phụ kiện. Lịch sử Amazon mới chỉ bổ sung cho user khác; toàn bộ lịch sử và mục tiêu đã giữ riêng của user benchmark được giữ nguyên.

LightGCN chạy được ngay trên CPU, không cần vector ảnh/văn bản. Đã tạo `.cache/connected_features_v1` cho đủ 4.435 item: MiniLM 384 chiều, CLIP 512 chiều, 10.560 nút giá trị thông số, 30 thuộc tính và 7 nhóm. VBPR/BM3/GNN/GCL dùng feature store này, không dùng feature store của split cũ.

Bundle cũ `connected_training_cpu_v1.zip` dành cho LightGCN. Bundle mới `connected_multimodal_v2.zip` có cả đặc trưng đã tính và mô hình đa phương thức; không cần tải encoder hoặc ảnh gốc để train từ các vector có sẵn. Lượt đa phương thức v1 đã bị vô hiệu hóa do lỗi BM3 dùng chung bộ nhớ đặc trưng; không dùng bundle có nhãn INVALIDATED hoặc số liệu v1 làm kết luận.

## Cài trên máy mượn

Giải nén bundle, mở PowerShell ở thư mục chứa `rag`. Dùng Python 3.10 như máy thực nghiệm hiện tại; tạo môi trường mới, không sao chép `.venv` giữa máy:

```powershell
py -3.10 -m venv rag/.venv
.\rag\.venv\Scripts\python.exe -m pip install numpy==2.2.6
.\rag\.venv\Scripts\python.exe -m pip install torch==2.14.1 --index-url https://download.pytorch.org/whl/cpu
.\rag\.venv\Scripts\python.exe -c "import torch,numpy; print(torch.__version__,numpy.__version__,torch.cuda.is_available())"
```

Các phiên bản trên là phiên bản đã cài và chạy trong dự án, không phải khuyến nghị bản mới nhất. Nếu cần dùng GPU, chọn gói CUDA theo [hướng dẫn PyTorch chính thức](https://pytorch.org/get-started/locally/), kiểm tra driver rồi tạo một experiment mới; không đổi device giữa chừng của một run.

## Chạy và tiếp tục sau gián đoạn

Chạy mới bằng cấu hình CPU nhỏ: vector 16 chiều, hai lớp, batch 1.024, hai CPU threads, ba seed, 100 epoch. Đặt RunName mới để không ghi đè kết quả đã có:

```powershell
.\rag\scripts\run_portable_training.ps1 -RunName borrowed_cpu_01
```

Khi đóng cửa sổ hoặc tác vụ dừng, chạy lại cùng cấu hình và tên với `-Resume`:

```powershell
.\rag\scripts\run_portable_training.ps1 -RunName borrowed_cpu_01 -Resume
```

Nếu PowerShell không cho chạy script, dùng trực tiếp Python:

```powershell
.\rag\.venv\Scripts\python.exe -B rag/scripts/train_recsys_portable.py --models rag/recsys_models/borrowed_cpu_01 --output rag/evaluation/results_borrowed_cpu_01 --device cpu
```

Thêm `--resume` vào chính lệnh đó để tiếp tục. Các tham số phải giữ nguyên, kể cả số epoch, batch, seed và device. Không dùng một run cũ để tăng số epoch sau khi đã xem test; thiết kế thí nghiệm mới phải chọn trước, dựa trên validation.

Có thể chủ động chạy hai epoch rồi dừng sạch bằng `-MaxEpochsThisInvocation 2` (hoặc `--max-epochs-this-invocation 2`); lệnh tiếp tục bỏ giới hạn này và thêm Resume.

Mỗi epoch hoàn tất sẽ lưu model hiện tại, optimizer, trạng thái sinh số ngẫu nhiên, lịch sử loss và model tốt nhất theo validation. Ghi file tạm rồi thay thế để giữ checkpoint cũ nếu quá trình ghi bị gián đoạn. Khi mất điện có thể phải chạy lại epoch đang dở; không hứa bảo vệ trước lỗi ổ đĩa/hệ thống file.

Phiên bản runner mới chỉ lưu tham số model; graph/feature buffers bất biến được dựng lại từ đầu vào đã kiểm tra hash. Điều này giảm việc ghi lại đặc trưng lớn ở mỗi epoch. Nếu tự nạp `checkpoint.pt`, dựng model bằng cùng config/features và dùng `restore_model` trong runner; file này không phải một full `state_dict` chứa mọi buffer. NPZ dùng cho inference vẫn có đầy đủ vector user/item.

Checkpoint đã hoàn thành được kiểm tra checksum và dùng lại, không train/test lại. Resume từ checkpoint giữa chừng đã được kiểm tra khớp từng phần tử vector với chạy liên tục cho LightGCN, BM3 và GCL trên cùng môi trường CPU. Chưa kiểm tra CUDA; khác CPU/backend hoặc phần cứng có thể gây khác biệt số học.

## Theo dõi và mang kết quả về

- `rag/recsys_models/<RunName>/<method>/seed_<seed>/progress.json`: epoch, loss và tiến độ.
- Cùng thư mục có `progress.pt` để chạy tiếp; `checkpoint.pt` và `embeddings.npz` là mô hình được chọn khi hoàn tất.
- `rag/evaluation/results_<RunName>/report.md`: báo cáo khi tất cả run hoàn tất.
- `experiment.json`: cấu hình, checksum, thời gian, working-set peak của tiến trình và chỉ số theo từng nhóm user. Peak RSS không phải tổng RAM/commit của cả hệ thống.

Để chuyển một run đang dở hoặc đã xong sang máy khác, đóng tiến trình train rồi đóng gói từ thư mục dự án đầy đủ:

```powershell
.\rag\.venv\Scripts\python.exe -B rag/scripts/verify_recsys_checkpoints.py --models rag/recsys_models/borrowed_cpu_01 --experiment rag/evaluation/results_borrowed_cpu_01/experiment.json
.\rag\.venv\Scripts\python.exe -B rag/scripts/build_training_bundle.py --run borrowed_cpu_01 --output rag/.cache/transfer/borrowed_cpu_01.zip
```

Chạy verifier khi run đã hoàn tất; run đang dở chưa có experiment.json thì đóng gói checkpoint để tiếp tục. Verifier dựng lại model từ đầu vào đóng băng và đối chiếu toàn bộ vector export, không train lại hay xếp hạng test lại. Wrapper đa phương thức tự chạy bước này. Builder không phát hành run đã hoàn tất nếu chưa có kết quả kiểm chứng khớp experiment.

Hoặc sao chép cả thư mục model và thư mục results tương ứng cùng dữ liệu/code đúng phiên bản. `run_plan.json` kiểm tra nguồn, package torch/numpy, split, feature và tham số trước khi cho tiếp tục. Bundle không chứa `.env`, API key, `.venv` hoặc cache LLM; LightGCN không cần API key.

## Chạy đủ baseline đa phương thức

Trong bundle mới có feature store đã kiểm tra. Chạy mới trên máy mượn:

```powershell
.\rag\scripts\run_connected_multimodal.ps1 -RunName borrowed_multimodal_01
.\rag\scripts\run_connected_multimodal.ps1 -RunName borrowed_multimodal_01 -Resume
```

Lệnh thứ hai chỉ dùng khi cần tiếp tục. Cấu hình cố định sáu phương án × ba seed, 100 epoch, CPU. Để kiểm tra lại các run đã hoàn thành trong bundle mà không train lại, dùng `-RunName connected_multimodal_v2 -Resume`.

Đóng tiến trình train trước khi đóng gói, dùng feature store đúng với run:

```powershell
.\rag\.venv\Scripts\python.exe -B rag/scripts/build_training_bundle.py --features rag/.cache/connected_features_v1 --run connected_multimodal_v2 --output rag/.cache/transfer/connected_multimodal_v2.zip
```

Bundle mới bỏ optimizer/RNG progress của run đã hoàn tất; run đang dở vẫn có `progress.pt`. Trọng số được chọn, NPZ, cấu hình, nguồn và báo cáo vẫn được giữ. Không thay code của một run đang dở; restore snapshot hoặc tạo tên experiment mới nếu đổi phiên bản.

BM3 tạo bản sao trước khi biến text/image vectors thành embedding học được. Runner kiểm tra hash của các mảng đầu vào sau mỗi run để bảo đảm các seed/mô hình sau nhận cùng feature store. Lỗi chia sẻ bộ nhớ đã khiến các lượt đa phương thức cũ bị vô hiệu hóa; v2 được chạy lại cùng cấu hình và phải qua kiểm chứng tái tạo checkpoint trước khi đóng gói.

## Giới hạn và thực nghiệm đã chạy

Đã chạy LightGCN CPU 100 epoch × 3 seed trên split mới. Mỗi seed mất khoảng 9,6–11 giây phần train trong phép đo này, peak working set tiến trình khoảng 275 MiB. Đây là tập nhỏ đã ghép metadata, không phải train toàn bộ 2,75 triệu dòng hay chạy CLIP/GNN đa phương thức; không suy rộng thời gian và RAM sang các mô hình khác.

Máy 8 GB nên đóng bớt ứng dụng, cắm điện, đặt máy thoáng và bảo đảm máy không sleep khi cần chạy dài. Script không tự sửa thiết lập điện nguồn. Thu nhỏ batch giảm bộ nhớ các mẫu nhưng mỗi batch vẫn truyền qua toàn đồ thị thưa; nếu đồ thị quá lớn phải giảm quy mô tập con.

LightGCN mới có HR@10 trung bình 10,28%, so với Pop 7,24% trên 1.229 user test; nhóm 36 user có hội thoại vẫn HR@10 = 0 ở cả ba seed. Đây là kết quả baseline theo review, chưa chứng minh chất lượng Co-Guiding hoặc hiệu quả với người dùng thật. Không chọn seed tốt nhất theo test để phục vụ demo.
