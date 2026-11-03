-- Transactional outbox cho thông báo: sự kiện được ghi cùng transaction với nghiệp vụ, xử lý sau commit
-- (đường nhanh, bất đồng bộ) và được job quét lại nếu đường nhanh không chạy được (crash, lỗi tạm thời).
CREATE TABLE notification_outbox (
  id               BIGSERIAL    PRIMARY KEY,
  payload          JSONB        NOT NULL,
  attempts         INT          NOT NULL DEFAULT 0,
  next_attempt_at  TIMESTAMPTZ  NOT NULL,
  last_error       TEXT,
  processed_at     TIMESTAMPTZ,
  created_at       TIMESTAMPTZ  NOT NULL DEFAULT now()
);

-- Job quét: các bản ghi chưa xử lý đến hạn thử lại
CREATE INDEX idx_notification_outbox_due ON notification_outbox (next_attempt_at) WHERE processed_at IS NULL;
-- Dọn bản ghi đã xử lý
CREATE INDEX idx_notification_outbox_processed ON notification_outbox (processed_at) WHERE processed_at IS NOT NULL;
