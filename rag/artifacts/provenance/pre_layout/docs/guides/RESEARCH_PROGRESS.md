# Triển khai bước đầu theo đề cương nghiên cứu

## Hoàn tất đợt thực nghiệm mở rộng — 08/11/2026

Hoàn tất 30 run robustness mới và 18 run joint có nền ngữ nghĩa frozen; tổng **81 checkpoint Electronics riêng biệt kiểm chứng**, max error0. **147/147 tests qua**. GCL giúp ở mức thưa mạnh; joint vẫn chưa vượt frozen text, history prior chọn beta0 theo validation. Giữ kết quả âm và các head ở trạng thái thí nghiệm. Không còn trainer chạy, lease giữ máy thức đã tự nhả.

Gemini pilot có **9/12 output, 8/12 judge hợp lệ**, dừng khi hết quota ngày; là diagnostic cùng provider. Người dùng sẽ chấm khi rảnh, nhãn người vẫn giữ riêng. Client sinh đã điều chỉnh ngân sách và gắn mã nguồn ảnh. Word/PDF **24 trang, 46 công thức OMML, 15 bảng, 4 hình**, có BibTeX, source vector/plotting và gói code/review cục bộ. Đọc [báo cáo mở rộng](data_discovery/EXTENSION_PROGRESS_2026_11_08.md) cùng [validation cuối](data_discovery/ELECTRONICS_EXTENSION_VALIDATION_2026_11_08.json), ưu tiên hơn trạng thái cũ bên dưới.

## Electronics và bản thảo chương 1–2 — 08/11/2026

Đã có split Electronics chính 4.781 item/2.380 user từ archive chính thức, deep text/image features đầy đủ, **18 run RecSys chính + 9 joint + 6 sparse hoàn tất, 33/33 checkpoint tái dựng kiểm chứng**, IR, 8 arm Co-Guiding và pilot VOGUE 60 hội thoại người thật. **130/130 tests qua**. Không dùng GPU hoặc gọi Gemini. Đọc [báo cáo tiến độ mới nhất](data_discovery/ELECTRONICS_PROGRESS_2026_11_08.md) để xem kết quả và giới hạn.

Đã viết [chương 1–2 đúng đề cương](docs/CHUONG_1_2.md), [Word có công thức chỉnh sửa được](docs/CHUONG_1_2.docx), sơ đồ SVG/draw.io và [lệnh tái lập Electronics](docs/ELECTRONICS_REPRODUCTION.md). Bản `THESIS_DRAFT.md` năm chương là lịch sử, không phải bản ưu tiên gửi cô. Kết quả mới chưa xác nhận ảnh/GCL cải thiện RecSys, và Co-Guiding hai chiều chưa vượt một chiều; không bỏ kết quả âm. Chưa có đánh giá generation hợp lệ, nhãn người hoặc dữ liệu tình trạng máy cũ. Những mục ngày cũ bên dưới được giữ để truy vết.

## Rà soát theo chỉ đạo mới của cô — 07/11/2026

**Ưu tiên hiện tại là mô hình và chương 1–2 đúng đề cương, trước hoàn thiện ứng dụng web.** Đã kiểm tra lại 124/124 tests và hash artefact của 60 run được chọn. Archive tương tác lớn hiện có thuộc Amazon2023 Cell Phones and Accessories; Electronics chỉ có tập con nguồn SWAP/UNIBA 4.781 item, 380 user đủ điều kiện, chưa có feature store/deep multimodal suite tương ứng. VOGUE 60 hội thoại người thật đã tải nhưng chưa có evaluation mô hình trên nguồn này.

Bản `THESIS_DRAFT.md` hiện chia 5 chương nên chưa đúng cấu trúc cô yêu cầu; cần đưa phương pháp và thực nghiệm vào chương 2. Chưa có điểm RAG generation hợp lệ; joint trên câu mô phỏng công bố chưa tổng quát tốt; rule phone pilot có câu trùng train/eval nên chưa chứng minh hiệu quả thực tế. Không dùng mức phần trăm cũ hoặc trạng thái “offline xong hết” để nghiệm thu theo yêu cầu mới.

