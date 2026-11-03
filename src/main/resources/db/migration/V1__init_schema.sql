CREATE EXTENSION IF NOT EXISTS unaccent;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- unaccent() không IMMUTABLE nên không dùng trực tiếp trong cột GENERATED / index được
CREATE OR REPLACE FUNCTION unaccent_immutable(text) RETURNS text
  LANGUAGE sql IMMUTABLE PARALLEL SAFE STRICT
  AS $$ SELECT public.unaccent('public.unaccent'::regdictionary, $1) $$;

-- ===== USERS & AUTH =====
CREATE TABLE users (
  id                  BIGSERIAL PRIMARY KEY,
  email               VARCHAR(255) NOT NULL,
  password_hash       VARCHAR(255) NOT NULL,
  full_name           VARCHAR(100) NOT NULL,
  avatar_url          VARCHAR(500),
  cover_url           VARCHAR(500),
  bio                 VARCHAR(500),
  phone               VARCHAR(20),
  location            VARCHAR(100),
  role                VARCHAR(20)  NOT NULL DEFAULT 'MEMBER' CHECK (role IN ('MEMBER','ADMIN')),
  status              VARCHAR(20)  NOT NULL DEFAULT 'PENDING_VERIFY' CHECK (status IN ('PENDING_VERIFY','ACTIVE','LOCKED')),
  locked_reason       VARCHAR(500),
  locked_until        TIMESTAMPTZ,
  failed_login_count  INT          NOT NULL DEFAULT 0,
  login_locked_until  TIMESTAMPTZ,
  rating_avg          NUMERIC(2,1) NOT NULL DEFAULT 0,
  rating_count        INT          NOT NULL DEFAULT 0,
  created_at          TIMESTAMPTZ  NOT NULL DEFAULT now(),
  updated_at          TIMESTAMPTZ  NOT NULL DEFAULT now(),
  deleted_at          TIMESTAMPTZ
);
CREATE UNIQUE INDEX uq_users_email ON users (lower(email));
CREATE INDEX idx_users_status ON users (status);

CREATE TABLE refresh_tokens (
  id              BIGSERIAL PRIMARY KEY,
  user_id         BIGINT       NOT NULL REFERENCES users(id),
  token_hash      VARCHAR(255) NOT NULL UNIQUE,
  family_id       UUID         NOT NULL,
  device_info     VARCHAR(255),
  ip_address      VARCHAR(45),
  expires_at      TIMESTAMPTZ  NOT NULL,
  revoked_at      TIMESTAMPTZ,
  revoked_reason  VARCHAR(20) CHECK (revoked_reason IN ('ROTATED','LOGOUT','REUSE_DETECTED','PASSWORD_CHANGED','PASSWORD_RESET','ADMIN_LOCK')),
  replaced_by_id  BIGINT REFERENCES refresh_tokens(id),
  created_at      TIMESTAMPTZ  NOT NULL DEFAULT now()
);
CREATE INDEX idx_refresh_tokens_user ON refresh_tokens (user_id) WHERE revoked_at IS NULL;
CREATE INDEX idx_refresh_tokens_family ON refresh_tokens (family_id);

CREATE TABLE otp_codes (
  id          BIGSERIAL PRIMARY KEY,
  user_id     BIGINT       NOT NULL REFERENCES users(id),
  purpose     VARCHAR(30)  NOT NULL CHECK (purpose IN ('VERIFY_EMAIL','RESET_PASSWORD')),
  code_hash   VARCHAR(255) NOT NULL,
  attempts    INT          NOT NULL DEFAULT 0,
  expires_at  TIMESTAMPTZ  NOT NULL,
  used_at     TIMESTAMPTZ,
  created_at  TIMESTAMPTZ  NOT NULL DEFAULT now()
);
CREATE INDEX idx_otp_user_purpose ON otp_codes (user_id, purpose, created_at DESC);

