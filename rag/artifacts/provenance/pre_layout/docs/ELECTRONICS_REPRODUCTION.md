# Tái lập thí nghiệm Electronics — 08/11/2026

Chạy từ thư mục `D:\DATN`. Các lệnh dưới dùng CPU, không gọi Gemini. Giữ kết quả hiện có làm bằng chứng; không chạy hai tiến trình ghi cùng thư mục. Khi đổi nguồn/config, dùng tên split, cache và run mới thay vì ghi đè.

## 1. Môi trường và nguồn

Python 3.10.11; môi trường đã đo dùng `rag/.venv/Scripts/python.exe`, torch 2.14.1+cpu và numpy 2.2.6. Cài mới theo [hướng dẫn offline](OFFLINE_WORKFLOW.md), `requirements-dense-lock.txt` và `requirements-training.txt`; kiểm tra phiên bản thực tế. Không chuyển nguyên `.venv` giữa máy. Không resume CPU sang CUDA như cùng một run.

Encoder phải có sẵn trong cache ở đúng revision và được ghi tại `rag/rag_ready/dense_index/manifest.json`:

- `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`: `e8f8c211226b894fcb81acc59f3b34ba3efd5f42`.
- `sentence-transformers/clip-ViT-B-32`: `327ab6726d33c0e22f920c83f2ff9e4bd38ca37f`.

Launcher bật chế độ encoder offline, nên máy mới phải tải cache/manifest trước. Download archive và ảnh catalog vẫn cần mạng. Trên workspace hiện tại, dữ liệu và encoder đã sẵn sàng; không cần tải lại.

Chỉ khi chưa có nguồn SWAP/VOGUE và split nền Electronics:

```powershell
rag/.venv/Scripts/python.exe -B rag/scripts/fetch_dataset_candidates.py --all-vogue-images --sim-revision 0a6b4d65370916b9e70b4590eb39c897376e0d83 --vogue-revision 68edb8e1ac43f3718844e00a0f40f4f10173b24b
rag/.venv/Scripts/python.exe -B rag/scripts/prepare_sim_benchmark.py --domain Electronics --output rag/external_datasets/benchmarks/electronics_v1
```

