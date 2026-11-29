-- Thả tim bài đăng (chỉ bài, không áp dụng cho bình luận). Mỗi người tối đa một tim trên một bài.
CREATE TABLE post_reactions (
  post_id     BIGINT      NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
  user_id     BIGINT      NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  type        VARCHAR(20) NOT NULL DEFAULT 'heart' CHECK (type IN ('heart')),
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (post_id, user_id)
);
-- Danh sách người thả tim, mới nhất trước (keyset cursor)
CREATE INDEX idx_post_reactions_post_created ON post_reactions (post_id, created_at DESC, user_id DESC);
-- Phục vụ ON DELETE CASCADE từ users
CREATE INDEX idx_post_reactions_user ON post_reactions (user_id);

ALTER TABLE posts ADD COLUMN reaction_count INT NOT NULL DEFAULT 0;

-- Bộ đếm do trigger duy trì: cùng transaction, chỉ khi thực sự thêm/xóa dòng (ON CONFLICT DO NOTHING không kích hoạt),
-- kể cả khi dòng bị xóa theo ON DELETE CASCADE. Không đụng tới posts.updated_at.
CREATE FUNCTION sync_post_reaction_count() RETURNS trigger
  LANGUAGE plpgsql AS $$
BEGIN
  IF TG_OP = 'INSERT' THEN
    UPDATE posts SET reaction_count = reaction_count + 1 WHERE id = NEW.post_id;
  ELSE
    UPDATE posts SET reaction_count = reaction_count - 1 WHERE id = OLD.post_id;
  END IF;
  RETURN NULL;
END $$;

CREATE TRIGGER trg_post_reactions_count
  AFTER INSERT OR DELETE ON post_reactions
  FOR EACH ROW EXECUTE FUNCTION sync_post_reaction_count();
