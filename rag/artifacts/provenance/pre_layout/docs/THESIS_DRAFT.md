# Hệ thống hội thoại gợi ý điện thoại kết hợp truy hồi đa phương thức và học trên đồ thị

**Bản thảo nghiên cứu có thể chỉnh sửa — 29/10/2026.** Chưa điền thông tin trường, tác giả, người hướng dẫn hoặc kết quả đánh giá con người. Phạm vi điện thoại do sinh viên lựa chọn trong quá trình triển khai, cần người hướng dẫn xác nhận so với đề cương gốc. Các bảng dưới dẫn đến artefact hiện có; không trình bày kết quả chưa thực hiện như đã hoàn thành.

## Chương 1. Bài toán và phạm vi nghiên cứu

### 1.1. Động cơ

Người tìm điện thoại thường diễn đạt nhu cầu qua nhiều lượt: chọn hãng, bổ sung dung lượng, thay đổi yêu cầu hoặc nhắc lại sản phẩm vừa xem. Hệ thống cần kết nối các lượt đó với dữ liệu sản phẩm và lịch sử tương tác. Chỉ tìm từ khóa dễ bỏ sót cách diễn đạt khác; chỉ so độ gần vector có thể xếp cao sản phẩm vi phạm thông số. Câu trả lời có nguồn vẫn có thể lặp lại dữ liệu sai từ catalog. Vì vậy, đồ án kiểm tra riêng truy hồi, gợi ý và trả lời có căn cứ.

### 1.2. Đầu vào và đầu ra

Đầu vào gồm câu hỏi hiện tại q_t, hội thoại trước đó H_t, lịch sử tương tác quan sát được I_u, catalog C có văn bản/ảnh/thông số. Đầu ra gồm danh sách điện thoại R_t, tập bằng chứng E_t, câu trả lời A_t và các trường chưa xác minh U_t. Lịch sử Amazon phục vụ học/đánh giá ngoại tuyến; không gán lịch sử của một người trên Amazon cho người dùng mới trong ứng dụng.

$$ (R_t,E_t,A_t,U_t)=F(q_t,H_t,I_u,C;\theta). \tag{1} $$

Nhiệm vụ nghiên cứu là đánh giá thành phần đa phương thức, cấu trúc thông số và liên kết truy hồi–gợi ý trên cùng dữ liệu đóng băng. Đồ án không giả định các thành phần mới luôn tốt hơn baseline, không tuyên bố SOTA từ một tập con nhỏ.

### 1.3. Giới hạn dữ liệu

Catalog chứa metadata và ảnh sản phẩm tiêu chuẩn; không đủ kết luận tình trạng máy thực tế, pin chai hoặc hiệu năng game đo bằng FPS. Tương tác review công khai là tín hiệu gián tiếp, khác lịch sử click/mua đầy đủ. Chưa có hội thoại tự nhiên gắn đúng user–item của dự án hay mạng bạn bè thật. Dữ liệu quy tắc chỉ kiểm tra cơ chế, không thay cho thực nghiệm người dùng.

## Chương 2. Cơ sở và khảo sát

### 2.1. Truy hồi đa phương thức

Nhánh từ khóa xử lý các cụm chính xác như hãng, model và dung lượng. Nhánh văn bản dùng encoder đa ngôn ngữ thuộc họ Sentence Transformers để biểu diễn cách diễn đạt. Nhánh CLIP đưa câu hỏi và ảnh catalog vào không gian so sánh. Trong triển khai, ảnh thiếu được mask; không dùng vector thiếu như một quan sát ảnh thật.

Các tài liệu khảo sát, nguồn sơ cấp và giới hạn diễn giải được quản lý tại [RELATED_WORK_2026_10_28.md](RELATED_WORK_2026_10_28.md). Bản khảo sát hiện là cơ sở thiết kế, chưa phải tổng quan có hệ thống toàn bộ công trình và chưa khẳng định đã tái lập các kiến trúc được trích dẫn. Khi hoàn thiện luận văn, cần đối chiếu toàn văn, chuẩn trích dẫn của trường và đóng góp cụ thể của từng bài.