Xem [báo cáo đối chiếu đầy đủ](docs/RESEARCH_AUDIT_2026_11_07.md), [kiểm máy GPU](docs/GPU_TONIGHT_2026_11_07.md) và `evaluation/research_audit_2026_11_07/inventory.json`. Gói chẩn đoán GPU đã kiểm tra hash/giải nén/chạy CPU; chưa test CUDA thật và chưa phải gói train chính Electronics. Các mục dưới là lịch sử, không phải trạng thái nghiệm thu hiện tại.

## Bàn giao offline mở rộng — 29/10/2026

Đã thêm giao diện chấm thủ công có phát hiện xung đột/backup/journal, baseline BM25 + coarse visual tags cho tập điện thoại, đo ba pha CPU với encoder cache, và kho 516 ý kiến train của 181 máy tách khỏi thông số kỹ thuật/lịch sử trình duyệt. Pilot joint điện thoại chạy 9 lượt CPU, tái tạo đủ checkpoint và query ranks; điểm proxy không chứng minh hội thoại thật vì 294/304 câu eval trùng văn bản train. Chưa bật head pilot trong phục vụ, chưa thấy RecSys cải thiện rõ ràng.

Kiểm tra cuối: **124/124 unittest qua**, kiểm tra hash 33 model runs, HTTP thật cho giao diện nhãn/review sản phẩm, nhãn người giữ nguyên, JavaScript hai giao diện qua `node --check`. Không dùng GPU hoặc gọi Gemini trong đợt này. Bằng chứng: `evaluation/results_offline_handoff_v2`, `results_rule_joint_analysis_v1`, `results_handset_latency_v2`.

Bàn giao [bảng đối chiếu yêu cầu](docs/REQUIREMENTS_STATUS.md), [bản thảo luận văn](docs/THESIS_DRAFT.md), [hướng dẫn offline](docs/OFFLINE_WORKFLOW.md). Những phần còn thiếu bằng chứng là nhãn người, hội thoại/nghiên cứu người dùng, chất lượng sinh LLM và cô xác nhận phạm vi điện thoại; không coi mã có sẵn hoặc điểm proxy là đã hoàn thành các yêu cầu này. Các mục bên dưới là lịch sử những đợt trước.

## Hoàn thiện offline — 29/10/2026

Chat mặc định không gọi API; có bản tổng hợp catalog theo mẫu kèm ID nguồn và launcher offline. Đã chạy 72 case template, tách rõ khỏi generation LLM. Có công cụ tổng hợp nhãn relevance/answer với kiểm tra nguồn gốc, giữ metric null khi chưa có người chấm. Thêm sáu run CPU bỏ RAM cấu trúc nghi vấn khỏi feature view, checkpoint đều kiểm chứng; chưa cho thấy cải thiện nên giữ model cũ. Phân tích mô tả cho thấy 119/152 user test chỉ có một item train và nhóm chín mục tiêu ít phổ biến đều chưa trúng top-10. 117 tests qua, không gọi thêm Gemini. Chi tiết: [OFFLINE_PROGRESS_2026_10_29.md](data_discovery/OFFLINE_PROGRESS_2026_10_29.md), [hướng dẫn chạy/chấm nhãn](docs/OFFLINE_WORKFLOW.md).

## Hội thoại và đánh giá RAG điện thoại — 29/10/2026

Đã thêm 72 câu kiểm thử Việt–Anh theo 16 nhóm tiêu chí catalog, tách development/test; 20/20 kiểm tra hội thoại chức năng và 106 tests qua. Test criteria P@10: BM25 0,4281; hybrid 0,5688; rewrite+guard 0,9281, nhưng đây là nhãn đối chiếu metadata tự động, không phải độ đúng do người chấm. Đã chuẩn hóa facts có quote nguồn, trích 205 processor claims và quarantine 118 RAM nghi vấn. Bộ dữ liệu/features/model train cũ giữ nguyên; thay đổi nằm ở phục vụ/audit.

