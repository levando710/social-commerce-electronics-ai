-- Người mua do chủ bài chọn khi đánh dấu "Đã bán" (không bắt buộc). Mỗi bài tối đa một người mua.
-- Dữ liệu này chỉ được ghi lại để sau này có thể huấn luyện; gợi ý hiện tại chưa dùng.
CREATE TABLE post_sales (
  post_id    BIGINT      PRIMARY KEY REFERENCES posts(id),
  buyer_id   BIGINT      NOT NULL REFERENCES users(id),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_post_sales_buyer ON post_sales (buyer_id);