### 2.2. Gợi ý và học trên đồ thị

Baseline phổ biến kiểm tra sức mạnh của mức độ được tương tác. LightGCN biểu diễn quan hệ user–item; VBPR/BM3 đưa tín hiệu đa phương thức vào các mục tiêu khác nhau. Các bản cài đặt của đồ án nằm trong `recsys_models.py`, có thể khác chi tiết huấn luyện nguyên bản. Mô hình đề xuất bổ sung nút nội dung và hierarchy thuộc tính, sau đó đối chiếu text-only, multimodal và GCL trên cùng split.

### 2.3. Khoảng trống được kiểm tra

Ba câu hỏi thực nghiệm: (i) ảnh và hierarchy có cải thiện gợi ý trên dữ liệu thưa không; (ii) fusion, hiểu câu hỏi và kiểm tra thông số thay đổi chất lượng truy hồi thế nào; (iii) liên kết mục tiêu truy hồi với gợi ý có lợi hơn tách rời không. Câu hỏi thứ ba hiện chỉ có thử nghiệm tích hợp trên câu sinh bằng quy tắc; chưa đủ kết luận về hội thoại thật. Các cạnh semantic suy ra không được gọi là quan hệ xã hội quan sát được.

## Chương 3. Phương pháp và hệ thống

### 3.1. Dữ liệu và biểu diễn

`handsets_only_v2` chứa 1.002 ứng viên điện thoại qua bộ lọc bảo thủ tự động, 10.405 user, 11.403 tương tác train, 152 validation và 152 test. Cặp user–item giữa các split không trùng; ID và artefact có hash. Chưa có xác nhận thủ công rằng cả 1.002 sản phẩm đều được phân loại đúng.

Đặc trưng metadata không lấy reviews, ratings hoặc nhãn mục tiêu. Text có 384 chiều, ảnh CLIP có 512 chiều; 927 sản phẩm có ảnh và 75 sản phẩm thiếu ảnh. Hierarchy chứa 2.360 giá trị thuộc 25 thuộc tính, 7 nhóm. Encoder được pin revision trong manifest; các head gợi ý học trên CPU, không fine-tune backbone encoder trong thí nghiệm chính.

### 3.2. Truy hồi và ràng buộc

Planner giữ yêu cầu tường minh và hỗ trợ tham chiếu hội thoại; phủ định hãng/model xóa ràng buộc cũ tương ứng. Nhu cầu mềm như chơi game là tín hiệu truy hồi, chưa phải chứng nhận hiệu năng. Fusion dùng thứ hạng của BM25, text và CLIP:

$$ s_{RRF}(i,q)=\sum_{m\in\{B,T,V\}}\frac{w_m}{k+r_m(i,q)}. \tag{2} $$

Kiểm tra thông số phân biệt thỏa, vi phạm và chưa rõ. Unknown không tự chuyển thành thỏa. Thông số nghi vấn không được khẳng định trong câu trả lời; giá trị RAM vượt ngưỡng kiểm tra chỉ là cờ nghi vấn, không tự sửa thành thông số thật. `HandsetFactIndex` giữ trích dẫn trường dữ liệu gốc để đối chiếu.

### 3.3. Đồ thị và mục tiêu học

Đồ thị dị thể có user, item và các mức nội dung thuộc tính. Mô hình tối ưu mục tiêu xếp hạng, regularization và GCL; chi tiết cạnh, phép lan truyền và công thức từng thành phần nằm tại [CONNECTED_MULTIMODAL_METHOD.md](CONNECTED_MULTIMODAL_METHOD.md).

$$ \mathcal L_{base}=\mathcal L_{rank}+\lambda_g\mathcal L_{GCL}+\lambda_r\Vert\theta\Vert^2. \tag{3} $$

Thử nghiệm joint thêm chiếu vector câu hỏi vào không gian item, cross-entropy chọn mục tiêu và tùy chọn căn chỉnh phân phối query/user bằng Jensen–Shannon:

$$ \mathcal L_{joint}=\mathcal L_{base}+\lambda_q\mathcal L_{query}+\lambda_a\operatorname{JS}(p_q\Vert p_u). \tag{4} $$

