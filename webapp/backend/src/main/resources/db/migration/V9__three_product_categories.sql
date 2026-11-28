-- Sàn chỉ còn ba ngành hàng: điện thoại, laptop, tai nghe.
-- Bài thuộc ngành hàng bỏ đi được xoá mềm (deleted_at), dữ liệu vẫn còn trong bảng.

UPDATE posts SET deleted_at = now(), updated_at = now()
WHERE deleted_at IS NULL
  AND category_id IN (SELECT id FROM categories WHERE slug IN ('may-tinh-bang', 'phu-kien', 'dong-ho-thong-minh'));

UPDATE product_models SET is_active = FALSE
WHERE category_id IN (SELECT id FROM categories WHERE slug IN ('may-tinh-bang', 'phu-kien', 'dong-ho-thong-minh'));

UPDATE categories SET is_active = FALSE, updated_at = now()
WHERE slug IN ('may-tinh-bang', 'phu-kien', 'dong-ho-thong-minh');

-- Hãng còn thiếu, chủ yếu là tai nghe; "Khác" cho hãng không có trong danh sách.
INSERT INTO brands (name) VALUES
  ('Sony'), ('JBL'), ('Sennheiser'), ('Bose'), ('Anker'), ('Skullcandy'), ('Philips'),
  ('Motorola'), ('Acer'), ('MSI'), ('Khác')
ON CONFLICT DO NOTHING;

INSERT INTO product_models (brand_id, category_id, name, release_year)
SELECT b.id, c.id, m.name, m.release_year
FROM (VALUES
  ('Apple',   'AirPods Pro 2',     2022),
  ('Sony',    'WH-1000XM5',        2022),
  ('JBL',     'Tune 510BT',        2021),
  ('Samsung', 'Galaxy Buds2 Pro',  2022)
) AS m(brand, name, release_year)
JOIN brands b ON b.name = m.brand
JOIN categories c ON c.slug = 'tai-nghe'
ON CONFLICT DO NOTHING;