Mẫu generation đã thử sáu lượt API, sinh được 1/3 câu, không chấm thành công do TLS/503; chưa có faithfulness/hallucination metric hợp lệ. Phát hiện nguồn iPhone ghi RAM 128GB và citation số, đã thêm guard metadata/prompt và chuẩn hóa ID; chưa sinh lại sau sửa. Chuẩn bị 137 cặp relevance và các form claim/spec cho người chấm, nhãn vẫn trống. Chi tiết protocol, kết quả và giới hạn: [HANDSET_RAG_EVALUATION.md](docs/HANDSET_RAG_EVALUATION.md).

## Dataset và mô hình điện thoại mới — 29/10/2026

Đã dựng `handsets_only_v2`: 1.002 ứng viên điện thoại tự động, 10.405 user review, 11.403 train và 152/152 validation/test; không dùng graph hỗn hợp cũ làm dataset phone-only. Features mới có 1.002 MiniLM vectors, 927 CLIP ảnh thật và hierarchy 7 nhóm/25 thuộc tính/2.360 giá trị. Đã chạy và tái dựng kiểm chứng 18 run trên split mới, 96 tests qua. BM3 HR@10 0,2544 so với Pop 0,1842; graph+GCL 0,1579 chưa vượt Pop. Chưa có kết quả hội thoại/joint phone-only do thiếu cohort phù hợp; tất cả mục tiêu test RecSys hiện là warm. Giao diện dùng `--handsets`, gói train điện thoại khoảng 44,1 MB. Chi tiết và giới hạn: [HANDSET_PROGRESS_2026_10_29.md](data_discovery/HANDSET_PROGRESS_2026_10_29.md). Các mốc bên dưới là lịch sử.

## Phạm vi chốt lại 29/10/2026

Người thực hiện yêu cầu **trước mắt chỉ xử lý điện thoại**. Đã giới hạn mặc định luồng chat/feed về ứng viên điện thoại; phụ kiện, tablet và laptop ra ngoài phạm vi phục vụ. Phần đa phương thức, hội thoại, cá nhân hóa và Co-Guiding vẫn giữ. Dữ liệu/model/số liệu hỗn hợp cũ là lịch sử, chưa phải kết quả phone-only. Chi tiết, audit và ưu tiên dựng lại benchmark: [RESEARCH_SCOPE.md](RESEARCH_SCOPE.md).

## Cập nhật 29/10/2026: hội thoại, joint training và Co-Guiding trên dữ liệu sạch

Đã hoàn thành 9 run có giám sát bằng câu hỏi mô phỏng đúng user/target, thay cho proxy metadata ở nhánh thử nghiệm mới; tái dựng kiểm chứng cả 9 checkpoint, vector/head sai khác tối đa 0. Kết quả âm được giữ: RecSys HR@10 đối chứng 0,0822, joint CE 0,0610, joint CE+JS 0,0602; query HR@10 test đều 0. Query train của joint gần 100% nhưng validation/test không tốt, thể hiện vấn đề tổng quát hóa. Chưa bật query head mới mặc định.

Đã chạy Co-Guiding với model v2 seed 42 trên cùng 72 câu hỏi/36 user. RAG→feed giúp HR@10 theo mục tiêu câu hỏi từ 0 lên 0,1667 khi bật guard; Rec→RAG chưa cải thiện truy hồi. Kết quả v2 là phân tích thăm dò sau khi sửa lỗi parser từ v1 trên cùng tập test; không coi là tập test mới. Đây chưa phải bằng chứng về hội thoại người thật, chất lượng câu trả lời hoặc gợi ý dài hạn.

Ứng dụng `chat_app.py --connected` dùng catalog mới 4.435 item, ảnh và model có kiểm tra hash; giữ profile trình duyệt riêng với user offline. Bổ sung phân biệt hãng sản xuất/thiết bị tương thích, pin có dấu phân cách hàng nghìn/khoảng, và tham chiếu điện thoại đang sở hữu. Đã qua 86/86 tests, gồm HTTP chat/ảnh/lưu tương tác/hội thoại và resume train đúng trạng thái. Xem [báo cáo đợt này](data_discovery/CONVERSATIONAL_PROGRESS_2026_10_29.md), [phương pháp](docs/CONVERSATIONAL_JOINT_METHOD.md). Các mục bên dưới là lịch sử của những đợt trước.

