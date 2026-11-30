package com.techmarket.ai.service;

import com.techmarket.admin.service.AdminAuditService;
import com.techmarket.ai.client.AiClient;
import com.techmarket.ai.dto.KnowledgeDtos;
import com.techmarket.common.db.Jdbc;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.common.security.AuthUser;
import com.techmarket.common.util.TimeProvider;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.support.TransactionTemplate;

import java.sql.ResultSet;
import java.sql.SQLException;
import java.util.List;
import java.util.Map;

/**
 * Tài liệu tri thức của trợ lý. PostgreSQL giữ bản gốc, ai-service giữ chỉ mục.
 * Các thao tác ghi dùng chung khóa để lần đồng bộ lại không đưa tài liệu vừa xóa trở lại chỉ mục.
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class KnowledgeService {

    private static final String AUDIT_TARGET = "KNOWLEDGE";
    private static final String SUMMARY = """
            SELECT id, title, file_name, char_length(content) AS characters, created_at, indexed_at
            FROM knowledge_documents
            """;

    private final JdbcTemplate jdbc;
    private final TransactionTemplate transaction;
    private final AiClient client;
    private final AdminAuditService audit;
    private final TimeProvider time;

    public List<KnowledgeDtos.Document> list() {
        return jdbc.query(SUMMARY + " ORDER BY created_at DESC, id DESC", (rs, row) -> document(rs));
    }

    public KnowledgeDtos.Detail get(long id) {
        return jdbc.query("SELECT id, title, content FROM knowledge_documents WHERE id = ?",
                        (rs, row) -> new KnowledgeDtos.Detail(rs.getLong("id"), rs.getString("title"),
                                rs.getString("content")), id).stream().findFirst()
                .orElseThrow(() -> new BusinessException(ErrorCode.NOT_FOUND));
    }

    /** Lưu rồi lập chỉ mục; ai-service lỗi thì tài liệu vẫn được lưu và chờ đồng bộ lại. */
    public synchronized KnowledgeDtos.Document add(AuthUser user, KnowledgeDtos.AddRequest request) {
        // PostgreSQL không nhận ký tự NUL; BOM đầu file không phải nội dung
        String content = request.content().replace("\u0000", "").replace("﻿", "").strip();
        if (content.isEmpty()) {
            throw BusinessException.validation("content", "Tài liệu không có nội dung");
        }
        String title = title(request, content);
        long id;
        try {
            id = transaction.execute(status -> {
                long created = jdbc.queryForObject("""
                        INSERT INTO knowledge_documents (title, file_name, content, created_by, created_at)
                        VALUES (?, ?, ?, ?, ?) RETURNING id
                        """, Long.class, title, request.fileName(), content, user.id(), Jdbc.ts(time.now()));
                audit.log("KNOWLEDGE_ADDED", AUDIT_TARGET, created, null, Map.of("title", title), null);
                return created;
            });
        } catch (DuplicateKeyException ex) {
            throw new BusinessException(ErrorCode.DUPLICATE_NAME);
        }
        if (client.isAvailable()) {
            try {
                index(id);
            } catch (BusinessException ex) {
                log.warn("Knowledge document {} is saved but not indexed", id);
            }
        }
        return jdbc.queryForObject(SUMMARY + " WHERE id = ?", (rs, row) -> document(rs), id);
    }

    /** Gỡ khỏi chỉ mục trước: nếu ai-service đang lỗi thì không xóa, tránh trợ lý còn trích tài liệu đã xóa. */
    public synchronized void delete(long id) {
        String title = get(id).title();
        if (client.isAvailable()) {
            client.deleteDocument(id);
        }
        transaction.executeWithoutResult(status -> {
            jdbc.update("DELETE FROM knowledge_documents WHERE id = ?", id);
            audit.log("KNOWLEDGE_DELETED", AUDIT_TARGET, id, Map.of("title", title), null, null);
        });
    }

    public synchronized long indexAll() {
        List<Long> ids = jdbc.queryForList("SELECT id FROM knowledge_documents ORDER BY id", Long.class);
        // tài liệu đã xóa khi AI đang tắt vẫn còn trong chỉ mục: bỏ trước khi nạp lại
        client.retainDocuments(Map.of("ids", ids));
        ids.forEach(this::index);
        return ids.size();
    }

    private void index(long id) {
        KnowledgeDtos.Detail document = get(id);
        client.putDocument(id, Map.of("title", document.title(), "content", document.content()));
        jdbc.update("UPDATE knowledge_documents SET indexed_at = ? WHERE id = ?", Jdbc.ts(time.now()), id);
    }

    private static String title(KnowledgeDtos.AddRequest request, String content) {
        String title = request.title() == null ? "" : request.title().strip();
        if (title.isEmpty()) {
            title = content.lines().filter(line -> line.startsWith("# ")).map(line -> line.substring(2).strip())
                    .filter(line -> !line.isEmpty()).findFirst().orElseGet(() -> request.fileName() == null ? ""
                            : request.fileName().replaceFirst("\\.[^.]*$", "").strip());
        }
        if (title.isEmpty() || title.length() > KnowledgeDtos.MAX_NAME_LENGTH) {
            throw BusinessException.validation("title", "Tiêu đề phải có từ 1 đến 200 ký tự");
        }
        return title;
    }

    private static KnowledgeDtos.Document document(ResultSet rs) throws SQLException {
        var indexedAt = rs.getTimestamp("indexed_at");
        return new KnowledgeDtos.Document(rs.getLong("id"), rs.getString("title"), rs.getString("file_name"),
                rs.getInt("characters"), Jdbc.instant(rs, "created_at"),
                indexedAt == null ? null : indexedAt.toInstant());
    }
}