CREATE TABLE user_lock_history (
  id            BIGSERIAL PRIMARY KEY,
  user_id       BIGINT       NOT NULL REFERENCES users(id),
  action        VARCHAR(10)  NOT NULL CHECK (action IN ('LOCK','UNLOCK')),
  reason        VARCHAR(500),
  locked_until  TIMESTAMPTZ,
  source        VARCHAR(20)  NOT NULL CHECK (source IN ('MANUAL','REPORT','AUTO_EXPIRE')),
  report_id     BIGINT,
  performed_by  BIGINT REFERENCES users(id),
  created_at    TIMESTAMPTZ  NOT NULL DEFAULT now()
);
CREATE INDEX idx_lock_history_user ON user_lock_history (user_id, created_at DESC);

CREATE TABLE uploaded_files (
  id          BIGSERIAL PRIMARY KEY,
  owner_id    BIGINT       NOT NULL REFERENCES users(id),
  purpose     VARCHAR(20)  NOT NULL CHECK (purpose IN ('POST','REPORT','AVATAR','COVER','GROUP','MESSAGE')),
  url         VARCHAR(500) NOT NULL UNIQUE,
  storage_key VARCHAR(500) NOT NULL,
  mime_type   VARCHAR(50)  NOT NULL,
  size_bytes  BIGINT       NOT NULL,
  width       INT,
  height      INT,
  thumbnail_url VARCHAR(500),
  thumbnail_key VARCHAR(500),
  created_at  TIMESTAMPTZ  NOT NULL DEFAULT now()
);
CREATE INDEX idx_uploaded_files_owner ON uploaded_files (owner_id, created_at DESC);

