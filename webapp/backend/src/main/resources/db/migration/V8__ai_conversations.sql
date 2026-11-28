CREATE TABLE ai_conversations (
    owner_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    session_id VARCHAR(128) NOT NULL,
    title VARCHAR(120),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (owner_id, session_id)
);

CREATE INDEX ai_conversations_recent_idx
    ON ai_conversations (owner_id, updated_at DESC, session_id)
    WHERE title IS NOT NULL;

CREATE TABLE ai_turns (
    id BIGSERIAL PRIMARY KEY,
    owner_id BIGINT NOT NULL,
    session_id VARCHAR(128) NOT NULL,
    message VARCHAR(4000) NOT NULL,
    constraints JSONB NOT NULL,
    results JSONB NOT NULL,
    evidence JSONB NOT NULL,
    answer TEXT,
    mode VARCHAR(32),
    warnings JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    FOREIGN KEY (owner_id, session_id) REFERENCES ai_conversations(owner_id, session_id) ON DELETE CASCADE
);

CREATE INDEX ai_turns_session_idx ON ai_turns (owner_id, session_id, id DESC);
