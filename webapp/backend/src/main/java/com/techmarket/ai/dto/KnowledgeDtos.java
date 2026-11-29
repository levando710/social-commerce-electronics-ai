package com.techmarket.ai.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

import java.time.Instant;

public final class KnowledgeDtos {

    /** Cùng giới hạn với ai-service và cột content. */
    public static final int MAX_CONTENT_LENGTH = 100_000;
    public static final int MAX_NAME_LENGTH = 200;

    private KnowledgeDtos() {
    }

    /** Để trống title thì lấy tiêu đề "# ..." đầu tiên, nếu không có thì lấy tên file. */
    public record AddRequest(@Size(max = MAX_NAME_LENGTH) String title,
                             @Size(max = MAX_NAME_LENGTH) String fileName,
                             @NotBlank @Size(max = MAX_CONTENT_LENGTH) String content) {
    }

    /** indexedAt null: trợ lý chưa dùng được tài liệu này. */
    public record Document(long id, String title, String fileName, int characters, Instant createdAt,
                           Instant indexedAt) {
    }

    public record Detail(long id, String title, String content) {
    }
}