## Cập nhật đa phương thức — 28/10/2026

**RecSys v2 đã được kiểm chứng:** đã sửa lỗi BM3 làm đổi đặc trưng dùng chung trong RAM, chạy lại cùng cấu hình và kiểm tra toàn bộ 18 checkpoint từ đầu vào đóng băng. V1 và các so sánh RecSys cũ chịu ảnh hưởng được đánh dấu không hợp lệ; giữ riêng để truy vết. Vector trên đĩa và IR không bị ảnh hưởng.

Đã tạo vector metadata và CLIP thật cho **4.435/4.435 item**, bổ sung hierarchy **7 nhóm → 30 thuộc tính → 10.560 giá trị**. Đã chạy đủ **18 run hợp lệ v2** của LightGCN/VBPR/BM3/graph text/graph multimodal/GCL trên cùng split, cùng ba seed; thêm IR BM25/tags/dense text/CLIP/hybrid và phân tích bootstrap theo user. Đã qua **72/72 tests**.

Kết quả cần giữ rõ: hybrid có Recall@10 0,2083 so với BM25 0,1389 trên 72 câu hỏi mô phỏng, nhưng CI NDCG chênh lệch chứa 0. Graph có ảnh HR@10 0,1044 so với text-only 0,0955; thêm GCL còn 0,0822. LightGCN đạt 0,1028, NDCG nhỉnh hơn graph ảnh; chưa khẳng định vượt trội tổng thể. Riêng 36 user hội thoại, các mô hình gợi ý đều HR@10 = 0. Không khẳng định đã chứng minh Co-Guiding hoặc lợi ích GCL.

Đã có sơ đồ SVG/draw.io mới, tài liệu công thức đánh số, tổng quan nguồn đến 2026 và bundle đa phương thức **v2** khoảng 106,2 MB. Chi tiết/giao thức/giới hạn: [MULTIMODAL_PROGRESS_2026_10_28.md](data_discovery/MULTIMODAL_PROGRESS_2026_10_28.md). Các mốc dưới đây được giữ làm lịch sử triển khai.

## Cập nhật mới nhất — 28/10/2026

Đã ghép lịch sử 5-core vào catalog có metadata, giữ nguyên user/context/goal benchmark: **1.546 user, 4.435 item; train/validation/test 6.259/1.228/1.229**. Đã chạy LightGCN CPU 100 epoch × 3 seed: HR@10 mean 0,1028 so với Pop 0,0724. Riêng nhóm hội thoại vẫn HR@10 = 0; chưa coi đây là cải thiện Co-Guiding.

Đã có runner lưu/tiếp tục trạng thái đầy đủ, gói chuyển máy 27,7 MB và lịch sử xem/thích/lưu của người dùng ứng dụng trên SQLite. Hồ sơ trình duyệt dùng baseline nội dung không train, không gán vào user Amazon. Đã qua 58/58 tests và HTTP smoke trên corpus thật.

Chi tiết kết quả, giới hạn và đối chiếu đề cương: [IMPLEMENTATION_PROGRESS_2026_10_28.md](data_discovery/IMPLEMENTATION_PROGRESS_2026_10_28.md). Hướng dẫn: [chạy CPU/chuyển máy](TRAINING_ON_LOW_RAM.md), [hồ sơ người dùng](ONLINE_PREFERENCES.md). Đặc trưng đa phương thức và train GCL trên split mới còn phải làm; phần dưới lưu các mốc trước đó.

## Cập nhật mới nhất — 27/10/2026

Đã chuẩn bị hai benchmark có câu hỏi mô phỏng gắn đúng lịch sử và mục tiêu: 353 user/706 câu hỏi điện thoại–phụ kiện và 380 user/760 câu hỏi Electronics. Đã tách mục tiêu khỏi đầu vào agent, chia cohort theo user gốc, giữ lịch sử trước mục tiêu và chạy BM25, hồ sơ TF-IDF, kết hợp hai điểm với trọng số chọn bằng validation. Đã qua 48/48 tests.