Trong pilot: lambda_q=0,1; lambda_a=0 hoặc 0,02. Biến thể tách gradient vẫn học query projection, nhưng chặn gradient query đi vào item ở mục tiêu truy hồi. Không gọi đó là hệ thống không học. Xem [CONVERSATIONAL_JOINT_METHOD.md](CONVERSATIONAL_JOINT_METHOD.md) và snapshot nguồn của thí nghiệm để đối chiếu công thức với mã.

### 3.4. Co-Guiding và câu trả lời

Khi phục vụ, sở thích định hướng thứ tự bằng chứng; kết quả kiểm tra bằng chứng điều chỉnh danh sách gợi ý. Đây là cơ chế runtime, cần phân biệt với việc cùng học tham số trong joint loss. Phiên dùng hội thoại để hiểu câu hiện tại; SQLite lưu view/like/save để xây lịch sử. Chỉ tìm kiếm một câu không tự biến thành sở thích lâu dài.

Mặc định ứng dụng không gọi API. Câu trả lời offline được dựng từ bằng chứng theo mẫu, có mã nguồn và từ chối khẳng định trường thiếu/nghi vấn. Nhánh Gemini có tích hợp nhưng chỉ bật rõ ràng; các lỗi API trước đây khiến chưa có phép đo chất lượng LLM hợp lệ.

Kho ý kiến riêng có 516 review công khai của 181 điện thoại, kiểm tra khớp user hash–item–timestamp với train, không nhận cặp heldout. Người dùng mở review ngay trên thẻ sản phẩm hoặc tìm từ khóa trong endpoint riêng. Review không thay hard facts, không ghép vào feature train chính và không tự gán thành lịch sử người đang chat. Do nguồn được chọn từ tương tác train dương, không suy tỷ lệ hài lòng chung từ tập này.

### 3.5. Hình tự vẽ

Chèn bản SVG để xuất bản, giữ file draw.io để sửa: [graph phân cấp](handset_figures/hierarchical_multimodal_graph.svg), [RAG hội thoại](handset_figures/handset_conversational_rag.svg). Công thức trong bản thảo là LaTeX gốc, không phải ảnh chụp. Cần chuyển sang equation native của trình soạn thảo khi trường yêu cầu định dạng Word riêng.

## Chương 4. Thiết lập và kết quả

### 4.1. Quy trình đánh giá

Thí nghiệm RecSys chính dùng seeds 42/43/44, 100 epoch, dim16, 2 lớp, batch1024, CPU2 luồng. Chọn checkpoint theo validation NDCG, không theo test. Artifact checkpoint giữ trạng thái optimizer/RNG và tham số; quá trình kiểm tra dựng lại graph/features để so vector xuất ra. Dữ liệu và cấu hình được đóng băng trong manifest/run plan, snapshot mã được giữ cùng kết quả.

HR@10 đo mục tiêu giữ lại có vào top10 hay không; NDCG@10 giảm trọng số theo vị trí. Trong IR, P/R/NDCG/MRR/Coverage được tính từ nhãn metadata và có nhóm unknown riêng. Không so trực tiếp NDCG IR nhiều sản phẩm liên quan với NDCG RecSys một mục tiêu giữ lại.

### 4.2. Kết quả gợi ý chính

| Mô hình | HR@10 | NDCG@10 |
|---|---:|---:|
| Popularity | 0,18421 | 0,09307 |
| LightGCN | 0,11623 | 0,06039 |
| VBPR | 0,23026 | 0,13000 |
| BM3 | 0,25439 | 0,13708 |
| Graph text | 0,11842 | 0,06128 |
| Graph multimodal | 0,12719 | 0,06615 |
| Graph multimodal + GCL | 0,15789 | 0,08328 |

