# Mạng xã hội thương mại đồ điện tử thông minh: mô hình lai GNN–GCL–Multimodal RAG

**Bản thảo theo đúng cấu trúc đề cương người hướng dẫn — cập nhật 08/11/2026.** Nội dung trình bày phương pháp, các thí nghiệm đã có và phần đang thực hiện. Không điền thông tin cá nhân/trường chưa được cung cấp. Những phần chưa có bằng chứng phải được giữ là chưa đánh giá; bản thảo chưa được người hướng dẫn nghiệm thu.

# CHƯƠNG 1. XÁC ĐỊNH BÀI TOÁN VÀ YÊU CẦU CỦA NỀN TẢNG MẠNG XÃ HỘI THƯƠNG MẠI ĐỒ ĐIỆN TỬ THÔNG MINH

## 1.1. Bối cảnh và nhu cầu thực tế của mạng xã hội thương mại đồ điện tử

Một nền tảng thương mại có tương tác xã hội kết nối thông tin sản phẩm, nội dung người dùng và nhu cầu mua sắm. Với đồ điện tử, người mua cần đối chiếu các thông số như RAM, bộ nhớ, CPU, dung lượng pin và khả năng tương thích. Bên cạnh đó, bài review, ảnh và hội thoại cung cấp trải nghiệm sử dụng mà bảng thông số không diễn đạt đầy đủ. Hệ thống tư vấn vì vậy phải xử lý đồng thời thông tin có cấu trúc và thông tin phi cấu trúc.

Trong đồ án, **hard specs** là các giá trị được ghi rõ trong nguồn catalog, còn **soft experiences** là nhận xét hoặc mô tả trải nghiệm. Một review nói máy “rất nhanh” không chứng minh máy có một CPU hay dung lượng RAM cụ thể. Ngược lại, con số trong catalog vẫn có thể bị nhà bán nhập sai. Mỗi nhận định cần giữ nguồn, mức xác minh và khả năng từ chối kết luận khi dữ kiện thiếu hoặc nghi vấn.

Người dùng còn có nhu cầu thay đổi theo ngữ cảnh. Lịch sử quan tâm máy chơi game có thể hữu ích cho gợi ý dài hạn, nhưng câu hỏi mua điện thoại cho người thân cần được xử lý theo mục đích hiện tại. Vì vậy, hệ thống cần kết hợp lịch sử tương tác và ý định hội thoại, đồng thời phân biệt dữ liệu nghiên cứu công khai với lịch sử của người đang sử dụng ứng dụng.

Ảnh catalog trong các tập hiện có biểu diễn ngoại hình sản phẩm tiêu chuẩn. Chúng chưa đủ chứng minh tình trạng một chiếc máy cũ, pin chai hay hư hỏng bên trong. Các khả năng này cần tập ảnh/nhãn riêng và không được suy ra từ kết quả truy hồi sản phẩm.

## 1.2. Bài toán tư vấn hội thoại đa phương thức — C-MMRec

Gọi tập người dùng là \(\mathcal U\), sản phẩm là \(\mathcal I\), metadata là \(M_i\), ảnh là \(V_i\), thông số là \(S_i\), nội dung trải nghiệm là \(R_i\). Tại lượt \(t\), đầu vào quan sát được gồm câu hỏi \(q_t\), hội thoại trước đó \(H_t\) và lịch sử tương tác hợp lệ \(I_u\):

$$ X_t=(u,q_t,H_t,I_u,\{M_i,V_i,S_i,R_i\}_{i\in\mathcal I}). \tag{1.1} $$

Quá trình xử lý gồm biểu diễn tri thức, hiểu truy vấn, truy hồi bằng chứng, kiểm tra ràng buộc, gợi ý trên đồ thị và phản hồi giữa hai nhánh. Đầu ra gồm bảng gợi ý \(F_t\), bằng chứng \(E_t\), câu trả lời \(A_t\) và thông tin chưa xác minh \(U_t\):

$$ (F_t,E_t,A_t,U_t)=\Phi(X_t;\theta). \tag{1.2} $$

Tham số \(\theta\) gồm graph embedding, phép chiếu đặc trưng và query head được học. Encoder văn bản/ảnh được giữ nguyên trọng số trong các thí nghiệm hiện tại. Mục tiêu là kiểm tra riêng khả năng truy hồi, xếp hạng gợi ý và sử dụng bằng chứng khi trả lời. Điểm tốt ở một nhiệm vụ không tự động chứng minh nhiệm vụ còn lại tốt.

Trong đánh giá offline, target giữ lại và review tương lai chỉ thuộc evaluator. Agent không được nhìn simulator prompt, target review hoặc câu trả lời tương lai. Tương tác review là proxy cho phản hồi tích cực, không được gọi là log mua hàng/click đã quan sát đầy đủ.

## 1.3. Khảo sát các hướng tiếp cận liên quan

### 1.3.1. Multimodal Information Retrieval