Đã tải và kiểm tra schema 2.752.785 dòng Amazon 5-core (380.999 user, 111.480 item) để chuẩn bị mở rộng đồ thị; **chưa huấn luyện trên tập lớn này**. Bộ hội thoại mô phỏng gần như toàn cold-item và đồ thị vẫn rất thưa, nên không thay thế được dữ liệu huấn luyện đồ thị lớn hơn.

Chi tiết giao thức, kết quả, tài nguyên máy và lệnh tái lập: [BENCHMARK_PROGRESS_2026_10_27.md](data_discovery/BENCHMARK_PROGRESS_2026_10_27.md). Phần bên dưới giữ lại báo cáo đợt đầu; số liệu và mốc thời gian trong đó không đại diện toàn bộ tiến độ mới nhất.

Ngày cập nhật: 26/10/2026. Phạm vi đợt này: neural retrieval và chuẩn bị dữ liệu RecSys.

## 1. Đã triển khai

- `scripts/build_dense_index.py`: embedding văn bản đa ngôn ngữ bằng Sentence Transformers và embedding ảnh bằng CLIP ViT-B/32; không gọi Gemini.
- Văn bản chia đoạn 80 từ, chồng lấn 16 từ, bỏ dòng visual tags thủ công. Lấy cosine lớn nhất trong các đoạn/ảnh của từng sản phẩm.
- `scripts/dense_search.py`: tìm kiếm cosine chính xác bằng NumPy; ghép thứ hạng bằng weighted Reciprocal Rank Fusion. BM25 và text có trọng số 1, CLIP có trọng số 0,5; hằng số RRF bằng 60. Các tham số này là cấu hình ban đầu, chưa được tối ưu trên test.
- `scripts/evaluate_retrieval.py --dense-index ...`: thêm `dense_text`, `dense_clip`, `sparse_dense_text`, `sparse_dense_clip`, `intent_sparse_dense_clip`. Các nhánh fusion dùng cùng 80 ứng viên/kênh và BM25 text-only để so sánh thêm/bớt ảnh không bị lẫn visual tags Pillow.
- CLI/chat hỗ trợ lựa chọn phương án retrieval. Phương án cũ vẫn là mặc định; chỉ bật dense khi có chỉ mục phù hợp.
- `scripts/prepare_recsys.py`: gộp review trùng, giữ đánh giá mới nhất rồi lọc rating >= 4; băm user ID; chia tập theo thứ tự thời gian từng người; xuất cạnh đồ thị chỉ từ train; chạy baseline Pop.
- Chỉ mục có fingerprint corpus và phiên bản mô hình/thư viện. Split có checksum nguồn và đầu ra; không ghi đè split đã đóng băng.

Đợt tiếp theo đã bổ sung LightGCN, VBPR, BM3, đồ thị dị thể đa phương thức và GCL; chạy 18 lượt huấn luyện với 3 seed. Chi tiết ở [RECSYS_MODELS.md](RECSYS_MODELS.md). Đã có API gợi ý độc lập, chưa có Co-Guiding giữa hai nhánh.

Đợt tiếp theo đã triển khai Co-Guiding lúc suy luận, trạng thái hội thoại, fact constraints, joint-ranking proxy và evaluator câu trả lời. Chi tiết, các kết quả âm và giới hạn ở [CO_GUIDING.md](CO_GUIDING.md).

Chưa hoàn thành: giám sát hội thoại–user–item thật cho joint learning, nghiên cứu trên dữ liệu đủ lớn, đánh giá bằng nhãn người, khảo sát SOTA và quyển hoàn chỉnh. Đồ thị hiện chưa có quan hệ xã hội và cây phân cấp specs đầy đủ.

## 2. Cài môi trường và tạo embedding