Nguồn: `results_handsets_lightgcn_v1`, `results_handsets_multimodal_v1`, `results_handsets_analysis_v1`. BM3 cao nhất trong cấu hình đã chạy, nhưng không chọn triển khai theo test. GCL tăng so graph multimodal trên tập này, vẫn thấp hơn popularity/BM3. Chỉ 152 user có test; cả 152 mục tiêu đều warm nên chưa có kiểm chứng mục tiêu cold-item. Nhóm 9 mục tiêu ít phổ biến có HR bằng 0 ở tất cả phương pháp: dữ liệu thưa vẫn là điểm yếu.

### 4.3. Kết quả truy hồi

Benchmark có 72 câu theo mẫu VI/EN: 64 câu retrieval và 8 câu cần từ chối; chia dev/test theo nhóm tiêu chí. Nhãn liên quan do bộ quy tắc độc lập đọc metadata, chưa được con người xác nhận. Kết quả test:

| Biến thể | P@10 | NDCG@10 |
|---|---:|---:|
| BM25 | 0,428125 | 0,437530 |
| BM25 + coarse visual tags | 0,428125 | 0,437530 |
| Dense text | 0,312500 | 0,348680 |
| CLIP | 0,387500 | 0,418820 |
| Hybrid | 0,568750 | 0,599980 |
| Hybrid + fact guard | 0,903125 | 0,920880 |
| Rewrite + guard | 0,928125 | 0,931700 |

Nguồn: `results_handset_rag_test_v2`, `results_handset_visual_tags_v1`. Coarse tags đo màu/độ sáng/tỷ lệ ảnh bằng Pillow; không thay CLIP và không nhận là nhận dạng nội dung sâu. Bộ câu hỏi thiên về hãng/thông số nên tags chưa thay đổi top10 test. Guard sử dụng cấu trúc thông số cùng loại với tiêu chí nhãn tự động; điểm cao cần xác minh độc lập bằng nhãn người, không diễn giải thành độ chính xác hội thoại thực. Bản v2 là kiểm tra hồi quy trên test đã xem; coarse tags bổ sung sau khi đã xem test, chỉ là thăm dò.

### 4.4. Kiểm tra chất lượng dữ liệu

Có 118 dòng RAM nghi vấn, chưa xác nhận thủ công. Phép quarantine loại trường RAM cấu trúc nghi vấn của 117 item, giữ nguyên split và ảnh; một item chỉ có tín hiệu ở title không thuộc phép biến đổi. Sáu lượt CPU chạy hai phương pháp × ba seed: graph MM HR@10 từ 0,12719 xuống 0,12061; GCL từ 0,15789 xuống 0,15132. Khoảng tin cậy chênh lệch HR chứa 0. Chưa có bằng chứng cải thiện; không đổi model phục vụ dựa trên phép kiểm tra thăm dò này.

### 4.5. Thử nghiệm joint trên CPU

Tạo 1.912 câu train cho 956 user, 152 câu validation cho 76 user, 152 câu test cho 76 user. Cohort user dùng làm mục tiêu tách nhau; query chỉ chứa lượt nói user quan sát được. Tuy nhiên, câu được sinh từ hãng/dung lượng của mục tiêu: **294/304 câu validation+test trùng văn bản câu train**. Đây là proxy theo tiêu chí quen thuộc, không đánh giá tổng quát ngôn ngữ chưa gặp hoặc hội thoại thực tế.

Chạy 30 epoch × 3 seed × 3 biến thể, có kiểm tra lại đủ 9 checkpoint và thứ hạng query test:

| Biến thể | RecSys HR@10 (152 user) | Query target HR@10 (76 user) |
|---|---:|---:|
| Gradient decoupled | 0,157895 | 0,464912 |
| Joint retrieval | 0,153509 | 0,872807 |
| Joint bidirectional | 0,157895 | 0,872807 |

Nguồn: `results_rule_joint_v1`, `results_rule_joint_analysis_v1`. Tăng query target HR chưa đồng nghĩa đáp ứng nhu cầu thật; nhãn chỉ có một item trong khi nhiều máy thỏa cùng câu hỏi. RecSys chưa cải thiện rõ ràng và khoảng tin cậy so với decoupled chứa 0. Cấu hình 30 epoch/chọn checkpoint theo validation tổng hợp khác thí nghiệm RecSys chính 100 epoch, không dùng bảng này để xếp hạng chéo hai thí nghiệm. Các head proxy không được đưa vào phục vụ.

