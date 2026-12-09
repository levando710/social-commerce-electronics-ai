# Tổng quan nghiên cứu liên quan: IR, RAG và gợi ý đa phương thức

Ngày kiểm tra nguồn: **28/10/2026**. Bản nháp chỉnh sửa được cho mục 1.3–1.4. Đây là tập nghiên cứu nền tảng và công trình gần đây đã kiểm tra nguồn chính thức, không phải khẳng định đã khảo sát mọi bài hoặc tìm được mô hình tốt nhất trên mọi benchmark. Các mô tả ngắn dựa trên abstract/trang công bố và survey; cần đọc kỹ toàn văn, chuẩn hóa BibTeX và đối chiếu điều kiện thực nghiệm trước khi chốt bản luận văn.

## 1. Phân biệt ba hướng và đầu ra

Trong dự án, **IR** nhận câu hỏi và trả về tài liệu/sản phẩm; **RAG** nhận thêm bằng chứng truy hồi và sinh câu trả lời; **RecSys** học từ tương tác để xếp hạng item theo user. Điểm truy hồi tốt không thay cho điểm trung thực của câu trả lời, và điểm gợi ý chung không thay cho chất lượng hội thoại cá nhân hóa. Đây là cách tổ chức các module của dự án, không phải ba mô hình phải huấn luyện từ đầu.