Đã chạy trên toàn corpus: **6.805 vector đoạn văn bản (384 chiều)** cho 1.136 sản phẩm và **1.043 vector ảnh CLIP (512 chiều)** cho 1.043 sản phẩm có ảnh. Không có ảnh lỗi trong lượt tạo chỉ mục này. Trọng số pretrained đã tải về và revision được cố định theo commit trong cache.

Chạy từ `D:\DATN`:

```powershell
.\rag\.venv\Scripts\python.exe -m pip install torch --index-url https://download.pytorch.org/whl/cpu
.\rag\.venv\Scripts\python.exe -m pip install -r rag\requirements-dense.txt
.\rag\.venv\Scripts\python.exe -B rag\scripts\build_dense_index.py --allow-download
```

Lần đầu cần mạng để tải trọng số pretrained. Cache lưu trong `rag/.cache/huggingface/`; không commit cache. Không huấn luyện lại các mô hình pretrained.

`rag/requirements-dense-lock.txt` ghi phiên bản thư viện của môi trường Windows/Python 3.10 đã dùng. Với môi trường mới, cài CPU torch trước, sau đó cài lock file.

Mặc định chỉ lấy ảnh sản phẩm đầu tiên của mỗi document. Chỉ mục lưu chunk vectors và CLIP image vectors riêng; không cộng trực tiếp vector của hai không gian biểu diễn khác nhau. Quy mô corpus hiện tại phù hợp với cosine exact search; chưa cần dịch vụ vector DB.

```powershell
.\rag\scripts\run_dense_evaluation.ps1
.\rag\.venv\Scripts\python.exe -B rag\scripts\query_rag.py "samsung galaxy unlocked good battery" --method multimodal --top-k 3
.\rag\.venv\Scripts\python.exe -B rag\scripts\chat_app.py --method multimodal --port 7860
```

Các phương án CLI/chat: `legacy`, `dense-text`, `dense-clip`, `sparse-dense`, `multimodal`, `intent-multimodal`.

Kết quả đánh giá dense lưu riêng tại `evaluation/results_dense/`; kết quả baseline cũ ở `evaluation/results/`.

### Kết quả thực nghiệm đã chạy trên 50 truy vấn

| Phương án | Precision@5 | NDCG@5 | MRR@5 |
|---|---:|---:|---:|
| BM25 text-only | 0,724 | 0,739 | 0,839 |
| Hybrid theo quy tắc hiện có | 0,864 | 0,869 | 0,920 |
| Dense text MiniLM | 0,564 | 0,570 | 0,665 |
| Dense CLIP | 0,492 | 0,509 | 0,641 |
| BM25 + dense text | 0,704 | 0,701 | 0,771 |
| BM25 + dense text + CLIP | 0,736 | 0,731 | 0,796 |
| Query rewriting + BM25 + dense text + CLIP | 0,688 | 0,702 | 0,814 |

Trong cấu hình RRF hiện tại, thêm CLIP làm P@5 tăng **3,2 điểm phần trăm** so với sparse+dense text (70,4% → 73,6%). Tuy nhiên cấu hình mới **chưa vượt hybrid theo quy tắc** (86,4%). Query rewriting giảm P@5 trong lượt này dù MRR@5 tăng; cần phân tích lỗi trước khi cải tiến. Không thay đổi trọng số để tối ưu trên chính bộ 50 truy vấn test này.

Baseline cũ vẫn là mặc định của ứng dụng. Chưa kết luận mô hình đề xuất tốt hơn baseline hoặc ảnh luôn giúp retrieval.

## 3. Dữ liệu RecSys và kết quả đã chạy

```powershell
.\rag\.venv\Scripts\python.exe -B rag\scripts\prepare_recsys.py
```

Chạy lần tiếp theo với một thư mục `--output` mới nếu thay nguồn hoặc cấu hình, để giữ split đã đóng băng.

