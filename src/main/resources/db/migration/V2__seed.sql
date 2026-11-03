-- Dữ liệu khởi tạo. Tài khoản Admin được tạo bởi AdminSeeder (ApplicationRunner) từ biến môi trường.

INSERT INTO categories (name, slug) VALUES
  ('Điện thoại', 'dien-thoai'),
  ('Laptop', 'laptop'),
  ('Máy tính bảng', 'may-tinh-bang'),
  ('Phụ kiện', 'phu-kien'),
  ('Đồng hồ thông minh', 'dong-ho-thong-minh');

INSERT INTO brands (name) VALUES
  ('Apple'), ('Samsung'), ('Xiaomi'), ('OPPO'), ('Dell'), ('HP'), ('Lenovo'), ('ASUS');

INSERT INTO product_models (brand_id, category_id, name, release_year)
SELECT b.id, c.id, m.name, m.release_year
FROM (VALUES
  ('Apple',   'dien-thoai',          'iPhone 13 Pro',       2021),
  ('Apple',   'dien-thoai',          'iPhone 14',           2022),
  ('Apple',   'laptop',              'MacBook Air M1',      2020),
  ('Apple',   'may-tinh-bang',       'iPad Air 5',          2022),
  ('Apple',   'dong-ho-thong-minh',  'Apple Watch Series 8', 2022),
  ('Samsung', 'dien-thoai',          'Galaxy S23',          2023),
  ('Samsung', 'dien-thoai',          'Galaxy A54',          2023),
  ('Samsung', 'may-tinh-bang',       'Galaxy Tab S8',       2022),
  ('Xiaomi',  'dien-thoai',          'Redmi Note 12',       2023),
  ('OPPO',    'dien-thoai',          'Reno8 T',             2023),
  ('Dell',    'laptop',              'XPS 13 9310',         2021),
  ('HP',      'laptop',              'EliteBook 840 G8',    2021),
  ('Lenovo',  'laptop',              'ThinkPad T14 Gen 2',  2021),
  ('ASUS',    'laptop',              'ZenBook 14 UX425',    2020)
) AS m(brand, category, name, release_year)
JOIN brands b ON b.name = m.brand
JOIN categories c ON c.slug = m.category;
