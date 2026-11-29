-- Tài liệu tri thức của trợ lý AI. Bản gốc nằm ở đây; ai-service chỉ giữ chỉ mục và dựng lại được khi đồng bộ.
CREATE TABLE knowledge_documents (
  id          BIGSERIAL    PRIMARY KEY,
  title       VARCHAR(200) NOT NULL,
  file_name   VARCHAR(200),
  content     TEXT         NOT NULL CHECK (char_length(content) <= 100000),
  created_by  BIGINT       REFERENCES users(id) ON DELETE SET NULL,
  created_at  TIMESTAMPTZ  NOT NULL DEFAULT now(),
  -- NULL: ai-service chưa nhận tài liệu này
  indexed_at  TIMESTAMPTZ
);
CREATE UNIQUE INDEX uq_knowledge_documents_title ON knowledge_documents (lower(title));

ALTER TABLE admin_audit_logs DROP CONSTRAINT admin_audit_logs_target_type_check;
ALTER TABLE admin_audit_logs ADD CONSTRAINT admin_audit_logs_target_type_check CHECK (target_type IN
  ('USER','POST','COMMENT','GROUP','REPORT','MESSAGE','CATEGORY','BRAND','MODEL','KNOWLEDGE'));
