# Nguồn và điều kiện sử dụng thành phần bên ngoài

Mã nguồn, mô hình, thư viện và dữ liệu của bên thứ ba giữ điều kiện cấp phép riêng của tác giả. Mục đích học tập không tự thay đổi các điều kiện đó.

Các nguồn chính: [Amazon Reviews 2023](https://amazon-reviews-2023.github.io/), [SWAP/UNIBA ecommerce-user-sim](https://huggingface.co/datasets/swap-uniba/ecommerce-user-sim), [VOGUE](https://github.com/D3Mlab/vogue), [MIND](https://github.com/msnews/MIND) (bản sao trên Hugging Face theo điều khoản của chủ sở hữu), [Sentence Transformers](https://www.sbert.net/), [CLIP](https://github.com/openai/CLIP), PyTorch, CatBoost và các dependency trong requirements. Revision dữ liệu/encoder được ghi trong manifest của thực nghiệm.

Nền mạng xã hội thương mại trong `webapp/` (xác thực, bài đăng, bảng tin, nhóm, nhắn tin, quản trị) phát triển từ [TechMarket](https://github.com/mjcpj1811/techmarket) của tài khoản `mjcpj1811`; lịch sử commit gốc đến `33a5765` được giữ nguyên trong kho này. Kho gốc chưa công bố giấy phép. Phần tích hợp tư vấn, gợi ý và gợi ý giá được thêm sau đó.

Mô hình gợi ý giá của nền tảng học từ tin rao công khai của Chợ Tốt, trang có tuyên bố `ai-train=no`; dữ liệu và mô hình không được phân phối.

Repository không phân phối lại toàn bộ dataset, trọng số encoder, khóa API hay dữ liệu tin đăng. Giấy phép cho phần mã do tác giả dự án viết chưa được công bố; tệp này không cấp thêm quyền phân phối thay tác giả.