| Nội dung | Kết quả |
|---|---:|
| Review nguồn | 2.255 |
| Tương tác tích cực sau gộp trùng | 1.563 |
| Người dùng có tương tác tích cực | 1.500 |
| Người có ít nhất 2 sản phẩm tích cực | 58 |
| Train / validation / test | 1.500 / 5 / 58 |
| 2-core: người / sản phẩm / tương tác | 4 / 4 / 8 |
| Pop HR@10, toàn bộ 58 người test | 0,0517 |
| Pop NDCG@10, toàn bộ 58 người test | 0,0201 |

Đầu ra: `recsys_ready/train.jsonl`, `validation.jsonl`, `test.jsonl`, `train_graph_edges.jsonl`, `id_maps.json`, `manifest.json`, `popularity_metrics.json`, `recsys_data_report.md`.

Pop chỉ đếm tương tác train. Khi đánh giá test, loại sản phẩm đã thấy ở train và validation; xếp hạng toàn bộ catalog, không lấy mẫu negative. Các item chưa có tương tác train vẫn được giữ trong mẫu số và báo cáo riêng. Timestamp bằng nhau không được dùng để tạo holdout có thứ tự thời gian giả.

Tập hiện tại quá thưa: chỉ 58 người test và 5 người validation. Kết quả Pop là baseline kỹ thuật ban đầu, chưa đủ cho kết luận về hiệu quả cá nhân hóa. Cần thu thập tập tương tác theo lịch sử người dùng có nhiều sản phẩm hơn; dữ liệu review không được gọi là click/follow hoặc giao dịch xác thực.

Đây là split thời gian theo từng người, không phải một mốc cắt thời gian toàn cục. Corpus RAG có tổng hợp review; không được dùng nguyên các review tương lai/holdout làm đặc trưng người dùng hoặc item trong đánh giá GNN sau này mà không kiểm soát rò rỉ.

## 4. Giới hạn diễn giải thực nghiệm RAG

- CLIP gốc có text encoder thiên về tiếng Anh; chưa có thí nghiệm xác nhận visual alignment cho truy vấn tiếng Việt. Query rewriting là một cấu hình riêng; không xem đó là CLIP đa ngôn ngữ.
- Nhãn relevance hiện là tiêu chí tự động của bộ 50 truy vấn. File nhãn thủ công vẫn chưa điền. Không diễn giải các chỉ số này thành tỷ lệ đúng do con người đánh giá.
- Chỉ số retrieval không đo faithfulness, tính chính xác của thông số hoặc hallucination của Gemini.
- Độ trễ là wall-clock retrieval sau khi nạp mô hình, xóa cache query giữa các phương án; không bao gồm generation. Chưa phải benchmark phục vụ nhiều người đồng thời.
- Ảnh catalog không phải nhãn xác nhận tình trạng của một máy cũ cụ thể.

## 5. Kiểm thử

```powershell
.\rag\.venv\Scripts\python.exe -B -m unittest discover -s rag\tests -v
```

Kiểm tra các tính chất quan trọng: fusion theo thứ hạng; không tăng điểm do một sản phẩm có nhiều chunk; phát hiện corpus thay đổi; thứ tự gộp review và lọc rating; split không trùng cặp user-item; xử lý timestamp bằng nhau; Pop chỉ fit train; báo cáo cold-item và 2-core.

Đã chạy qua 17/17 unit tests. Chạy lại bộ 50 truy vấn cho thấy metric trung bình của cả 5 baseline cũ khớp hoàn toàn với kết quả đã lưu. API legacy đã được kiểm tra bằng HTTP với truy vấn thực và đầu vào lỗi.

Đã kiểm tra cả 5 phương án neural bằng trọng số thật với `HF_HUB_OFFLINE=1` và API chat ở chế độ multimodal, tắt gọi Gemini trong kiểm thử. Mỗi phương án trả sản phẩm duy nhất kèm evidence; việc nạp mô hình và query hoạt động từ cache local.

## 6. Tài liệu mô hình chính thức

- [Multilingual MiniLM model card](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2).
- [CLIP ViT-B/32 model card và cách encode ảnh/text](https://huggingface.co/sentence-transformers/clip-ViT-B-32).
- [Sentence Transformers pretrained models](https://www.sbert.net/docs/sentence_transformer/pretrained_models.html).