### 4.6. Tốc độ, trả lời và đánh giá người dùng

Phần search với vector query có sẵn mất 3,746 ms trung vị; encode text 22,587 ms và CLIP 29,806 ms đo riêng trên CPU. Chi tiết và các phần chưa tính: [CPU_LATENCY.md](CPU_LATENCY.md). Chưa có end-to-end latency hoặc throughput nhiều người dùng.

Kiểm tra chức năng có 20 lượt hội thoại theo kịch bản; kiểm tra câu trả lời theo mẫu có 72 trường hợp và trích dẫn truy vết. Những kiểm tra này không đo chất lượng LLM. Đợt API trước chỉ sinh được một câu và chưa có đánh giá hợp lệ, từng lặp thông số RAM nghi vấn. Pipeline đã bổ sung bảo vệ và kiểm tra citation nhưng chưa có lần sinh mới xác minh sửa lỗi.

Bộ chấm người có 137 cặp retrieval và 3 request trả lời, trong đó chỉ một request có câu trả lời. Hiện chưa chấm; faithfulness, relevance và hallucination của LLM phải để chưa có kết quả. Giao diện cục bộ giúp thu nhãn và lưu lịch sử chỉnh sửa, không tự sinh người đánh giá giả.

## Chương 5. Thảo luận và công việc cần bằng chứng bổ sung

Các thí nghiệm cho thấy pipeline có thể chạy CPU, kết hợp dữ liệu đa phương thức và kiểm tra ràng buộc, nhưng không bảo đảm graph phức tạp sẽ vượt baseline. Lỗi catalog và độ thưa là giới hạn đáng kể; điểm IR cao với nhãn cấu trúc cần được kiểm tra bằng phán đoán độc lập. Joint loss đã chạy được, song dữ liệu quy tắc quá đơn giản để chứng minh lợi ích hội thoại.

Trước kết luận luận văn, cần cô xác nhận phạm vi điện thoại; con người xác minh dữ liệu/nhãn pooled retrieval; hoàn tất đánh giá sinh khi API hoặc model sinh cục bộ phù hợp khả dụng; thu hội thoại/thực nghiệm thực tế nếu yêu cầu chứng minh trải nghiệm người dùng. Nếu nghiên cứu chỉ có proxy, phải giới hạn kết luận tương ứng. Không tự điền kết quả hay bỏ yêu cầu của cô mà không ghi nhận.

## Phụ lục. Cài đặt và tái lập

Môi trường đã chạy: Windows, Python3.10, torch2.14.1+cpu, numpy2.2.6, sentence-transformers5.7.0. Xem manifest/run plan để lấy revision encoder, hash dữ liệu và cấu hình chính xác. Không cần GPU cho các cấu hình đã báo cáo, không đồng nghĩa mọi cấu hình lớn hơn đều phù hợp RAM máy hiện tại.

Hướng dẫn chạy chat/nhãn/kiểm tra: [OFFLINE_WORKFLOW.md](OFFLINE_WORKFLOW.md), [REQUIREMENTS_STATUS.md](REQUIREMENTS_STATUS.md). `run_offline_checks.ps1` bật offline cho Hugging Face, chạy unittest và `offline_doctor.py`; không gọi generation/judge hoặc train lại thí nghiệm thật. Unittest có train mô hình đồ chơi để kiểm tra gradient/resume. Bundle `handsets_multimodal_v1.zip` đã kiểm tra chuyển/khôi phục trên máy hiện tại, chưa thử máy ASUS TUF thật. Không chứa API key, môi trường ảo hoặc trọng số encoder cần tải riêng.

Danh sách tài liệu tham khảo sơ cấp và nhận xét liên quan giữ trong [RELATED_WORK_2026_10_28.md](RELATED_WORK_2026_10_28.md). Cần biên tập theo chuẩn trích dẫn của trường trước khi nộp; không gọi bản thảo này là luận văn hoàn chỉnh đã được nghiệm thu.