Hai survey được đề cương dẫn đến cung cấp khung đọc về encoder, retrieval, fusion, generation và đánh giá đa phương thức: [Mei và cộng sự, bản v1 năm 2025](https://arxiv.org/html/2504.08748v1) và [Abootorabi và cộng sự, Findings ACL 2025](https://aclanthology.org/2025.findings-acl.861/). Chúng giúp tổ chức Chương 1–2; không phải các baseline thực nghiệm tự thân.

## 2. Multimodal IR

| Công trình | Kiến trúc/kỹ thuật đã xác minh | Liên hệ với đồ án và giới hạn áp dụng |
|---|---|---|
| [ColPali, preprint 2024 / ICLR 2025](https://arxiv.org/abs/2407.01449) | Mã hóa ảnh trang tài liệu thành nhiều vector, so khớp bằng late interaction; giới thiệu benchmark ViDoRe. | Cần phân biệt ảnh trang tài liệu giàu bố cục với ảnh sản phẩm. Dự án hiện dùng một CLIP vector/ảnh; không được mô tả như đã triển khai ColPali. |
| [OMGM, ACL 2025](https://aclanthology.org/2025.acl-long.1198/) | Truy hồi nhiều bước từ thô đến tinh; rerank đa phương thức ở mức entity rồi rerank text ở mức section. | Gợi ý cách chia truy hồi sản phẩm và truy hồi đoạn bằng chứng. Đây là suy luận thiết kế của đồ án; chưa chạy OMGM làm baseline. |
| [MIDR, arXiv v1 tháng 9/2026](https://arxiv.org/abs/2609.01316v1) | Làm giàu nội dung trang bằng multimodal LLM ở thời điểm lập chỉ mục, sau đó phục vụ bằng BM25F và tùy chọn dense fusion; framework không yêu cầu huấn luyện. | Cho thấy có hướng chuyển chi phí sang ingestion. Nội dung LLM tạo ra vẫn cần kiểm chứng, không được biến thành hard specs đã xác minh. Trang nguồn ghi “to appear” EMNLP 2026; không mô tả như đã kiểm tra proceedings hoàn tất. |

**Phân tích của đồ án:** cosine gần nhau không bảo đảm thỏa RAM, dung lượng, giá hoặc khả năng tương thích. Vì vậy cần bảo toàn các trường có cấu trúc và một bước kiểm tra ràng buộc. Khi mô tả hạn chế, không gộp mọi retriever thành single-vector: ColPali nêu rõ multi-vector/late interaction trong nguồn gốc. Hiện chưa có thực nghiệm để kết luận hierarchy của đồ án vượt các kiến trúc trên.

## 3. Multimodal RAG

| Công trình | Kiến trúc/kỹ thuật đã xác minh | Liên hệ với đồ án và giới hạn áp dụng |
|---|---|---|
| [M²RAG, 2025](https://arxiv.org/abs/2502.17297v2) | Benchmark gồm caption, QA đa phương thức, kiểm chứng sự kiện và xếp hạng ảnh; có MM-RAIT để instruction-tune trong ngữ cảnh đa phương thức. | Cần đánh giá khả năng sử dụng bằng chứng, không chỉ lấy đúng item. Chưa tải/chạy benchmark này trong đợt hiện tại. |
| [RagVL, Findings EMNLP 2025](https://aclanthology.org/2025.findings-emnlp.432/) | Instruction-tune VLM để rerank ảnh; thêm nhiễu thị giác ở dữ liệu/token khi train generator để tăng độ bền. | Reranking và generation có mục tiêu khác nhau. Pipeline hiện tại chưa fine-tune VLM hoặc generator theo RagVL. |
| [Reward backpropagation cho MM-RAG, Findings EMNLP 2025](https://aclanthology.org/2025.findings-emnlp.24/) | Truyền reward toàn hệ thống thành local losses; chỉ tune query translator và adaptive reranker được chèn thêm. | Là ví dụ cho hướng tối ưu các thành phần nhẹ thay vì bắt buộc train lại toàn bộ LLM. Không đồng nghĩa joint loss prototype của đồ án đã tái lập phương pháp này. |
| [MiRAGE, preprint 2025](https://arxiv.org/abs/2510.24870) | Đánh giá theo claim: InfoF1 cho tính đúng/độ phủ và CiteF1 cho hỗ trợ/độ đầy đủ của viện dẫn; có đánh giá người và biến thể tự động. | Cần kiểm tra claim đối với nguồn và ảnh cụ thể. LLM judge hiện tại của đồ án là evaluator tự xây, không phải triển khai MiRAGE hay nhãn con người. |

**Phân tích của đồ án:** pipeline “tìm rồi sinh” vẫn có thể trả lời sai khi nguồn thiếu thông số, ảnh catalog khác tình trạng máy thực tế hoặc model bỏ qua context. Trích dẫn một doc_id chưa chứng minh mọi claim được nguồn đó hỗ trợ. Do đó cần đánh giá riêng retrieval, claim grounding và câu trả lời, giữ riêng unknown/abstention thay vì coi chúng là đúng hoàn toàn.

## 4. Multimodal RecSys và graph learning

| Công trình | Kiến trúc/kỹ thuật đã xác minh | Liên hệ với đồ án và giới hạn áp dụng |
|---|---|---|
| [BM3, preprint 2022, baseline nền tảng](https://arxiv.org/abs/2207.05969) | Tạo latent views bằng dropout, dùng bootstrap và các mục tiêu liên/intra-modality; không cần negative samples hay auxiliary graph augmentation. | Baseline code nội bộ phải mô tả rõ khác biệt và kiểm tra đầu vào bất biến. Không suy từ điểm số tác giả sang tập điện thoại/phụ kiện hiện tại. |
| [SCALE, AAAI 2026](https://ojs.aaai.org/index.php/AAAI/article/view/38533) | Trích feature user/item bằng LLM/encoder; Orthogonal Matching Pursuit dựng semantic graph trên quan hệ item–item, user–user, user–item; graph convolution và contrastive alignment. | Các cạnh semantic user–user suy ra không phải quan hệ bạn bè được quan sát. Đồ án chưa triển khai OMP hoặc tái lập SCALE. |
| [GRE-MC, preprint tháng 5/2026](https://arxiv.org/abs/2605.00670v1) | Truy hồi subgraph theo modality để hoàn thiện feature thiếu; graph transformer mã hóa query node và subgraph; sparse-routing codebook regularize latent space. | Là một liên hệ giữa graph retrieval và recommendation đã có trong nghiên cứu. Dự án hiện mask ảnh thiếu, chưa hoàn thiện modality bằng GRE-MC; suy luận feature không phải khôi phục ảnh/tình trạng thật. |

**Phân tích của đồ án:** thêm modality hoặc contrastive objective không bảo đảm cải thiện. Cần cùng split, cùng đầu vào đóng băng, baseline đủ mạnh, nhiều seed và ablation. Các cạnh train không được chứa mục tiêu test; feature learnable của một baseline không được sửa feature dùng chung của baseline khác. Hiện chưa có bằng chứng rằng edge dropout của đồ án loại được nhiễu xã hội thực hoặc giải quyết mọi dạng dữ liệu thưa.

## 5. Vị trí giải pháp đề xuất và phần còn phải chứng minh

Giải pháp đang triển khai kết hợp catalog metadata/ảnh, đồ thị user–item–content có hierarchy thông số, GCL và truy hồi có kiểm soát ràng buộc. Co-Guiding có hai luồng: sở thích định hướng evidence, ý định tức thời điều chỉnh bảng gợi ý. Việc ghép các khối này không tự thân chứng minh tính mới; đóng góp phải gắn với một cơ chế rõ ràng và thực nghiệm so sánh phù hợp.

Các công trình trên cho thấy nhiều kỹ thuật retrieval, contrastive alignment và tối ưu các thành phần RAG đã tồn tại. Vì vậy bản thảo cần tách:

1. Thành phần kế thừa và baseline: pretrained embeddings, graph propagation, BPR/bootstrap, InfoNCE, fusion theo rank.
2. Thiết kế cụ thể của đồ án: hierarchy hard specs, luật kiểm chứng thông số và cách truyền phản hồi giữa retrieval–recommendation.
3. Bằng chứng cần bổ sung: Co-Guiding đúng cặp user/query/target, joint objective có giám sát hội thoại, test nhiễu/thưa, ablation, nhãn người và case thất bại.

Chưa thể nhận là SOTA trên thương mại điện tử, chưa thể suy dữ liệu mô phỏng thành hiệu quả người dùng thật và chưa thể dùng ảnh sản phẩm tiêu chuẩn để chứng minh xử lý tình trạng máy cũ. Các bài mới liệt kê là nguồn khảo sát, không bị đưa vào danh sách “đã train/chạy” của dự án.
