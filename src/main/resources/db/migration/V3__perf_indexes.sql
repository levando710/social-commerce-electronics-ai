-- Bổ sung sau khi đo EXPLAIN với dữ liệu perf (docs/PERFORMANCE.md):
-- tìm kiếm không có q, sắp theo giá (POST-08 sort=price_asc|price_desc) cần index có thứ tự giá
-- để LIMIT dừng sớm thay vì sort toàn bộ bài khớp điều kiện.
CREATE INDEX IF NOT EXISTS idx_posts_available_price
  ON posts (price, id) WHERE deleted_at IS NULL AND status = 'AVAILABLE';