Kiến trúc truy hồi đa phương thức thường có bộ mã hóa truy vấn, bộ mã hóa tài liệu/ảnh, chỉ mục và hàm so khớp. [Sentence-BERT](https://arxiv.org/abs/1908.10084) tạo biểu diễn câu có thể so bằng cosine; [CLIP](https://arxiv.org/abs/2103.00020) học liên kết ảnh–văn bản và cho phép so câu hỏi với ảnh trong không gian chung. Tuy nhiên, độ gần vector không phải phép kiểm tra thông số: một sản phẩm gần nghĩa vẫn có thể sai dung lượng hoặc không tương thích thiết bị.

[ColPali, 2024](https://arxiv.org/abs/2407.01449) biểu diễn ảnh trang tài liệu bằng nhiều vector và dùng late interaction. Công trình này cho thấy không thể mô tả mọi hệ đa phương thức là truy hồi phẳng single-vector. Đối với catalog, một vector mỗi modality có chi phí đơn giản hơn nhưng có thể làm mất các chi tiết cục bộ. Đồ án dùng cosine và BM25 làm nền, giữ các trường thông số để kiểm tra riêng; chưa thực nghiệm nhằm khẳng định vượt ColPali trên benchmark tài liệu.

[MIDR, preprint 09/2026](https://arxiv.org/abs/2609.01316v1) chuyển việc diễn giải trang đa phương thức sang lúc lập chỉ mục bằng multimodal LLM, sau đó phục vụ qua BM25F và tùy chọn dense fusion mà không yêu cầu train framework. Hướng này khác dùng CLIP trực tiếp ở query time; chi phí enrichment và nguy cơ diễn giải sai nguồn vẫn cần kiểm tra. Nội dung được LLM tạo không tự trở thành thông số phần cứng đã xác minh. Trang nguồn ghi “to appear” EMNLP 2026, nên ở đây dẫn bản preprint, không khẳng định đã kiểm tra proceedings hoàn tất.

Các thách thức gồm ngôn ngữ truy vấn khác ngôn ngữ catalog, ảnh thiếu, dữ liệu kỹ thuật sai đơn vị và việc đặc điểm quan trọng chỉ xuất hiện ở một vùng nhỏ của ảnh hoặc một đoạn văn. Thêm phương thức không bảo đảm cải thiện; cần so sánh cùng split và nhãn phù hợp.

### 1.3.2. Multimodal Retrieval-Augmented Generation

RAG bổ sung bằng chứng truy hồi vào quá trình sinh. Với đa phương thức, evidence có thể gồm văn bản và ảnh; hệ thống còn phải xác định nhận định được nguồn nào hỗ trợ. [Survey MRAG, 2025](https://arxiv.org/abs/2504.08748) phân tích thành phần truy hồi, sinh, dữ liệu và đánh giá của hướng tiếp cận này.

| Công trình | Kiến trúc/kỹ thuật | Liên hệ và giới hạn áp dụng |
|---|---|---|
| [VisRAG, 2024](https://arxiv.org/abs/2410.10594) | Dùng VLM biểu diễn trực tiếp ảnh tài liệu rồi truy hồi để hỗ trợ VLM sinh | Giữ bố cục/ảnh mà parsing có thể mất; không phải bộ kiểm chứng thông số phần cứng |
| [M3DocRAG, 2024](https://arxiv.org/abs/2411.04952) | Retriever đa phương thức và multimodal language model cho nhiều trang/tài liệu | Cho thấy cần bảo toàn evidence thị giác; kết quả DocVQA không chuyển trực tiếp sang recommendation |
| [VISOR, ACM MM 2026 theo trang tác giả](https://arxiv.org/abs/2604.09508) | Truy hồi–suy luận lặp, evidence space và điều chỉnh hành động thị giác; huấn luyện RL | Hướng gần đây cho suy luận nhiều bước; đồ án chưa triển khai hoặc tái lập VISOR |

Các công trình có nhiệm vụ và benchmark khác nhau, nên không xếp hạng thành một SOTA chung cho thương mại điện tử. Những mô tả trên dựa vào nguồn sơ cấp đã đối chiếu; không nhận rằng đồ án đã chạy lại các phương pháp này. Danh mục khảo sát mở rộng nằm trong [RELATED_WORK_2026_10_28.md](RELATED_WORK_2026_10_28.md).

Giới hạn cốt lõi của RAG là generator có thể bỏ qua bằng chứng, suy rộng hơn nguồn hoặc lặp lỗi catalog. Citation đúng định dạng chưa chứng minh mọi claim đúng. Cần tách độ liên quan, tính được nguồn hỗ trợ và độ đúng ngoài thực tế; unknown/abstention cũng phải được báo cáo.

### 1.3.3. Multimodal Recommender Systems

Hệ gợi ý dựa tương tác học mối quan hệ user–item; hệ đa phương thức bổ sung văn bản/ảnh để mô tả nội dung item. Các baseline của đề cương kiểm tra những giả định khác nhau: Popularity dựa mức phổ biến train; [LightGCN](https://arxiv.org/abs/2002.02126) dùng lan truyền tuyến tính trên đồ thị tương tác; [VBPR](https://arxiv.org/abs/1510.01784) bổ sung thành phần thị giác; BM3 dùng bootstrap representation. [SGL](https://arxiv.org/abs/2010.10783) tạo nhiều graph view để học tự giám sát; đồ án kế thừa ý tưởng tương phản nhưng chưa nhận là bản tái lập SGL nguyên bản.

[BM3, WWW 2023](https://arxiv.org/abs/2207.05969) tạo các latent view bằng dropout và học các mục tiêu liên/intra-modality mà không cần negative samples như BPR. [GRE-MC, preprint 2026](https://arxiv.org/abs/2605.00670) truy hồi subgraph liên quan theo modality rồi dùng graph transformer để hoàn thiện đặc trưng thiếu. Hướng này khác cách mask ảnh thiếu của đồ án; không nên gọi việc mask là đã thực hiện modality completion.

Các thách thức gồm độ thưa, thiên lệch phổ biến, ảnh/metadata thiếu và khác biệt giữa tín hiệu tương tác với ý định tức thời. Baseline nội bộ cần công bố khác biệt so mã tác giả. Kết quả từ một tập nhỏ không đủ để kết luận hệ graph hoặc GCL là tốt nhất.

## 1.4. Hạn chế của các phương pháp hiện hành và thách thức

Thứ nhất, text-only có thể bỏ qua thông tin thị giác, nhưng các hệ đa phương thức đã tồn tại nên không khẳng định mọi CRS đều chỉ dùng chữ. Thứ hai, embedding ngữ nghĩa thiếu cơ chế bảo đảm các điều kiện kỹ thuật tường minh. Thứ ba, lịch sử và câu hỏi hiện tại có thể mâu thuẫn; ghép hai nhánh không kiểm soát dễ làm evidence bị kéo về sản phẩm quen thuộc. Thứ tư, dữ liệu review, nhãn cuối hội thoại và tương tác xã hội là các loại giám sát khác nhau, không được gộp tùy ý.

Đồ án còn phải tránh đánh giá vòng tròn khi parser phục vụ và nhãn tự động dựa cùng nguồn thông số. Khi chưa có nhãn độc lập, điểm truy hồi cấu trúc chỉ kiểm tra consistency với nguồn. Khả năng khử nhiễu và xử lý thưa phải được kiểm tra bằng thí nghiệm cụ thể, không suy từ tên gọi GCL.

## 1.5. Mục tiêu, phạm vi và giải pháp đề xuất của đề tài

Mục tiêu là xây dựng và đánh giá khung lai nối knowledge representation, hybrid RAG, graph recommender và Co-Guiding. Ba đóng góp được đặt thành giả thuyết nghiên cứu: hierarchy thông số và ảnh giúp biểu diễn item; GCL cải thiện độ bền dưới điều kiện dữ liệu phù hợp; hai chiều phản hồi giúp kết nối ý định và sở thích. Hiệu quả của từng giả thuyết phải được xác nhận hoặc bác bỏ bằng kết quả, không coi là đã đạt ngay khi có code.

Phạm vi nghiên cứu dùng Amazon Reviews 2023 Electronics cùng benchmark công khai bổ sung; ứng dụng cuối thuộc đồ điện tử, trước mắt triển khai điện thoại. Nguồn ngoài miền như VOGUE dùng kiểm tra thành phần phù hợp, không tự đổi đề tài sang thời trang. Đề tài hiện chưa có dữ liệu mạng bạn bè thật hoặc tập ảnh tình trạng máy đủ nhãn để khẳng định xử lý các trường hợp đó.

# CHƯƠNG 2. ĐỀ XUẤT MÔ HÌNH LAI MULTIMODAL GNN–GCL–MULTIMODAL RAG CHO NỀN TẢNG MẠNG XÃ HỘI THƯƠNG MẠI

## 2.1. Mô hình kiến trúc tổng quát

Hệ thống có bốn khối: (i) chuẩn hóa tri thức/chỉ mục chữ–ảnh–thông số; (ii) query understanding và hybrid RAG; (iii) graph recommender đa phương thức/GCL; (iv) Co-Guiding hai chiều. Trong train, graph/query head được tối ưu bằng giám sát train. Trong inference, hệ dùng lịch sử hợp lệ và câu hỏi hiện tại để chọn evidence và feed; generator chỉ nhận evidence đã chọn.

Hình tổng quan tự vẽ: [kiến trúc bốn khối](research_figures/research_overview.svg), kèm [file draw.io chỉnh sửa được](research_figures/research_overview.drawio). Các hình chi tiết: [graph phân cấp](handset_figures/hierarchical_multimodal_graph.svg), [RAG hội thoại](handset_figures/handset_conversational_rag.svg). Không sử dụng ảnh chụp công thức.

## 2.2. Biểu diễn tri thức và chỉ mục đa phương thức

### 2.2.1. Xử lý văn bản và thông số

Catalog giữ title, store, features, description, categories và allowlist thông số. Không đưa rating, review count, target review hoặc mô tả do simulator sinh vào item feature. Text dài được chia đoạn, encode từng đoạn bằng MiniLM đa ngôn ngữ rồi mean/normalize. Với \(n(x)=x/\max(\|x\|_2,\epsilon)\):

$$ t_i=n\left(|C_i|^{-1}\sum_{c\in C_i}n(f_T(c))\right)\in\mathbb R^{384}. \tag{2.1} $$

RAM, storage và battery là những trường riêng; các đơn vị cần được chuẩn hóa trước so sánh. RAM nghi vấn không được tự đoán giá trị thật. Review được giữ thành evidence trải nghiệm riêng, có nguồn và điều kiện train-only; chưa dùng lời review làm bằng chứng phần cứng. Tình trạng like-new/vỡ màn cần nhãn/nguồn phù hợp, chưa thể nhận từ catalog hiện có.

### 2.2.2. Trích xuất đặc trưng thị giác ngữ nghĩa cấp độ sâu

CLIP ViT-B/32 encode pixel ảnh đã tải và giải mã; không thay bằng mô tả ảnh sinh sẵn. Ảnh thiếu/lỗi được biểu diễn zero và mask \(m_i=0\), không tạo image node như ảnh thật:

$$ v_i=\begin{cases}n(f_V(V_i))\in\mathbb R^{512},&m_i=1,\\0,&m_i=0.\end{cases} \tag{2.2} $$

Hai encoder frozen và pin revision. Tạo feature theo từng pha, mỗi tiến trình một encoder, checkpoint theo item để tiếp tục trên máy RAM thấp. Color/brightness tags Pillow chỉ là baseline thô để đối chiếu theo đề cương.

### 2.2.3. Xây dựng không gian biểu diễn liên kết

Thông số được tạo thành group→attribute→value chỉ từ giá trị được ghi rõ. Graph có user, item, text, image, spec-value, spec-attribute và spec-group. Text 384/ảnh 512 không cộng trực tiếp; mỗi modality có projection vào chiều \(d\). Thiếu dữ liệu giữ unknown, không tự tạo một giá trị để lấp nút.

## 2.3. Khung truy hồi Hybrid Multimodal RAG kết hợp Query Understanding

### 2.3.1. Mô-đun hiểu truy vấn

Planner trích intent, ràng buộc tường minh, tham chiếu sản phẩm và nhu cầu mềm; query rewriting giữ ngữ cảnh hợp lệ. Đổi hãng/model hoặc reset phải loại ràng buộc cũ mâu thuẫn. Nhu cầu “chơi game” là preference, không phải kết quả benchmark FPS. Parser hiện dùng heuristic và cần báo lỗi/unknown khi mở sang Electronics nhiều loại sản phẩm.

### 2.3.2. Cơ chế truy hồi lai

BM25 xử lý từ khóa, dense text so metadata trong không gian MiniLM, CLIP so câu hỏi với ảnh. Các điểm khác thang nên kết hợp bằng Reciprocal Rank Fusion:

$$ s_R(q,i)=\sum_{m\in\{B,T,V\}}\frac{w_m}{60+r_m(q,i)},\quad (w_B,w_T,w_V)=(1,1,0.5). \tag{2.3} $$

Chỉ cộng kênh mà item xuất hiện. Review có thể là nguồn truy hồi riêng nhưng không được trộn target review giữ lại vào text train. Các thực nghiệm hiện có phân biệt retrieval catalog với kho opinions chưa được đánh giá toàn bộ trong cùng hybrid pipeline.

Sparse score dùng BM25 với k1 = 1,5 và b = 0,75, giữ term frequency và chiều dài tài liệu. Với df là số tài liệu chứa từ và N là số tài liệu trong chỉ mục:

$$ s_B(q,d)=\sum_{t\in\operatorname{uniq}(q)}tf(t,q)\log\left(1+\frac{N-df(t)+0.5}{df(t)+0.5}\right)\frac{tf(t,d)(k_1+1)}{tf(t,d)+k_1(1-b+b|d|/avgdl)}. \tag{2.4} $$

Query term lặp có trọng số theo số lần xuất hiện; tokenization và trường text cụ thể được giữ trong snapshot BM25. Đây là baseline lexical, không phải kiểm chứng thông số hoặc nhãn relevance độc lập. Việc lưu kho review riêng chưa đồng nghĩa đã đo được lợi ích review trong hybrid score.

### 2.3.3. Fact-Constrained Reranking

Mỗi item được xét theo ba trạng thái: satisfied, violated hoặc unknown. Hệ loại vi phạm và tránh coi unknown là đã xác minh. Cờ dữ liệu nghi vấn là lý do giảm khả năng khẳng định, không phải nhãn thông số thật. Bước này tăng tính nhất quán với dữ liệu nguồn, nhưng không chứng minh mọi dữ kiện catalog đúng ngoài thực tế.

### 2.3.4. Sinh câu trả lời có viện dẫn bằng chứng thị giác

Generator nhận câu hỏi, lịch sử liên quan, metadata/ảnh evidence và mã nguồn. Câu trả lời cần gắn nhận định với evidence và nói rõ trường chưa xác minh. Citation audit kiểm nguồn được cung cấp và chuẩn hóa mã trích dẫn; không thay kiểm tra semantic hỗ trợ claim.

Trong chế độ offline, hệ dùng bản tổng hợp catalog theo mẫu. Đây là chức năng thay thế khi API không khả dụng, không phải mô hình sinh LLM được đánh giá. Đợt mở rộng có pilot sinh thật bằng Gemini, so cùng context khi có/không gửi ảnh; số output sinh/chấm hợp lệ và giới hạn được báo riêng tại 2.6. Điểm do cùng provider chấm không thay nhãn người, tính đúng ngoài đời hoặc khả năng đối thoại nhiều lượt.

## 2.4. Mô hình hệ gợi ý đa phương thức

### 2.4.1. Thiết kế đồ thị tương tác không đồng nhất

$$ \mathcal V=\mathcal U\cup\mathcal I\cup\mathcal T\cup\mathcal V_{img}\cup\mathcal S_v\cup\mathcal S_a\cup\mathcal S_g. \tag{2.5} $$

$$ \mathcal E=\mathcal E_{UI}^{train}\cup\mathcal E_{IT}\cup\mathcal E_{IV}\cup\mathcal E_{IS}\cup\mathcal E_{IA}\cup\mathcal E_{SA}\cup\mathcal E_{AG}. \tag{2.6} $$

Chỉ cạnh tương tác train đi vào graph. Các cạnh còn lại là cấu trúc catalog transductive. Item–attribute presence shortcut giúp tiếp cận hierarchy trong số lớp nhỏ. Graph dị thể ở loại nút/biểu diễn; phiên bản hiện tại chưa dùng một ma trận riêng cho mỗi loại cạnh như relational GNN chuyên biệt. Không có cạnh bạn bè/follow quan sát được trong nguồn hiện tại.

### 2.4.2. Lan truyền thông điệp đa phương thức và GCL

Khởi tạo user/item/spec bằng embedding học được, text bằng \(W_Tt_i\), ảnh bằng \(W_Vv_i\). Với adjacency đối xứng chuẩn hóa:

$$ \widehat A=D^{-1/2}AD^{-1/2},\quad H^{(\ell+1)}=\widehat A H^{(\ell)},\quad \bar H=\frac1{L+1}\sum_{\ell=0}^{L}H^{(\ell)}. \tag{2.7} $$

$$ s(u,i)=\bar h_u^\top\bar h_i,\quad \mathcal L_{BPR}=-|B|^{-1}\sum_{(u,i,j)\in B}\log\sigma(s(u,i)-s(u,j)). \tag{2.8} $$

Negative lấy ngoài positive train, không dùng nhãn tương lai để chọn negative. Hai graph view được tạo bằng dropout cạnh đối xứng; so hai embedding chuẩn hóa của cùng node với các node trong minibatch bằng InfoNCE temperature 0,2. Mỗi nhánh lấy tối đa 256 user và 256 positive item duy nhất:

$$ \ell_X=-|B_X|^{-1}\sum_{x\in B_X}\log\frac{\exp(n(h_x^1)^\top n(h_x^2)/\tau)}{\sum_{y\in B_X}\exp(n(h_x^1)^\top n(h_y^2)/\tau)}. \tag{2.9} $$

Loss GCL đối xứng hai hướng; graph objective hiện tại:

$$ \mathcal L_G=\mathcal L_{BPR}+10^{-4}R_B+0.05(\mathcal L_U+\mathcal L_I). \tag{2.10} $$

\(R_B\) regularize ID user/positive/negative trong batch; không mô tả sai thành L2 mọi tham số. GCL cần so cùng graph không GCL. Dropout là phép tăng cường, chưa tự chứng minh đã loại nhiễu xã hội thật.

## 2.5. Cơ chế Co-Guiding RAG ↔ RecSys

### 2.5.1. Luồng RAG → RecSys

RAG kiểm ràng buộc, lấy evidence phù hợp rồi thưởng item được evidence hỗ trợ và loại vi phạm trong bảng gợi ý. Khi suy luận, feed-score dùng prior thứ hạng và reward cố định 0,03 chia rank evidence. Đây là tái xếp hạng theo nhu cầu hiện tại; không phải tự động ghi mọi query thành sở thích dài hạn.

### 2.5.2. Luồng RecSys → RAG

Phân phối/thứ hạng sở thích định hướng ứng viên evidence, với prior RRF 0,2 và tối đa 40 item feed được bổ sung. Tác động phải được so với cùng query/ranking cơ sở khi tắt hướng này; không để query rewrite khác nhau làm nhiễu phép so sánh.

$$ s_E(q,i)=\frac{\mathbb1[i\in C_q]}{60+r_q(i)}+\frac{0.2\,\mathbb1[Rec\to RAG]\mathbb1[i\in F_u]}{60+r_u(i)}. \tag{2.11} $$

**Đối chứng dùng nội dung lịch sử.** Để kiểm tra những câu hỏi tham chiếu sở thích trước đó, một baseline bổ sung tạo profile bằng mean text vector của các item thuộc train history, không cần LLM viết “tiểu sử”:

$$ p_u=n\left(\sum_{j\in I_u^{train}}n(t_j)\right),\quad s_H(q,i)=s_A(q,i)+\beta\,p_u^\top n(t_i). \tag{2.12} $$

Profile rỗng giữ vector 0. Khi đánh giá query validation/test, chỉ train history của đúng user được dùng; target của các cohort này không có trong train. Profile là tín hiệu review tích cực trong benchmark, chưa phải lịch sử người đang truy cập web. Đối chứng so beta = 0/0,1/0,3, chọn một beta chung bằng validation sau khi alpha được khóa; trung bình seed trong từng loại ranker trước để frozen-text control có cùng trọng số với mỗi anchored arm. Đây là kiểm tra inference cá nhân hóa, không phải thêm loss hoặc chứng minh joint gradient có hiệu quả.

### 2.5.3. Joint Objective / Multi-task Loss

Query head chiếu vector frozen \(x_q\) vào không gian item:

$$ z_q=n(W_Qx_q+b_Q),\quad z_i=n(\bar h_i),\quad p_q(i)=\operatorname{softmax}_i(z_q^\top z_i/0.2). \tag{2.13} $$

$$ \mathcal L_Q=-|B_Q|^{-1}\sum_{(q,u,i^*)\in B_Q}\log p_q(i^*),\quad \mathcal L_{joint}=\mathcal L_G+0.1\mathcal L_Q+\lambda_{JS}\operatorname{JS}(p_q\Vert p_u). \tag{2.14} $$

Ba arm: gradient-decoupled vẫn học query head nhưng detach item khỏi query CE; joint-retrieval cho CE cập nhật graph; joint-bidirectional thêm JS với lambda 0,02. Encoder/generator frozen. Không gọi ghép runtime feed/retrieval là cùng việc với joint gradient training. Checkpoint joint dùng validation tổng hợp nên không so ngang như cùng tiêu chí chọn với RecSys-only.

**Phiên bản bổ sung giữ nền ngữ nghĩa.** Kết quả query head ban đầu học thuộc train dẫn đến thí nghiệm follow-up. Thay việc chỉ dùng head nén 16 chiều để xếp hạng, giữ nguyên cosine của query/catalog text frozen và chỉ học một thành phần hiệu chỉnh từ graph:

$$ s_0(q,i)=n(x_q)^\top n(t_i),\quad s_A(q,i)=s_0(q,i)+\alpha\,n(W_Qx_q)^\top n(\bar h_i). \tag{2.15} $$

W được khởi tạo bằng projection text của graph nhưng là tham số riêng; không cập nhật encoder. Thành phần cộng thêm nằm trong đoạn [−alpha, alpha]. Vì vậy, nếu khoảng cách điểm nền giữa hai item lớn hơn 2 alpha thì hiệu chỉnh không đảo thứ tự cặp đó. Với các điểm gần nhau, thứ hạng vẫn có thể giảm; biên độ bị chặn chưa phải bảo đảm tăng hiệu năng. Alpha bằng 0 trả đúng điểm nền, nên frozen text là đối chứng cần thiết để tránh gán công của encoder cho joint learning.

Teacher là phân phối điểm nền và student là điểm đã hiệu chỉnh, cùng temperature 0,2:

$$ p_0=\operatorname{softmax}(s_0/0.2),\quad p_A=\operatorname{softmax}(s_A/0.2),\quad \mathcal L_{KD}=|B_Q|^{-1}\sum_q\operatorname{KL}(p_0\Vert p_A). \tag{2.16} $$

$$ \mathcal L_A=\mathcal L_G+0.1\mathcal L_Q+1.0\mathcal L_{KD}+\lambda_{JS}\operatorname{JS}(p_A\Vert p_u). \tag{2.17} $$

Ba arm mới cùng học W: residual-detached ngắt gradient query khỏi graph; residual-joint cho CE/KL cập nhật graph; residual-bidirectional thêm JS weight 0,02. Điểm nền được cache từ metadata/query vectors, không dùng label test. Các query minibatch chỉ lấy cohort train. Grid alpha 0,1/0,3 × ba arm × ba seed được khai báo trước; chọn một alpha chung bằng trung bình validation composite của cả chín run/alpha, ghi selection manifest rồi mới chấm test. Test cũ đã được xem ở đợt trước nên đây vẫn là nghiên cứu phát triển, chưa phải xác nhận trên benchmark hoàn toàn mới.

Nhánh này giữ khả năng truy hồi theo nội dung cho item thiếu tương tác. Feed RecSys vẫn xếp hạng bằng graph embedding, nên không suy rằng cải thiện query tự động giải quyết cold item trong toàn hệ gợi ý. Checkpoint, optimizer/RNG và source/config có hash để resume cùng môi trường CPU.

## 2.6. Kiểm thử phương pháp đề xuất

### 2.6.1. Dữ liệu thực nghiệm

Nguồn chính là [Amazon Reviews 2023](https://amazon-reviews-2023.github.io/), trong đó [Electronics 5-core](https://amazon-reviews-2023.github.io/data_processing/5core.html) cung cấp ID/rating/time. Catalog/query bổ sung từ [SWAP/UNIBA](https://huggingface.co/datasets/swap-uniba/ecommerce-user-sim) đã pin revision. Catalog cố định tạo selection bias, được ghi rõ; không nhận đại diện toàn Amazon. Nguồn hội thoại này là mô phỏng dựa lịch sử, khác [VOGUE người–người](https://github.com/D3Mlab/vogue) ngoài miền thời trang.

<!-- DATASET_TABLE -->

Tập mới `connected_electronics_v2`: **4,781 item, 2,380 user**, train/validation/test = **10,080/2,038/2,038**. Gồm 380 user nguồn hội thoại và 2000 user bổ sung từ archive chính thức. Train2-core: {'interactions': 8219, 'users': 2192, 'items': 1235}. Catalog được chọn từ nguồn phụ, không đại diện toàn Electronics. Nguồn: `external_datasets/benchmarks/connected_electronics_v2/summary.json`.

<!-- END_DATASET_TABLE -->

Tập điện thoại đã có gồm 1.002 item, 10.405 user, 11.403 tương tác train, 152 validation và 152 test; 927 item có ảnh. Tập connected phone/accessory cũ gồm 4.435 item, 1.546 user, 6.259 train, 1.228 validation và 1.229 test. Không đổi tên các category này thành Electronics. Thí nghiệm mới được ghi tại kế hoạch `data_discovery/ELECTRONICS_EXPERIMENT_PLAN_2026_11_08.md` trước khi chạy model.

### 2.6.2. Môi trường và phương pháp thực nghiệm

#### 2.6.2.1. Môi trường thực nghiệm

Máy Windows, Python 3.10.11, torch 2.14.1+cpu, numpy 2.2.6; encoder revision trong manifest. Mỗi pha encode một encoder/tiến trình, CPU 2 threads. Peak process RSS khác tổng RAM máy. Chưa có kết quả CUDA thật, không coi card dự kiến là môi trường đã đo.

#### 2.6.2.2. Chia dữ liệu, thiết lập siêu tham số

Lọc/deduplicate trước split, loại target khỏi context. User cohort query tách nhau; lịch sử trước target của các cohort là train context transductive. User nguồn hội thoại được bảo vệ khỏi toàn bộ review bổ sung. Support user có ít nhất 5 positive trong catalog, tối đa 2.000 user theo thứ tự hash; leave-last-two-out với timestamp nghiêm ngặt. Đây không phải global chronological split; catalog chưa time-versioned.

RecSys dùng ba seed 42/43/44, chiều embedding 16, hai lớp graph, batch 1.024, 100 epoch và Adam với learning rate 0,001. Validation mỗi 10 epoch chọn NDCG@10, sau đó HR@10, ưu tiên epoch sớm khi hòa. Checkpoint mỗi epoch giữ optimizer/RNG/contract. Metadata/features có hash và không được baseline này sửa bộ nhớ dùng chung của baseline khác. Kết quả cũ bị ảnh hưởng lỗi BM3 shared storage đã được đánh dấu không hợp lệ; chỉ dùng run đã sửa/kiểm chứng.

Joint dùng query batch 32, CE weight 0,1 và JS 0/0,02; chọn checkpoint theo trung bình validation RecSys/query NDCG@10. Số epoch và tập nguồn của từng thí nghiệm phải dẫn run plan cụ thể, không gộp pilot 30 epoch với experiment 100 epoch như cùng protocol.

#### 2.6.2.3. Độ đo thực nghiệm

Với gold-set \(G_q\), top-K \(L_q^K\), relevance \(rel_r\):

$$ P@K=\frac{|G_q\cap L_q^K|}{K},\quad R@K=\frac{|G_q\cap L_q^K|}{|G_q|},\quad MRR@K=\frac{\mathbb1[r^*\le K]}{r^*}. \tag{2.18} $$

$$ NDCG@K=\frac{\sum_{r=1}^{K}(2^{rel_r}-1)/\log_2(r+1)}{IDCG@K},\quad Coverage@K=\frac{|\bigcup_qL_q^K|}{|\mathcal I|}. \tag{2.19} $$

RecSys một target/user dùng HR@K và NDCG@K; full-catalog ranking loại seen items theo protocol. IR một target công bố là qrels thiếu, không phải toàn bộ relevance đã chấm. Query/persona cùng user được trung bình trước tổng hợp. VOGUE dùng final-selection gold nhiều item nhưng first-turn có thể thiếu sở thích xuất hiện về sau; không nhận độc lập giữa 60 hội thoại chia sẻ participant.

RAG generation cần faithfulness, answer relevance và hallucination/unsupported-claim rate trên mẫu sinh hợp lệ. Missing/failed output giữ mẫu số request và báo coverage; unknown không tự coi đúng hoặc sai. Faithfulness với context khác độ đúng ngoài đời. Chưa có đủ phép đo này thì ghi chưa đánh giá.

#### 2.6.2.4. Baseline được sử dụng

RAG gồm BM25 text-only, BM25 với visual tags thô, dense text, CLIP và hybrid. RecSys gồm Pop, LightGCN, VBPR và BM3. Graph text/MM/GCL là ablation phương pháp đề xuất. Các bản baseline nội bộ không mặc nhận tái lập nguyên bản toàn bộ paper; code và config được giữ cùng kết quả.

### 2.6.3. Kết quả thực nghiệm và phân tích so sánh

#### 2.6.3.1. Hiệu năng truy hồi Hybrid Multimodal RAG

<!-- RESULTS_IR -->

| Phương án | Recall@10 | NDCG@10 | MRR@10 | Coverage@10 |
|---|---:|---:|---:|---:|
| bm25 | 0.276316 | 0.240125 | 0.228874 | 0.069651 |
| bm25_visual_tags | 0.276316 | 0.240125 | 0.228874 | 0.070278 |
| dense_text | 0.276316 | 0.177600 | 0.147436 | 0.084083 |
| dense_clip | 0.131579 | 0.067526 | 0.048319 | 0.102489 |
| hybrid | 0.355263 | 0.265861 | 0.236732 | 0.089939 |

Nguồn: `evaluation/results_electronics_ir_v1/experiment.json`. Electronics: first query mô phỏng, qrels một target, macro theo user.

<!-- END_RESULTS_IR -->



Trên Electronics, hybrid có Recall@10 0,355263 và NDCG@10 0,265861. Chênh lệch NDCG@10 so BM25 là +0,025736, khoảng bootstrap theo 38 user [−0,032549; 0,092770], chưa đủ khẳng định cải thiện ổn định. Hai persona của cùng user được trung bình trước khi bootstrap. Qrels chỉ có một target công bố nên sản phẩm không nằm trong gold chưa được xác minh là không liên quan. Nguồn: `evaluation/results_electronics_analysis_v1/analysis.json`.

Kết quả kiểm tra hồi quy phone đã có: P@10 của BM25 bằng 0,428125; hybrid bằng 0,568750; rewrite+guard bằng 0,928125. Nhãn metadata có quan hệ với tiêu chí guard nên đây là phép đo tính nhất quán với nguồn, cần tránh kết luận thành chất lượng hội thoại thực. Coarse tags bổ sung sau khi đã xem test không làm đổi top 10 test, chỉ là kiểm tra thăm dò.

Không so trực tiếp các mức điểm phone với Electronics hoặc VOGUE: phone có nhiều item relevance theo điều kiện metadata, Electronics có một target công bố và VOGUE có final-selection gold riêng. Khác nguồn nhãn, số ứng viên và cách tổng hợp làm thay đổi ý nghĩa của số đo.

<!-- RESULTS_VOGUE -->

| Phương án | Recall@10 | NDCG@10 | MRR@10 | Coverage@10 |
|---|---:|---:|---:|---:|
| bm25 | 0.366667 | 0.177511 | 0.121197 | 0.972222 |
| dense_text | 0.433333 | 0.202762 | 0.134339 | 0.972222 |
| clip | 0.452778 | 0.228636 | 0.169577 | 0.972222 |
| hybrid | 0.455556 | 0.217505 | 0.145589 | 0.972222 |

Nguồn: `evaluation/results_vogue_ir_v1/experiment.json`. VOGUE: pilot không train trên 60 hội thoại người–người, chỉ dùng lượt seeker đầu, gold lựa chọn cuối; không gọi là held-out user study hoặc đánh giá hội thoại tương tác.

<!-- END_RESULTS_VOGUE -->

<!-- RESULTS_GENERATION -->

Pilot thiết kế 12 output trên ba nhóm context; sinh được **9**, judge hợp lệ **8**, bắt đầu 18 API request (ngoài một probe). Dừng ngay khi quota ngày lỗi 429; mẫu thiếu/lỗi vẫn ở mẫu số coverage.

| Arm | Dự kiến | Sinh được | Judge hợp lệ | F macro/câu | F micro/claim |
|---|---:|---:|---:|---:|---:|
| text_only | 6 | 5 | 4 | 0.854167 | 0.945946 |
| text_image | 6 | 4 | 4 | 0.958333 | 0.975610 |

Trên output được chấm: 75 supported / 3 unsupported / 1 unknown theo judge. Mỗi câu tính supported/(supported + unsupported); F macro là trung bình theo câu, F micro gộp claim nên các câu dài có trọng số lớn hơn. Unknown giữ riêng, không tự coi là đúng. Relevance theo rubric 0–2 do cùng provider chấm đạt trung bình 2.00. Đây không phải nhãn người, độ đúng ngoài đời hoặc kết quả Ragas.

Có 4 cặp chấm đủ thuộc hai nhóm context. Các claim bị gắn unsupported có cả phát biểu thiếu ảnh/bằng chứng; cần người kiểm lại, không mặc nhận là hallucination thật. Text-only và text+image chưa được so như hai mẫu người dùng độc lập. Mẫu người chấm vẫn được giữ riêng.

![Hình 2.2. Coverage của pilot sinh RAG; output thiếu/lỗi vẫn được báo.](research_figures/extensions/generation_coverage.png)

Nguồn: `evaluation/results_rag_generation_analysis_v1/analysis.json`; câu gốc, context, ảnh và request journal ở `results_rag_generation_pilot_v1`. Không gọi thêm API để thay câu trả lời điểm thấp.

Proxy hallucination theo context (tỷ lệ claim bị judge gắn unsupported trong số claim đã quyết định) là 0.054054 ở text-only và 0.024390 ở text+image. Vì các flag về thiếu bằng chứng có thể là lỗi judge, không diễn giải đây là tỷ lệ bịa thông tin đã được người xác nhận.

<!-- END_RESULTS_GENERATION -->

#### 2.6.3.2. Độ chính xác hệ gợi ý đa phương thức

<!-- RESULTS_RECSYS -->

| Mô hình Electronics | HR@10 mean | NDCG@10 mean |
|---|---:|---:|
| Pop | 0.046614 | 0.020457 |
| bm3 | 0.046778 | 0.019849 |
| graph_multimodal | 0.053811 | 0.023308 |
| graph_multimodal_gcl | 0.046614 | 0.024809 |
| graph_text_only | 0.056101 | 0.024557 |
| lightgcn | 0.053974 | 0.023521 |
| vbpr | 0.035492 | 0.016899 |

Nguồn: `evaluation/results_electronics_multimodal_v1/experiment.json`; 3 seed, chọn checkpoint bằng validation. Đây là kết quả thí nghiệm mới; không tự suy ra cải thiện đáng kể nếu chưa phân tích uncertainty.

<!-- END_RESULTS_RECSYS -->

Trên Electronics, thêm ảnh vào graph không cho cải thiện rõ ràng: chênh lệch HR@10 của graph multimodal trừ graph text là −0,002290, khoảng bootstrap 95% [−0,005725; 0,001145]. Thêm GCL vào graph multimodal cho chênh lệch HR@10 −0,007197 [−0,015865; 0,000818] và NDCG@10 +0,001501 [−0,002845; 0,005618]. Các khoảng này chứa 0; dữ liệu hiện tại chưa xác nhận giả thuyết ảnh/GCL giúp recommendation. VBPR thấp hơn LightGCN về HR@10, chênh lệch −0,018482 [−0,027641; −0,009973]. Đây là so sánh thăm dò theo user, có điều kiện trên ba seed đã train, chưa hiệu chỉnh nhiều phép so và không phản ánh bất định do chọn tập dữ liệu. Nguồn: `evaluation/results_electronics_analysis_v1/analysis.json`.

Kết quả điện thoại trước đó: Pop HR@10 ≈ 0,18421; LightGCN ≈ 0,11623; VBPR ≈ 0,23026; BM3 ≈ 0,25439; graph text ≈ 0,11842; graph multimodal ≈ 0,12719; GCL ≈ 0,15789. GCL tăng so graph cùng cấu hình nhưng chưa vượt baseline mạnh nhất. Khác biệt giữa hai tập nhắc rằng tác dụng của modality và objective phụ thuộc dữ liệu. Không chọn mô hình phục vụ bằng test chỉ vì một phương pháp đứng đầu bảng.

#### 2.6.3.3. Hiệu quả Co-Guiding RAG ↔ RecSys

<!-- RESULTS_CO_GUIDING -->

| Inference arm | Retrieval R@10 | Retrieval NDCG@10 | Feed HR@10 | Abstention |
|---|---:|---:|---:|---:|
| unguarded/decoupled | 0.355263 | 0.265861 | 0.000000 | 0.000000 |
| unguarded/rag_to_rec | 0.355263 | 0.265861 | 0.289474 | 0.000000 |
| unguarded/rec_to_rag | 0.355263 | 0.249767 | 0.000000 | 0.000000 |
| unguarded/coupled | 0.355263 | 0.249767 | 0.276316 | 0.000000 |
| guarded/decoupled | 0.276316 | 0.213331 | 0.000000 | 0.026316 |
| guarded/rag_to_rec | 0.276316 | 0.213331 | 0.236842 | 0.026316 |
| guarded/rec_to_rag | 0.276316 | 0.199872 | 0.000000 | 0.026316 |
| guarded/coupled | 0.276316 | 0.199872 | 0.236842 | 0.026316 |

Nguồn: `evaluation/results_electronics_coupling_v1/experiment.json`; seed 42 cố định, cùng query cache/weights, không generation. Parser mở rộng Electronics vẫn là heuristic; target unknown/violation được giữ trong artefact.

| Joint arm | RecSys HR@10 | RecSys NDCG@10 | Query HR@10 | Query NDCG@10 |
|---|---:|---:|---:|---:|
| gradient_decoupled | 0.043834 | 0.023244 | 0.004386 | 0.001462 |
| joint_retrieval | 0.037946 | 0.020229 | 0.000000 | 0.000000 |
| joint_bidirectional | 0.037455 | 0.019927 | 0.000000 | 0.000000 |

Nguồn: `evaluation/results_electronics_joint_v1/experiment.json`; cùng 3 seed và 100 epoch giữa các joint arm, tiêu chí validation tổng hợp. Không so như cùng checkpoint selection với bảng RecSys-only; query score không thay chất lượng câu trả lời.

<!-- END_RESULTS_CO_GUIDING -->

Chín checkpoint joint đã được tái dựng độc lập từ input frozen, vector xuất ra khớp tuyệt đối và query test ranks được tái lập. Gradient-decoupled có query HR@10 mean 0,004386; hai arm joint đều bằng 0. Trong khi đó, query HR@10 trên train của hai arm joint đạt 0,998355–1,0 tại checkpoint được chọn. Khoảng cách train/test cho thấy head hiện học thuộc mục tiêu huấn luyện và chưa tổng quát hóa; 32/38 target test cũng thiếu tương tác train. Không quy mọi lỗi cho riêng cold start: cả nhóm sáu warm target cũng có query HR@10 bằng 0 ở hai arm joint.

Cho query loss cập nhật graph làm giảm RecSys HR@10 so gradient-decoupled: joint-retrieval chênh lệch −0,005888, khoảng bootstrap 95% [−0,011286; −0,000818]; joint-bidirectional chênh lệch −0,006379 [−0,011613; −0,001472]. Các khoảng là thăm dò có điều kiện trên seed, chưa hiệu chỉnh nhiều phép so. Chưa có bằng chứng joint objective mang lại lợi ích; không bật head này làm mặc định phục vụ chỉ vì đã train xong. Hướng tiếp theo cần kiểm chứng bằng validation và cohort đánh giá mới, tránh chỉnh cấu hình lặp theo test đã xem.

Kiểm tra trùng văn bản query sau casefold và chuẩn hóa khoảng trắng ghi nhận 0/76 query validation và 0/76 query test xuất hiện trong 608 query train. Điều này loại được một dạng trùng literal đã gặp ở rule pilot, nhưng chưa loại trùng ngữ nghĩa hoặc dữ liệu pretraining. Nguồn: `evaluation/results_electronics_joint_analysis_v1/analysis.json`.

<!-- RESULTS_ANCHORED -->

Follow-up giữ nền ngữ nghĩa: **18 checkpoint được kiểm chứng**, chọn alpha chung **0.1** bằng validation rồi mới chấm chín run thuộc alpha đó. Test này đã được xem trong phát triển đợt trước.

| Arm | Rec HR@10 | Rec NDCG@10 | Query HR@10 | Query NDCG@10 |
|---|---:|---:|---:|---:|
| Frozen text | — | — | 0.276316 | 0.177600 |
| residual_detached | 0.043507 | 0.023997 | 0.254386 | 0.160551 |
| residual_joint | 0.045469 | 0.024986 | 0.197368 | 0.134504 |
| residual_bidirectional | 0.046614 | 0.025268 | 0.192982 | 0.133490 |

![Hình 2.3. Query retrieval sau khi chọn alpha bằng validation; đường gạch là frozen text.](research_figures/extensions/anchored_query_retrieval.png)

| Query comparison | Metric | Mean delta | Paired-user 95% interval |
|---|---|---:|---|
| residual_joint_minus_frozen_text | hr@10 | -0.078947 | [-0.140351; -0.030702] |
| residual_joint_minus_frozen_text | ndcg@10 | -0.043096 | [-0.072282; -0.019433] |
| residual_bidirectional_minus_frozen_text | hr@10 | -0.083333 | [-0.149123; -0.030702] |
| residual_bidirectional_minus_frozen_text | ndcg@10 | -0.044110 | [-0.074179; -0.019825] |

Khoảng theo 38 user query, có điều kiện trên ba seed, không hiệu chỉnh nhiều phép so. Cần so cả frozen text và detached control; tăng so query head ngẫu nhiên cũ chưa chứng minh joint đem lại lợi ích. Không bật mặc định phục vụ dựa trên test này. Nguồn: `evaluation/results_electronics_anchored_analysis_v1/analysis.json`.

<!-- END_RESULTS_ANCHORED -->

Validation chọn alpha 0,1 (composite mean 0,136793) thay vì 0,3 (0,087848). Head giữ nền không còn query test bằng 0 như head cũ, nhưng frozen text vẫn cao hơn: HR@10 0,276316 so detached 0,254386, joint 0,197368 và bidirectional 0,192982. Query HR của joint thấp hơn frozen text 0,078947, khoảng [−0,140351; −0,030702], và thấp hơn detached 0,057018 [−0,100877; −0,021930]. Không thể gán việc tăng so head ngẫu nhiên cũ thành lợi ích joint, vì phần điểm ngữ nghĩa frozen đã cung cấp năng lực truy hồi đáng kể.

RecSys HR của joint so detached tăng 0,001963 nhưng khoảng [−0,001963; 0,006052] chứa 0; chưa có bằng chứng tối ưu đồng thời hai nhiệm vụ. Việc giữ nền và giới hạn residual làm giảm suy sụp retrieval nhưng chưa giải quyết được giả thuyết Co-Guiding học kết hợp. Các head này được giữ ở trạng thái thí nghiệm, chưa thành mặc định phục vụ. Những thay đổi tiếp theo cần validation và dữ liệu/cohort xác nhận mới, không tiếp tục chỉnh cấu hình theo test này.

<!-- RESULTS_HISTORY -->

Đối chứng profile nội dung chọn beta chung **0.0** bằng validation, sau khi alpha anchored đã khóa. Không train lại encoder/graph. Frozen text có một run xác định, mỗi anchored arm trung bình ba seed.

| Ranker | HR beta=0 | HR beta chọn | NDCG beta=0 | NDCG beta chọn |
|---|---:|---:|---:|---:|
| frozen_text | 0.276316 | 0.276316 | 0.177600 | 0.177600 |
| residual_detached | 0.254386 | 0.254386 | 0.160551 | 0.160551 |
| residual_joint | 0.197368 | 0.197368 | 0.134504 | 0.134504 |
| residual_bidirectional | 0.192982 | 0.192982 | 0.133490 | 0.133490 |

Validation chọn beta=0, nên thiết lập được chọn giữ nguyên điểm không cộng prior. Đối chứng này chưa ủng hộ cộng mean-history prior đồng loạt cho mọi query; không suy ra mọi cách cá nhân hóa đều vô ích.

Profile chỉ từ item train của đúng user; validation/test không được bổ sung vào history. Các câu cùng user được macro-average; interval và mọi output ở artefact. Đây là proxy lịch sử review trong nghiên cứu, chưa là log người truy cập web, và chưa phải lợi ích joint training. Test đã được xem trong phát triển; không tuning beta theo test. Nguồn: `evaluation/results_electronics_history_guidance_v1/analysis.json`.

<!-- END_RESULTS_HISTORY -->

Đối chứng lịch sử chọn beta=0 với mean validation NDCG@10 0,247666; beta=0,1 đạt 0,242382 và beta=0,3 đạt 0,212426. Trong thiết lập áp dụng prior đồng loạt, lịch sử chưa giúp thêm so query hiện tại. Điều này phù hợp với việc phải tách ý định hiện tại và sở thích dài hạn, nhưng chưa xác định nguyên nhân thất bại của mọi cách xây profile hoặc phủ định cá nhân hóa. Không chuyển lịch sử review thành sở thích của khách truy cập mới.

Ở inference Electronics không guard, coupled tăng feed NDCG@10 từ 0 lên 0,215492 so với decoupled, nhưng giảm retrieval NDCG@10 từ 0,265861 xuống 0,249767. Chênh lệch retrieval là −0,016094, khoảng bootstrap 95% [−0,038172; −0,000301] trên 38 user. Đây là tìm lại target theo câu hỏi hiện tại, không chứng minh gợi ý dài hạn tốt hơn. Dùng riêng hướng RAG → Rec đạt feed HR@10 0,289474, còn coupled đạt 0,276316; vì vậy chưa có bằng chứng hai chiều phối hợp tốt hơn một chiều.

Bật guard ở arm decoupled làm retrieval Recall@10 giảm từ 0,355263 xuống 0,276316; có 4 query mà target thiếu dữ kiện kiểm tra, 6 query mà target bị parser coi là vi phạm, và tỷ lệ từ chối là 2/76. Các trạng thái này chưa được con người xác minh. Không diễn giải việc lọc mạnh là tự động tăng độ đúng thực tế hoặc giảm hallucination. Các khoảng thăm dò nằm trong `paired_test_ndcg10` của artefact coupling, cùng cohort mô phỏng và seed 42 cố định.

Trong connected query-joint cũ, cả ba arm có query test HR@10 = 0. Rule phone pilot có query HR@10 ≈ 0,8728 nhưng 294/304 câu eval trùng văn bản train; không dùng đó để tuyên bố tổng quát hóa hội thoại. Giữ những kết quả âm, không loại khỏi báo cáo để làm đẹp đóng góp.

### 2.6.4. Nghiên cứu triệt tiêu

#### 2.6.4.1. Vision Embedding vs. Text-only

So graph text với graph multimodal trên cùng split/config, và graph multimodal với GCL để không lẫn tác động ảnh với contrastive objective. Đối chiếu retrieval dense text/CLIP riêng; số đo này khác lợi ích ảnh trong recommendation.

<!-- RESULTS_SPARSITY -->

Thử nghiệm thiếu phản hồi giữ **5,813/10,080** cạnh train (57.67%), làm tròn lên theo từng user và giữ ít nhất một cạnh. Validation/test, ID và metadata không đổi. Mask cố định, không dùng nhãn giữ lại để chọn mask.

| Sparse view model | HR@10 | NDCG@10 |
|---|---:|---:|
| graph_multimodal | 0.038927 | 0.017236 |
| graph_multimodal_gcl | 0.044979 | 0.023147 |

Nguồn: `evaluation/results_electronics_sparse50_v1/experiment.json`; phân tích paired-user ở `results_electronics_sparsity_analysis_v1`. Đây là một mức missing-feedback, không phải bằng chứng giải quyết mọi độ thưa hay loại nhiễu xã hội thật.

<!-- END_RESULTS_SPARSITY -->

Trong phép thử một mask đầu, GCL trừ graph multimodal cho chênh lệch NDCG@10 +0,005912, khoảng bootstrap 95% [0,002301; 0,009559]; chênh lệch HR@10 +0,006052 có khoảng [−0,001145; 0,012594]. Khi làm thưa, graph multimodal giảm HR@10 0,014884 so full view, còn GCL giảm 0,001636. Phân tích ban đầu này gợi ý lợi ích về thứ hạng nhưng chưa kiểm định trực tiếp tương tác giữa phương pháp và mức thưa; đợt mở rộng bên dưới bổ sung phép so đó. Một mask, một tỷ lệ và ba seed chưa chứng minh tính bền trên mọi mức thiếu dữ liệu hoặc khả năng khử nhiễu xã hội. Nguồn: `evaluation/results_electronics_sparsity_analysis_v1/analysis.json`.

<!-- RESULTS_ROBUSTNESS -->

Mở rộng ba mức giữ train mục tiêu 25/50/75%, hai mask, ba seed/model: **36 run** trong bảng, gồm sáu run sparse50 cũ được tái sử dụng. Mọi cell giữ nguyên heldout/catalog, chọn checkpoint bằng validation. Tỷ lệ thực tế cao hơn tỷ lệ mục tiêu do làm tròn lên theo user.

| Giữ mục tiêu | Mask | Giữ thực tế | MM HR@10 | GCL HR@10 | MM NDCG@10 | GCL NDCG@10 |
|---|---|---:|---:|---:|---:|---:|
| 25% | 20261108 | 31.35% | 0.023553 | 0.032058 | 0.012014 | 0.015776 |
| 25% | 20261109 | 31.35% | 0.026660 | 0.030422 | 0.013471 | 0.014404 |
| 50% | 20261108 | 57.67% | 0.038927 | 0.044979 | 0.017236 | 0.023147 |
| 50% | 20261109 | 57.67% | 0.039254 | 0.039091 | 0.019345 | 0.018606 |
| 75% | 20261108 | 85.89% | 0.051685 | 0.043180 | 0.022804 | 0.021641 |
| 75% | 20261109 | 85.89% | 0.048741 | 0.041708 | 0.021681 | 0.021675 |

![Hình 2.4. Độ nhạy với lượng tương tác train; chấm nhỏ biểu diễn mean từng mask.](research_figures/extensions/feedback_robustness.png)

| Giữ mục tiêu | Metric | GCL minus MM | Paired-user 95% interval |
|---|---|---:|---|
| 25% | hr@10 | +0.006133 | [+0.002451; +0.009977] |
| 25% | ndcg@10 | +0.002347 | [+0.000483; +0.004268] |
| 50% | hr@10 | +0.002944 | [-0.002781; +0.008346] |
| 50% | ndcg@10 | +0.002586 | [-0.000532; +0.005616] |
| 75% | hr@10 | -0.007769 | [-0.015702; -0.000652] |
| 75% | ndcg@10 | -0.000584 | [-0.004694; +0.003221] |

Trung bình qua ba model seed và hai mask trước khi bootstrap user. Khoảng không bao phủ toàn bộ bất định từ mask/train data; các mức dùng chung heldout nên không phải quần thể test độc lập. Báo mọi cell, không lấy mask tốt nhất làm đại diện. Phép thử mất phản hồi chưa chứng minh khử nhiễu xã hội thật. Nguồn: `evaluation/results_electronics_robustness_analysis_v1/analysis.json`.

<!-- END_RESULTS_ROBUSTNESS -->

Kết quả mở rộng làm rõ giới hạn của phép thử đầu. Ở mức giữ mục tiêu 25% (thực tế 31,35%), HR@10 tăng từ 0,025106 lên 0,031240 khi thêm GCL; chênh lệch +0,006133, khoảng [0,002451; 0,009977]. NDCG@10 chênh lệch +0,002347 [0,000483; 0,004268]. Ở mức mục tiêu 50% (thực tế 57,67%), khoảng của cả HR và NDCG chứa 0 sau khi trung bình hai mask; tín hiệu NDCG ở một mask đầu không còn đủ để kết luận ổn định. Ở mức mục tiêu 75% (thực tế 85,89%), HR@10 của GCL thấp hơn graph multimodal: −0,007769 [−0,015702; −0,000652], còn NDCG chưa rõ khác biệt.

So với full view, chênh lệch lợi thế HR của GCL tăng +0,013330 [0,003844; 0,023227] ở mức mục tiêu 25%; đây là phép so chênh lệch của hai phương pháp giữa hai điều kiện, bổ sung phân tích mà phép thử một mask chưa có. Nó hỗ trợ giả thuyết GCL có ích hơn khi tương tác rất thưa trong thiết lập này, nhưng không chứng minh mọi mức thiếu dữ liệu hoặc mọi dạng nhiễu đều được xử lý. Mask giữa các mức không nhất thiết lồng nhau; khoảng vẫn có điều kiện trên hai mask/ba seed, chưa hiệu chỉnh nhiều phép so.

#### 2.6.4.2. Query Understanding và Reranking

Các arm guard/rewrite phone đã chạy, nhưng có hậu kiểm sau khi xem test. Khi đánh giá Co-Guiding mới, giữ query gốc/cached vectors và chỉ thay guard để tách tác động. Parser heuristic cần báo unknown/violation/case bị loại, đặc biệt khi mở từ phone sang Electronics.

#### 2.6.4.3. Decoupled vs. Joint

So bốn mode inference và ba gradient arm dưới cùng tiêu chí riêng. Control có query head được train, không dùng head ngẫu nhiên làm đối chứng yếu. Khác checkpoint selection phải công bố. Chưa có cải thiện thì không viết “đã tối ưu đồng thời” như kết luận đã chứng minh.

### 2.6.5. Phân tích định tính và phân tích lỗi

#### 2.6.5.1. Case Study

Hội thoại functional phone kiểm thay hãng, bổ sung dung lượng, tham chiếu kết quả trước và reset. Đây là 20 lượt kịch bản, không phải user study. VOGUE bổ sung first-seeker query người thật ngoài miền, chưa đo khả năng đối thoại nhiều lượt của agent. Không dùng ảnh catalog để chứng minh nhận biết tình trạng máy cũ từ bài đăng.

Các ví dụ dưới lấy từ artefact VOGUE đã chạy; thứ hạng là item đầu tiên thuộc tập lựa chọn cuối được công bố. Diễn giải nhu cầu bằng tiếng Việt là phần tóm tắt của báo cáo, không phải lời người dùng nguyên văn.

| Hội thoại VOGUE | Nhu cầu ở lượt seeker đầu | Rank BM25 | Rank CLIP | Rank hybrid |
|---|---|---:|---:|---:|
| 10 | Trang phục đẹp hơn thường ngày để ăn tối tại nhà bạn | 11 | 1 | 7 |
| 11 | Giày có thể mang ngoài trời | 23 | 9 | 11 |
| 13 | Trang phục phù hợp buổi đi hái táo | 17 | 21 | 29 |
| 15 | Trang phục đi làm ngày casual, thoải mái và không quá ngắn tay | 20 | 12 | 23 |

Hai ví dụ đầu cho thấy fusion có thể đưa lựa chọn gần hơn BM25; hai ví dụ sau cho thấy cũng có thể làm thứ hạng giảm. CLIP đứng đầu ở ví dụ 10 nhưng hybrid chỉ đạt rank 7, nên không coi fusion là luôn chọn đúng tín hiệu mạnh nhất. Các case được chọn để minh họa cả hai hướng, không đại diện toàn bộ 60 hội thoại và không chứng minh tác động nhân quả của ảnh. Nguồn: `evaluation/results_vogue_ir_v1/experiment.json`, dialogue_id 10/11/13/15; hệ chỉ nhìn first-seeker query, chưa thấy các sở thích xuất hiện về sau.

#### 2.6.5.2. Failure Cases và hạn chế

Các nhóm lỗi đã thấy gồm trường RAM nghi vấn, mục tiêu ít tương tác không được lấy lại, thiếu ảnh/thông số, query head overfit và API sinh/judge lỗi. Trong phone test, 119/152 user chỉ có một item train; chín mục tiêu ít phổ biến có HR@10 bằng 0 ở các model đã chạy. Đây là mô tả phân tầng, không chứng minh quan hệ nhân quả hoặc khả năng khử nhiễu xã hội.

First query mô phỏng có thể rất chung hoặc yêu cầu “giống các món đã mua”; đầu vào đó chưa luôn đủ để xác định một target cụ thể. Không ghép các lời user về sau vào query đầu để nâng điểm, vì transcript đã chứa danh sách gợi ý của trợ lý mô phỏng và phản hồi trên các ứng viên đó. Đánh giá agent nhiều lượt cần protocol tương tác riêng, không dùng trực tiếp transcript cố định như kết quả do agent hiện tại tạo ra. Ghi nhận cấu trúc dữ liệu tại `data_discovery/DIALOGUE_INPUT_LIMITS_2026_11_08.md`.

Electronics có 235 target test chưa có cạnh train, gồm 203 target support user và 32/38 target của nhóm có query. Trong thí nghiệm RecSys-only, cả sáu phương pháp và Pop đều có HR@10 bằng 0 ở nhóm 235 target này. Tỷ lệ cold target cao trong cohort hội thoại làm việc suy rộng điểm toàn bộ 2.038 user sang khả năng tư vấn trở nên thiếu căn cứ. Dù có metadata/ảnh của mọi item theo thiết lập transductive, các mô hình hiện tại vẫn chưa xử lý được nhóm này. Không được bổ sung tương tác test vào train để sửa điểm.

Có 118 item điện thoại có trường RAM cần kiểm tra; phép quarantine bỏ trường RAM cấu trúc của 117 item không cải thiện HR rõ ràng, khoảng tin cậy chênh lệch chứa 0. Không tự sửa dữ liệu RAM gốc bằng giá trị đoán từ storage hay đa số metadata lặp.

### 2.6.6. Đánh giá độ trễ và chi phí tính toán

CPU microbenchmark phone đo từng pha: tìm kiếm với query vector có sẵn có trung vị 3,746 ms và p95 bằng 5,073 ms; mã hóa query MiniLM có trung vị 22,587 ms và p95 bằng 30,821 ms; mã hóa query CLIP có trung vị 29,806 ms và p95 bằng 57,966 ms. Model load báo riêng. Không cộng p95 các pha hoặc gọi tổng trung vị là latency end-to-end. Chưa đo tải web đồng thời, generation hoặc GPU latency.

Trong 18 run RecSys chính Electronics, peak process RSS được ghi từ 358,879 đến 445,836 MiB; sáu run sparse từ 336,988 đến 351,441 MiB. Đây là bộ nhớ tiến trình train với feature đã encode và graph nhỏ, không phải tổng RAM hệ điều hành, đỉnh bộ nhớ lúc nạp encoder hoặc yêu cầu cho toàn bộ Amazon. Việc train CPU thành công chứng minh cấu hình thí nghiệm này không bắt buộc GPU; không suy rộng sang fine-tune encoder hoặc LLM lớn. Bảng hiệu năng báo trung bình qua seed; độ lệch chuẩn, epoch được chọn và thời gian từng run được giữ trong `experiment.json` để đối chiếu.

<!-- RESULTS_LATENCY -->

Microbenchmark Electronics với 12 query validation được chọn theo ID cố định, CPU hai threads, từng pha một sau khi train dừng. Search/anchored có bốn vòng đo sau một vòng warmup; encode có một query warmup và 12 query đo.

| Pha | Số mẫu | Trung vị ms | p95 ms |
|---|---:|---:|---:|
| search | 48 | 41.406 | 57.405 |
| text | 12 | 33.823 | 44.646 |
| clip | 12 | 54.807 | 79.082 |
| anchored | 48 | 2.935 | 4.139 |

Search dùng query vectors cached; text/clip đo encode thật và tách model load. Anchored dùng item vectors đã export, chưa tính graph refresh, guard, web transport hoặc generation. Không cộng các p95 thành latency tổng; không dùng làm số đo tải đồng thời/SLA. Nguồn: `evaluation/results_electronics_latency_v1`.

<!-- END_RESULTS_LATENCY -->

Cosine trực tiếp có chi phí xấp xỉ O(Nd), sắp xếp đầy đủ O(N log N); sparse propagation có chi phí O(L|E|d) mỗi lượt forward, và GCL InfoNCE có chi phí O(B²d) trên tập node được giới hạn. Không suy rằng giảm batch giải quyết mọi chi phí graph đầy đủ. Thời gian/RSS cụ thể lấy từ run artefact; bộ đếm training hiện có gồm cả validation và lưu checkpoint. Các job CPU có thể chạy đồng thời trong môi trường phát triển nên chưa dùng số đó để kết luận phương pháp nào nhanh hơn trong benchmark kiểm soát. Không gọi tổng chi phí bằng 0 chỉ vì không dùng API.

# TÀI LIỆU THAM KHẢO

Danh mục dưới dẫn bản arXiv/nguồn chính thức đã đối chiếu ngày 08/11/2026. Năm arXiv có thể khác năm hội nghị; ghi chú được giữ khi nguồn xác nhận. File [references.bib](references.bib) có thể nhập vào công cụ quản lý tài liệu; một số danh sách tác giả được viết gọn “và cộng sự”. Cần áp dụng thống nhất style trích dẫn của trường trước khi nộp.

[R1] N. Reimers và I. Gurevych (2019). [Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks](https://arxiv.org/abs/1908.10084). EMNLP 2019; arXiv:1908.10084.

[R2] A. Radford và cộng sự (2021). [Learning Transferable Visual Models From Natural Language Supervision](https://arxiv.org/abs/2103.00020). arXiv:2103.00020.

[R3] X. He và cộng sự (2020). [LightGCN: Simplifying and Powering Graph Convolution Network for Recommendation](https://arxiv.org/abs/2002.02126). SIGIR; arXiv:2002.02126.

[R4] R. He và J. McAuley (2015; AAAI 2016). [VBPR: Visual Bayesian Personalized Ranking from Implicit Feedback](https://arxiv.org/abs/1510.01784). arXiv:1510.01784.

[R5] J. Wu và cộng sự (2020; sửa 2021). [Self-supervised Graph Learning for Recommendation](https://arxiv.org/abs/2010.10783). SIGIR 2021; arXiv:2010.10783.

[R6] X. Zhou và cộng sự (2022; sửa 2023). [Bootstrap Latent Representations for Multi-modal Recommendation](https://arxiv.org/abs/2207.05969). WWW 2023; arXiv:2207.05969.

[R7] M. Faysse và cộng sự (2024; ICLR 2025). [ColPali: Efficient Document Retrieval with Vision Language Models](https://arxiv.org/abs/2407.01449). arXiv:2407.01449.

[R8] S. Yu và cộng sự (2024). [VisRAG: Vision-based Retrieval-augmented Generation on Multi-modality Documents](https://arxiv.org/abs/2410.10594). arXiv:2410.10594.

[R9] J. Cho và cộng sự (2024). [M3DocRAG: Multi-modal Retrieval is What You Need for Multi-page Multi-document Understanding](https://arxiv.org/abs/2411.04952). arXiv:2411.04952.

[R10] L. Mei, S. Mo, Z. Yang và C. Chen (2025). [A Survey of Multimodal Retrieval-Augmented Generation](https://arxiv.org/abs/2504.08748). arXiv:2504.08748.

[R11] Y. Li và cộng sự (2026). [Robust Multimodal Recommendation via Graph Retrieval-Enhanced Modality Completion](https://arxiv.org/abs/2605.00670). Preprint; arXiv:2605.00670.

[R12] Y. Shen và cộng sự (2026). [VISOR: Agentic Visual Retrieval-Augmented Generation via Iterative Search and Over-horizon Reasoning](https://arxiv.org/abs/2604.09508). arXiv:2604.09508.

[R13] McAuley Lab. [Amazon Reviews 2023](https://amazon-reviews-2023.github.io/), [giao thức 5-core](https://amazon-reviews-2023.github.io/data_processing/5core.html). Archive Electronics và hash được ghi trong manifest.

[R14] SWAP/UNIBA. [ecommerce-user-sim](https://huggingface.co/datasets/swap-uniba/ecommerce-user-sim), revision `0a6b4d65370916b9e70b4590eb39c897376e0d83`.

[R15] D3Mlab. [VOGUE](https://github.com/D3Mlab/vogue), revision `68edb8e1ac43f3718844e00a0f40f4f10173b24b`.

[R16] D. Mahata và cộng sự (2026). [MIDR: Enrichment-Augmented Indexing for Multimodal Document Retrieval](https://arxiv.org/abs/2609.01316v1). Preprint v1; arXiv:2609.01316.

# PHỤ LỤC CÀI ĐẶT VÀ NGUỒN THỰC NGHIỆM

Mã nằm ở [thư mục scripts](../scripts/), kiểm thử ở [tests](../tests/), split tại `rag/external_datasets/benchmarks/`, feature/cache tại `rag/.cache/`, kết quả/snapshot tại `rag/evaluation/`. Gói review cục bộ `electronics_research_review_2026_11_08_v2.zip` kèm mã, bản thảo và snapshot kết quả; dữ liệu lớn/encoder được chuẩn bị riêng theo hướng dẫn tái lập. URL repository online chưa được chủ dự án cung cấp; thư mục mã và gói đính kèm là nguồn để review hiện tại. File gốc SVG/drawio, source plotting và BibTeX được giữ để chỉnh sửa.

Các lệnh train/encode phải trỏ rõ split/features/output mới; không chạy default phone rồi ghi thành Electronics. Checkpoint chọn bằng validation, kiểm hash/source/config và tái dựng export. Môi trường mới tạo lại, không resume CPU sang CUDA như cùng một run. Lệnh tái lập riêng cho Electronics, sparse ablation, VOGUE và xuất Word ở [ELECTRONICS_REPRODUCTION.md](ELECTRONICS_REPRODUCTION.md); hướng dẫn tổng quát tại [OFFLINE_WORKFLOW.md](OFFLINE_WORKFLOW.md).

Tham khảo bổ sung và công thức chi tiết: [CONNECTED_MULTIMODAL_METHOD.md](CONNECTED_MULTIMODAL_METHOD.md), [CONVERSATIONAL_JOINT_METHOD.md](CONVERSATIONAL_JOINT_METHOD.md), [HANDSET_RAG_EVALUATION.md](HANDSET_RAG_EVALUATION.md). Nội dung cần tiếp tục được biên tập theo chuẩn trích dẫn của trường trước khi nộp.
