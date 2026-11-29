-- Tìm người theo tên (không dấu): ILIKE '%...%' trên đúng biểu thức này dùng được index trigram.
CREATE INDEX idx_users_name_trgm ON users USING GIN (unaccent_immutable(full_name) gin_trgm_ops)
  WHERE status = 'ACTIVE' AND deleted_at IS NULL;

-- Gợi ý theo dõi "cùng khu vực": so khớp khu vực đã chuẩn hóa (bỏ dấu, chữ thường, bỏ khoảng trắng hai đầu).
CREATE INDEX idx_users_area ON users (lower(unaccent_immutable(btrim(location))), id DESC)
  WHERE status = 'ACTIVE' AND deleted_at IS NULL AND location IS NOT NULL;