## 2. Chuỗi chính

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File rag/scripts/run_electronics_research.ps1 -Stage Prepare
powershell -NoProfile -ExecutionPolicy Bypass -File rag/scripts/run_electronics_research.ps1 -Stage Features
powershell -NoProfile -ExecutionPolicy Bypass -File rag/scripts/run_electronics_research.ps1 -Stage Train
powershell -NoProfile -ExecutionPolicy Bypass -File rag/scripts/run_electronics_research.ps1 -Stage Retrieval
powershell -NoProfile -ExecutionPolicy Bypass -File rag/scripts/run_electronics_research.ps1 -Stage Coupling
powershell -NoProfile -ExecutionPolicy Bypass -File rag/scripts/run_electronics_research.ps1 -Stage Joint
```

Prepare tải archive Electronics chính thức, bảo vệ toàn bộ user hội thoại khỏi tương tác bổ sung, rồi tạo split v2. v1 là bản trung gian; v2 chỉ sửa mô tả category bị kế thừa từ helper cũ. Byte dữ liệu train/validation/test/catalog/query không đổi. Features tải ảnh, encode theo pha và gắn feature vào đúng split sau khi kiểm tra ID/metadata. Train gồm 18 run: 6 phương pháp × 3 seed, 100 epoch, dim 16, batch 1024. Joint có 9 run riêng; không nhầm với 4 mode phản hồi lúc suy luận.

Các stage Train/Joint có thể resume theo contract khi tiến trình trước đã dừng. Launcher không phải khóa chống chạy đồng thời. Chỉ coi kết quả hoàn tất khi có `experiment.json` và kiểm chứng checkpoint tương ứng.

## 3. Missing-feedback và kiểm chứng

Chỉ tạo split/cache thưa khi các thư mục đầu ra chưa tồn tại:

```powershell
rag/.venv/Scripts/python.exe -B rag/scripts/prepare_sparse_electronics.py
rag/.venv/Scripts/python.exe -B rag/scripts/rebind_catalog_features.py --source-split rag/external_datasets/benchmarks/connected_electronics_v2 --source-features rag/.cache/electronics_features_v1 --target-split rag/external_datasets/benchmarks/electronics_sparse50_v1 --output rag/.cache/electronics_sparse50_features_v1
& ./rag/scripts/run_portable_training.ps1 -Split rag/external_datasets/benchmarks/electronics_sparse50_v1 -Features rag/.cache/electronics_sparse50_features_v1 -RunName electronics_sparse50_v1 -Methods @('graph_multimodal', 'graph_multimodal_gcl') -Seeds @(42, 43, 44) -Epochs 100 -Dim 16 -BatchSize 1024 -Device cpu
rag/.venv/Scripts/python.exe -B rag/scripts/verify_recsys_checkpoints.py --split rag/external_datasets/benchmarks/electronics_sparse50_v1 --features rag/.cache/electronics_sparse50_features_v1 --models rag/recsys_models/electronics_sparse50_v1 --experiment rag/evaluation/results_electronics_sparse50_v1/experiment.json
```

Lệnh train dùng mảng PowerShell thật; không đổi thành chuỗi dấu phẩy khi gọi qua `powershell -File`. Nếu resume run đang dở sau khi tiến trình trước dừng, thêm `-Resume` và giữ nguyên config.

Mask train cố định seed 20261108, giữ `ceil(0.5 × số cạnh/user)`, ít nhất một cạnh. Thực tế giữ 5.813/10.080 cạnh, tức 57,67%, do làm tròn lên theo user. Không sửa validation/test và không thêm nhiễu xã hội giả để gọi là dữ liệu thật.

Sau khi toàn bộ run tương ứng hoàn tất, chỉ tạo mỗi analysis một lần:

```powershell
rag/.venv/Scripts/python.exe -B rag/scripts/analyze_connected_results.py --recsys rag/evaluation/results_electronics_multimodal_v1/experiment.json --ir rag/evaluation/results_electronics_ir_v1/experiment.json --output rag/evaluation/results_electronics_analysis_v1
rag/.venv/Scripts/python.exe -B rag/scripts/analyze_electronics_sparsity.py
rag/.venv/Scripts/python.exe -B rag/scripts/audit_electronics_joint.py
```

## 4. Pilot người thật ngoài miền và xuất báo cáo

```powershell
rag/.venv/Scripts/python.exe -B rag/scripts/evaluate_vogue_retrieval.py --phase text
rag/.venv/Scripts/python.exe -B rag/scripts/evaluate_vogue_retrieval.py --phase clip
rag/.venv/Scripts/python.exe -B rag/scripts/evaluate_vogue_retrieval.py --phase evaluate
rag/.venv/Scripts/python.exe -B rag/scripts/update_chapter_results.py
rag/.venv/Scripts/python.exe -B rag/scripts/export_chapters_docx.py
rag/.venv/Scripts/python.exe -B -m unittest discover -s rag/tests
```

VOGUE là pilot truy hồi không train, 60 hội thoại/36 item; không phải đánh giá agent tương tác nhiều lượt hoặc held-out user study. Không dùng điểm này chọn lại trọng số rồi báo như test chưa từng thấy.

Export Word cần `python-docx`, `lxml`, `latex2mathml==3.81.1` và Office `MML2OMML.XSL` trên máy, hoặc truyền `--math-xsl` tới bản được phép dùng. Workspace dùng thư viện toán cài riêng tại `rag/.cache/report_tools`; không thay dependency môi trường train. Công thức là OMML chỉnh sửa được. Cần kiểm tra bố cục trong Word theo mẫu trường trước khi gửi cô.

Không cần GPU để tái lập cấu hình nhỏ này. Thời gian tải/train phụ thuộc mạng và CPU; thời gian đo trên máy phát triển có job đồng thời nên không dùng làm benchmark tốc độ giữa các mô hình.

## 5. Đợt mở rộng theo ủy quyền tiếp tục

Kế hoạch ở `data_discovery/ELECTRONICS_EXTENSION_PLAN_2026_11_08.md`; không thay source/config khi tiến trình còn đang chạy. Giữ các output v1 của đợt 33 run để đối chiếu. Kiểm tra tiến trình trước khi chạy các lệnh resume:

```powershell
rag/.venv/Scripts/python.exe -B rag/scripts/run_electronics_robustness.py
rag/.venv/Scripts/python.exe -B rag/scripts/train_anchored_joint.py --resume
```

Trên máy chưa từng chạy anchored, bỏ `--resume` ở lần đầu. Robustness gồm 36 run (6 run cũ tái sử dụng), anchored gồm 18 run train/validation. `selection.json` chỉ có khi đủ grid; evaluator chấm test của chín run thuộc alpha được validation chọn:

```powershell
rag/.venv/Scripts/python.exe -B rag/scripts/analyze_electronics_robustness.py
rag/.venv/Scripts/python.exe -B rag/scripts/evaluate_anchored_joint.py
rag/.venv/Scripts/python.exe -B rag/scripts/evaluate_history_guidance.py
```

History guidance là đối chứng inference dùng mean text vector của **train history**, không train lại encoder. Beta 0/0,1/0,3 chọn bằng validation, ghi selection manifest trước test. Không gộp phần này với joint loss hoặc diễn giải nó như tiểu sử người đang truy cập web.

Chỉ đo latency sau khi hai job train đã dừng, từng pha một để không nạp hai encoder cùng lúc:

```powershell
rag/.venv/Scripts/python.exe -B rag/scripts/benchmark_electronics_latency.py --phase search
rag/.venv/Scripts/python.exe -B rag/scripts/benchmark_electronics_latency.py --phase text
rag/.venv/Scripts/python.exe -B rag/scripts/benchmark_electronics_latency.py --phase clip
rag/.venv/Scripts/python.exe -B rag/scripts/benchmark_electronics_latency.py --phase anchored
```

Đây là microbenchmark theo pha; query encoding và loading tách riêng, không cộng p95 hoặc gọi là SLA/end-to-end web. Cần dữ liệu/cache/selection của các bước trước.

Công cụ báo cáo cài vào thư mục tách biệt với môi trường train đang chạy:

```powershell
rag/.venv/Scripts/python.exe -m pip install --target rag/.cache/report_tools --only-binary=:all: -r rag/requirements-report-tools.txt
rag/.venv/Scripts/python.exe -B rag/scripts/generate_extension_figures.py
rag/.venv/Scripts/python.exe -B rag/scripts/update_chapter_results.py
rag/.venv/Scripts/python.exe -B rag/scripts/renumber_chapter_equations.py
rag/.venv/Scripts/python.exe -B rag/scripts/export_chapters_docx.py
cscript.exe //nologo rag/scripts/export_chapters_preview.vbs
```

Word late binding tạo PDF preview bằng Office cài sẵn, khắc phục lỗi PIA của cách gọi COM PowerShell trước đó mà không sửa đăng ký Office. Không thay Word bằng PDF làm bản nguồn: DOCX còn công thức OMML, SVG/draw.io/BibTeX là file chỉnh sửa gốc.

Pilot Gemini đã thực hiện ở `results_rag_generation_pilot_v1`, kế hoạch riêng `RAG_GENERATION_PLAN_2026_11_08.md`. Đợt này đã dừng và khóa trạng thái khi quota lỗi; kết quả lỗi/thiếu được giữ nguyên. Khi có người chấm file CSV gốc:

```powershell
rag/.venv/Scripts/python.exe -B rag/scripts/audit_generation_human.py
```

Công cụ không tạo quality score khi nhãn người còn trống; không tự coi nhận định của AI là nhãn người. Gói review mã/báo cáo cục bộ chỉ tạo sau khi đủ các analysis:

```powershell
rag/.venv/Scripts/python.exe -B rag/scripts/build_electronics_review_bundle.py
```

Gói dùng allowlist, quét key, giữ input/output hash, không gồm venv, bulk dataset, checkpoint weights, file secret hoặc nhãn người. Chưa có bước upload, publish hoặc gửi cô tự động. Nó phục vụ review mã/báo cáo; cần tải nguồn/encoder riêng khi tái lập train trên máy sạch.
