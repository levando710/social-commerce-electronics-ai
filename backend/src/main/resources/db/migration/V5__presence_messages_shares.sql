-- Trạng thái hoạt động: thời điểm gần nhất người dùng có kết nối realtime (vào / rời đi).
ALTER TABLE users ADD COLUMN last_seen_at TIMESTAMPTZ;

-- Tin nhắn tự hủy: hết hạn thì ẩn nội dung với cả hai bên, job xóa hẳn nội dung khỏi DB.
ALTER TABLE messages ADD COLUMN expires_at TIMESTAMPTZ;
CREATE INDEX idx_messages_expiring ON messages (expires_at)
  WHERE expires_at IS NOT NULL AND (content IS NOT NULL OR image_url IS NOT NULL OR post_id IS NOT NULL);

-- Chia sẻ bài đăng lên trang cá nhân hoặc vào nhóm (bài gốc vẫn theo quy tắc quyền xem 5.4).
CREATE TABLE post_shares (
  id          BIGSERIAL PRIMARY KEY,
  user_id     BIGINT        NOT NULL REFERENCES users(id),
  post_id     BIGINT        NOT NULL REFERENCES posts(id),
  group_id    BIGINT REFERENCES groups(id),               -- NULL = trang cá nhân
  caption     VARCHAR(1000),
  visibility  VARCHAR(20)   NOT NULL DEFAULT 'PUBLIC' CHECK (visibility IN ('PUBLIC','FRIENDS')),
  created_at  TIMESTAMPTZ   NOT NULL DEFAULT now(),
  deleted_at  TIMESTAMPTZ
);
CREATE INDEX idx_shares_feed ON post_shares (created_at DESC, id) WHERE deleted_at IS NULL;
CREATE INDEX idx_shares_user ON post_shares (user_id, created_at DESC) WHERE deleted_at IS NULL;
CREATE INDEX idx_shares_group ON post_shares (group_id, created_at DESC) WHERE group_id IS NOT NULL AND deleted_at IS NULL;
CREATE INDEX idx_shares_post ON post_shares (post_id);
