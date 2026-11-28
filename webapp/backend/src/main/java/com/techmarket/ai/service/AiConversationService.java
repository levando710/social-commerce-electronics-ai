package com.techmarket.ai.service;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import com.techmarket.ai.dto.AiDtos;
import com.techmarket.common.api.PageQuery;
import com.techmarket.common.api.PageResponse;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.common.security.AuthUser;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.scheduling.annotation.Async;
import org.springframework.scheduling.concurrent.ThreadPoolTaskExecutor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.sql.ResultSet;
import java.sql.SQLException;

@Slf4j
@Service
@RequiredArgsConstructor
public class AiConversationService {

    private static final int MAX_TURNS = 50;
    private static final int MAX_TITLE_LENGTH = 120;
    private static final int MAX_MODE_LENGTH = 32;
    private static final int MAX_TURN_JSON_CHARS = 256 * 1024;
    private static final int SAVE_QUEUE_CAPACITY = 64;

    private final JdbcTemplate jdbc;
    private final ObjectMapper mapper;
    private final AiPostFilter filter;

    @Async("aiHistoryExecutor")
    @Transactional
    public void save(long ownerId, String sessionId, AiDtos.Turn turn) {
        var results = turn.results().deepCopy();
        results.forEach(item -> ((ObjectNode) item).remove("post"));
        String constraints = turn.constraints().toString();
        String hits = results.toString();
        String evidence = turn.evidence().toString();
        String warnings = turn.done().warnings().toString();
        String mode = turn.done().mode();
        if ((long) constraints.length() + hits.length() + evidence.length() + warnings.length() > MAX_TURN_JSON_CHARS
                || (mode != null && mode.length() > MAX_MODE_LENGTH)) {
            log.warn("AI history turn exceeded the storage limit");
            return;
        }

        String message = turn.message();
        String title = message.substring(0, message.offsetByCodePoints(0,
                Math.min(MAX_TITLE_LENGTH, message.codePointCount(0, message.length()))));
        // A cleared title marks a deleted session so an in-flight save cannot recreate it.
        int updated = jdbc.update("""
                INSERT INTO ai_conversations (owner_id, session_id, title) VALUES (?, ?, ?)
                ON CONFLICT (owner_id, session_id) DO UPDATE SET updated_at = now()
                WHERE ai_conversations.title IS NOT NULL
                """, ownerId, sessionId, title);
        if (updated == 0) {
            return;
        }
        jdbc.update("""
                INSERT INTO ai_turns (owner_id, session_id, message, constraints, results, evidence, answer, mode, warnings)
                VALUES (?, ?, ?, ?::jsonb, ?::jsonb, ?::jsonb, ?, ?, ?::jsonb)
                """, ownerId, sessionId, message, constraints, hits, evidence, turn.answer(), mode, warnings);
        jdbc.update("""
                DELETE FROM ai_turns WHERE id IN (
                    SELECT id FROM ai_turns WHERE owner_id = ? AND session_id = ?
                    ORDER BY id DESC OFFSET ?
                )
                """, ownerId, sessionId, MAX_TURNS);
    }

    @Transactional(readOnly = true)
    public PageResponse<AiDtos.Conversation> list(long ownerId, PageQuery page) {
        var conversations = jdbc.query("""
                SELECT session_id, title, created_at, updated_at FROM ai_conversations
                WHERE owner_id = ? AND title IS NOT NULL ORDER BY updated_at DESC, session_id LIMIT ? OFFSET ?
                """, (rs, index) -> conversation(rs), ownerId, page.size(), page.offset());
        long count = jdbc.queryForObject("""
                SELECT count(*) FROM ai_conversations WHERE owner_id = ? AND title IS NOT NULL
                """, Long.class, ownerId);
        return PageResponse.of(conversations, page, count);
    }

    @Transactional(readOnly = true)
    public AiDtos.ConversationDetail detail(AuthUser user, String sessionId) {
        var conversation = jdbc.query("""
                SELECT session_id, title, created_at, updated_at FROM ai_conversations
                WHERE owner_id = ? AND session_id = ? AND title IS NOT NULL
                """, (rs, index) -> conversation(rs), user.id(), sessionId).stream().findFirst()
                .orElseThrow(() -> new BusinessException(ErrorCode.CONVERSATION_NOT_FOUND));
        var turns = jdbc.query("""
                SELECT message, constraints, results, evidence, answer, mode, warnings FROM ai_turns
                WHERE owner_id = ? AND session_id = ? ORDER BY id
                """, (rs, index) -> new AiDtos.Turn(rs.getString("message"), readJson(rs, "constraints"),
                readJson(rs, "results"), readJson(rs, "evidence"), rs.getString("answer"),
                new AiDtos.Done(rs.getString("mode"), readJson(rs, "warnings"))), user.id(), sessionId);
        return new AiDtos.ConversationDetail(conversation, turns.stream().map(turn -> {
            var results = filter.filter(user, turn.results(), true);
            var evidence = filter.filter(user, turn.evidence(), false);
            String answer = results.dropped() || evidence.dropped() ? null : turn.answer();
            return new AiDtos.Turn(turn.message(), turn.constraints(), results.items(), evidence.items(),
                    answer, turn.done());
        }).toList());
    }

    @Transactional
    public void delete(long ownerId, String sessionId) {
        int updated = jdbc.update("""
                UPDATE ai_conversations SET title = NULL
                WHERE owner_id = ? AND session_id = ? AND title IS NOT NULL
                """, ownerId, sessionId);
        if (updated == 0) {
            throw new BusinessException(ErrorCode.CONVERSATION_NOT_FOUND);
        }
        jdbc.update("DELETE FROM ai_turns WHERE owner_id = ? AND session_id = ?", ownerId, sessionId);
    }

    private static AiDtos.Conversation conversation(ResultSet rs) throws SQLException {
        return new AiDtos.Conversation(rs.getString("session_id"), rs.getString("title"),
                rs.getTimestamp("created_at").toInstant(), rs.getTimestamp("updated_at").toInstant());
    }

    private JsonNode readJson(ResultSet rs, String column) throws SQLException {
        try {
            return mapper.readTree(rs.getString(column));
        } catch (com.fasterxml.jackson.core.JsonProcessingException ex) {
            throw new SQLException("Invalid AI history JSON", ex);
        }
    }

    @Configuration(proxyBeanMethods = false)
    static class ExecutorConfiguration {
        @Bean
        ThreadPoolTaskExecutor aiHistoryExecutor() {
            var executor = new ThreadPoolTaskExecutor();
            executor.setThreadNamePrefix("ai-history-");
            // One thread keeps the turns of a conversation in order; the default maximum is unbounded.
            executor.setCorePoolSize(1);
            executor.setMaxPoolSize(1);
            executor.setQueueCapacity(SAVE_QUEUE_CAPACITY);
            return executor;
        }
    }
}