-- ===== CATALOG =====
CREATE TABLE categories (
  id         BIGSERIAL PRIMARY KEY,
  name       VARCHAR(100) NOT NULL,
  slug       VARCHAR(100) NOT NULL UNIQUE,
  parent_id  BIGINT REFERENCES categories(id),
  is_active  BOOLEAN      NOT NULL DEFAULT TRUE,
  created_at TIMESTAMPTZ  NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ  NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX uq_categories_parent_name ON categories (COALESCE(parent_id, 0), lower(name));

CREATE TABLE brands (
  id         BIGSERIAL PRIMARY KEY,
  name       VARCHAR(100) NOT NULL,
  logo_url   VARCHAR(500),
  is_active  BOOLEAN      NOT NULL DEFAULT TRUE,
  created_at TIMESTAMPTZ  NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ  NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX uq_brands_name ON brands (lower(name));

CREATE TABLE product_models (
  id            BIGSERIAL PRIMARY KEY,
  brand_id      BIGINT       NOT NULL REFERENCES brands(id),
  category_id   BIGINT       NOT NULL REFERENCES categories(id),
  name          VARCHAR(150) NOT NULL,
  release_year  SMALLINT,
  is_active     BOOLEAN      NOT NULL DEFAULT TRUE,
  created_at    TIMESTAMPTZ  NOT NULL DEFAULT now(),
  updated_at    TIMESTAMPTZ  NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX uq_models_brand_name ON product_models (brand_id, lower(name));

-- ===== GROUPS =====
CREATE TABLE groups (
  id            BIGSERIAL PRIMARY KEY,
  name          VARCHAR(100)  NOT NULL,
  description   VARCHAR(1000),
  cover_url     VARCHAR(500),
  privacy       VARCHAR(20)   NOT NULL DEFAULT 'PUBLIC' CHECK (privacy IN ('PUBLIC','PRIVATE')),
  auto_approve  BOOLEAN       NOT NULL,
  owner_id      BIGINT        NOT NULL REFERENCES users(id),
  member_count  INT           NOT NULL DEFAULT 1,
  status        VARCHAR(20)   NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE','LOCKED')),
  created_at    TIMESTAMPTZ   NOT NULL DEFAULT now(),
  updated_at    TIMESTAMPTZ   NOT NULL DEFAULT now(),
  deleted_at    TIMESTAMPTZ
);
CREATE INDEX idx_groups_name_trgm ON groups USING GIN (lower(name) gin_trgm_ops);

CREATE TABLE group_members (
  group_id   BIGINT      NOT NULL REFERENCES groups(id),
  user_id    BIGINT      NOT NULL REFERENCES users(id),
  role       VARCHAR(20) NOT NULL DEFAULT 'MEMBER' CHECK (role IN ('OWNER','ADMIN','MEMBER')),
  joined_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (group_id, user_id)
);
CREATE INDEX idx_group_members_user ON group_members (user_id);

CREATE TABLE group_join_requests (
  id           BIGSERIAL PRIMARY KEY,
  group_id     BIGINT       NOT NULL REFERENCES groups(id),
  user_id      BIGINT       NOT NULL REFERENCES users(id),
  message      VARCHAR(300),
  status       VARCHAR(20)  NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING','APPROVED','REJECTED','CANCELLED')),
  reviewed_by  BIGINT REFERENCES users(id),
  reviewed_at  TIMESTAMPTZ,
  created_at   TIMESTAMPTZ  NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX uq_join_request_pending ON group_join_requests (group_id, user_id) WHERE status = 'PENDING';

CREATE TABLE group_bans (
  group_id   BIGINT       NOT NULL REFERENCES groups(id),
  user_id    BIGINT       NOT NULL REFERENCES users(id),
  banned_by  BIGINT       NOT NULL REFERENCES users(id),
  reason     VARCHAR(300),
  created_at TIMESTAMPTZ  NOT NULL DEFAULT now(),
  PRIMARY KEY (group_id, user_id)
);

-- ===== POSTS =====
CREATE TABLE posts (
  id                  BIGSERIAL PRIMARY KEY,
  author_id           BIGINT       NOT NULL REFERENCES users(id),
  group_id            BIGINT REFERENCES groups(id),
  category_id         BIGINT       NOT NULL REFERENCES categories(id),
  brand_id            BIGINT       NOT NULL REFERENCES brands(id),
  model_id            BIGINT REFERENCES product_models(id),
  title               VARCHAR(200) NOT NULL,
  description         TEXT,
  price               BIGINT       NOT NULL CHECK (price > 0),
  condition           VARCHAR(20)  NOT NULL CHECK (condition IN ('NEW','LIKE_NEW','GOOD','FAIR','POOR')),
  condition_percent   SMALLINT CHECK (condition_percent BETWEEN 0 AND 100),
  specs               JSONB        NOT NULL DEFAULT '{}',
  accessories         VARCHAR(500),
  location            VARCHAR(100),
  visibility          VARCHAR(20)  NOT NULL DEFAULT 'PUBLIC' CHECK (visibility IN ('PUBLIC','FRIENDS')),
  status              VARCHAR(20)  NOT NULL DEFAULT 'AVAILABLE' CHECK (status IN ('AVAILABLE','SOLD','HIDDEN','REMOVED')),
  suggested_price_min BIGINT,
  suggested_price_max BIGINT,
  view_count          INT          NOT NULL DEFAULT 0,
  comment_count       INT          NOT NULL DEFAULT 0,
  save_count          INT          NOT NULL DEFAULT 0,
  search_vector       TSVECTOR GENERATED ALWAYS AS (
                        to_tsvector('simple', unaccent_immutable(coalesce(title,'') || ' ' || coalesce(description,'')))
                      ) STORED,
  created_at          TIMESTAMPTZ  NOT NULL DEFAULT now(),
  updated_at          TIMESTAMPTZ  NOT NULL DEFAULT now(),
  deleted_at          TIMESTAMPTZ
);
CREATE INDEX idx_posts_status_created ON posts (status, created_at DESC, id DESC) WHERE deleted_at IS NULL;
CREATE INDEX idx_posts_feed ON posts (created_at DESC, id DESC) WHERE deleted_at IS NULL AND status = 'AVAILABLE';
CREATE INDEX idx_posts_author_status ON posts (author_id, status, created_at DESC) WHERE deleted_at IS NULL;
CREATE INDEX idx_posts_cat_brand_price ON posts (category_id, brand_id, price) WHERE deleted_at IS NULL;
CREATE INDEX idx_posts_author_created ON posts (author_id, created_at DESC);
CREATE INDEX idx_posts_group_created ON posts (group_id, created_at DESC) WHERE group_id IS NOT NULL;
CREATE INDEX idx_posts_specs ON posts USING GIN (specs);
CREATE INDEX idx_posts_search ON posts USING GIN (search_vector);

CREATE TABLE post_images (
  id          BIGSERIAL PRIMARY KEY,
  post_id     BIGINT       NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
  url           VARCHAR(500) NOT NULL,
  thumbnail_url VARCHAR(500) NOT NULL,
  sort_order    SMALLINT     NOT NULL,
  UNIQUE (post_id, sort_order)
);

-- ===== SOCIAL =====
CREATE TABLE comments (
  id          BIGSERIAL PRIMARY KEY,
  post_id     BIGINT        NOT NULL REFERENCES posts(id),
  user_id     BIGINT        NOT NULL REFERENCES users(id),
  parent_id   BIGINT REFERENCES comments(id),
  content     VARCHAR(1000) NOT NULL,
  created_at  TIMESTAMPTZ   NOT NULL DEFAULT now(),
  updated_at  TIMESTAMPTZ   NOT NULL DEFAULT now(),
  deleted_at  TIMESTAMPTZ
);
CREATE INDEX idx_comments_post ON comments (post_id, parent_id, created_at);

CREATE TABLE saved_posts (
  user_id     BIGINT      NOT NULL REFERENCES users(id),
  post_id     BIGINT      NOT NULL REFERENCES posts(id),
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (user_id, post_id)
);

CREATE TABLE follows (
  follower_id   BIGINT      NOT NULL REFERENCES users(id),
  following_id  BIGINT      NOT NULL REFERENCES users(id),
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (follower_id, following_id),
  CHECK (follower_id <> following_id)
);
CREATE INDEX idx_follows_following ON follows (following_id);

CREATE TABLE user_blocks (
  blocker_id  BIGINT      NOT NULL REFERENCES users(id),
  blocked_id  BIGINT      NOT NULL REFERENCES users(id),
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (blocker_id, blocked_id),
  CHECK (blocker_id <> blocked_id)
);
CREATE INDEX idx_user_blocks_blocked ON user_blocks (blocked_id);

CREATE TABLE user_ratings (
  id          BIGSERIAL PRIMARY KEY,
  rater_id    BIGINT        NOT NULL REFERENCES users(id),
  ratee_id    BIGINT        NOT NULL REFERENCES users(id),
  stars       SMALLINT      NOT NULL CHECK (stars BETWEEN 1 AND 5),
  comment     VARCHAR(1000),
  created_at  TIMESTAMPTZ   NOT NULL DEFAULT now(),
  updated_at  TIMESTAMPTZ   NOT NULL DEFAULT now(),
  UNIQUE (rater_id, ratee_id),
  CHECK (rater_id <> ratee_id)
);
CREATE INDEX idx_ratings_ratee ON user_ratings (ratee_id, created_at DESC);

-- ===== REPORTS =====
CREATE TABLE reports (
  id            BIGSERIAL PRIMARY KEY,
  reporter_id   BIGINT       NOT NULL REFERENCES users(id),
  target_type   VARCHAR(20)  NOT NULL CHECK (target_type IN ('POST','COMMENT','USER','GROUP','MESSAGE')),
  target_id     BIGINT       NOT NULL,
  reason        VARCHAR(30)  NOT NULL CHECK (reason IN ('SCAM','FAKE_INFO','PROHIBITED_ITEM','SPAM','HARASSMENT','OTHER')),
  description   VARCHAR(1000),
  status        VARCHAR(20)  NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING','RESOLVED','REJECTED')),
  action_taken  VARCHAR(30) CHECK (action_taken IN ('NONE','HIDE_POST','DELETE_COMMENT','DELETE_MESSAGE','LOCK_USER','LOCK_GROUP')),
  handled_by    BIGINT REFERENCES users(id),
  handled_note  VARCHAR(500),
  handled_at    TIMESTAMPTZ,
  created_at    TIMESTAMPTZ  NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX uq_reports_pending ON reports (reporter_id, target_type, target_id) WHERE status = 'PENDING';
CREATE INDEX idx_reports_status ON reports (status, created_at DESC);
CREATE INDEX idx_reports_target ON reports (target_type, target_id);

CREATE TABLE report_images (
  id          BIGSERIAL PRIMARY KEY,
  report_id   BIGINT       NOT NULL REFERENCES reports(id) ON DELETE CASCADE,
  url         VARCHAR(500) NOT NULL,
  sort_order  SMALLINT     NOT NULL CHECK (sort_order IN (1,2))
);

ALTER TABLE user_lock_history ADD CONSTRAINT fk_lock_history_report FOREIGN KEY (report_id) REFERENCES reports(id);

-- ===== MESSAGING =====
CREATE TABLE conversations (
  id               BIGSERIAL PRIMARY KEY,
  user1_id         BIGINT      NOT NULL REFERENCES users(id),
  user2_id         BIGINT      NOT NULL REFERENCES users(id),
  last_message_at  TIMESTAMPTZ,
  created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (user1_id, user2_id),
  CHECK (user1_id < user2_id)
);
CREATE INDEX idx_conversations_user1 ON conversations (user1_id, last_message_at DESC NULLS LAST);
CREATE INDEX idx_conversations_user2 ON conversations (user2_id, last_message_at DESC NULLS LAST);

CREATE TABLE messages (
  id               BIGSERIAL PRIMARY KEY,
  conversation_id  BIGINT       NOT NULL REFERENCES conversations(id),
  sender_id        BIGINT       NOT NULL REFERENCES users(id),
  type             VARCHAR(20)  NOT NULL CHECK (type IN ('TEXT','IMAGE','POST_LINK')),
  content          VARCHAR(2000),
  image_url        VARCHAR(500),
  post_id          BIGINT REFERENCES posts(id),
  client_msg_id    UUID,
  read_at          TIMESTAMPTZ,
  removed_at       TIMESTAMPTZ,
  removed_by       BIGINT REFERENCES users(id),
  created_at       TIMESTAMPTZ  NOT NULL DEFAULT now()
);
CREATE INDEX idx_messages_conv ON messages (conversation_id, id DESC);
CREATE INDEX idx_messages_conv_sender ON messages (conversation_id, sender_id);
CREATE UNIQUE INDEX uq_messages_client_msg ON messages (sender_id, client_msg_id) WHERE client_msg_id IS NOT NULL;
CREATE INDEX idx_messages_unread ON messages (conversation_id, sender_id) WHERE read_at IS NULL;

-- ===== NOTIFICATIONS =====
CREATE TABLE notifications (
  id            BIGSERIAL PRIMARY KEY,
  recipient_id  BIGINT       NOT NULL REFERENCES users(id),
  type          VARCHAR(40)  NOT NULL,
  actor_id      BIGINT REFERENCES users(id),
  target_type   VARCHAR(20) CHECK (target_type IN ('POST','COMMENT','USER','GROUP','REPORT','RATING')),
  target_id     BIGINT,
  data          JSONB        NOT NULL DEFAULT '{}',
  read_at       TIMESTAMPTZ,
  created_at    TIMESTAMPTZ  NOT NULL DEFAULT now()
);
CREATE INDEX idx_notifications_recipient ON notifications (recipient_id, created_at DESC, id DESC);
CREATE INDEX idx_notifications_unread ON notifications (recipient_id) WHERE read_at IS NULL;

-- ===== ADMIN AUDIT LOG =====
CREATE TABLE admin_audit_logs (
  id           BIGSERIAL PRIMARY KEY,
  admin_id     BIGINT       NOT NULL REFERENCES users(id),
  action       VARCHAR(40)  NOT NULL,
  target_type  VARCHAR(20)  NOT NULL CHECK (target_type IN ('USER','POST','COMMENT','GROUP','REPORT','MESSAGE','CATEGORY','BRAND','MODEL')),
  target_id    BIGINT       NOT NULL,
  before_data  JSONB,
  after_data   JSONB,
  note         VARCHAR(500),
  ip_address   VARCHAR(45),
  request_id   VARCHAR(64),
  created_at   TIMESTAMPTZ  NOT NULL DEFAULT now()
);
CREATE INDEX idx_audit_admin ON admin_audit_logs (admin_id, created_at DESC);
CREATE INDEX idx_audit_target ON admin_audit_logs (target_type, target_id, created_at DESC);
CREATE INDEX idx_audit_created ON admin_audit_logs (created_at DESC);
