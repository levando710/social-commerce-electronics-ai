package com.techmarket.ai.dto;

import com.fasterxml.jackson.databind.JsonNode;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;

import org.springframework.web.multipart.MultipartFile;

import java.time.Instant;
import java.util.List;
import java.util.Map;

public final class AiDtos {

    public static final int MIN_LIMIT = 1;
    public static final int MAX_LIMIT = 100;
    public static final String DEFAULT_LIMIT = "10";
    private static final int MIN_SESSION_ID_LENGTH = 1;
    private static final int MAX_SESSION_ID_LENGTH = 128;
    private static final int MAX_MESSAGE_LENGTH = 4000;
    private static final int MAX_RECORDED_QUERY = 200;
    private static final int MAX_SLUG_LENGTH = 50;
    private static final int MAX_TITLE_LENGTH = 200;
    private static final int MAX_DESCRIPTION_LENGTH = 10000;
    private static final int MAX_BRAND_LENGTH = 100;
    private static final int MAX_MODEL_LENGTH = 150;
    private static final int MAX_CONDITION_LENGTH = 20;
    private static final int MAX_PERCENT = 100;
    private static final int MAX_SPECS = 30;

    private AiDtos() {
    }

    public record SearchRequest(@NotNull String query, @Min(MIN_LIMIT) @Max(MAX_LIMIT) Integer limit) {
        public int effectiveLimit() {
            return limit == null ? Integer.parseInt(DEFAULT_LIMIT) : limit;
        }
    }

    public record SearchRecord(@NotNull @Size(max = MAX_RECORDED_QUERY) String query,
                               @Size(max = MAX_SLUG_LENGTH) String categorySlug) {
    }

    public record ChatRequest(@NotNull @Size(min = MIN_SESSION_ID_LENGTH, max = MAX_SESSION_ID_LENGTH) String sessionId,
                              @NotNull @Size(max = MAX_MESSAGE_LENGTH) String message) {
    }

    /** The same chat turn with a picture to search by; the picture is checked and shrunk, never stored. */
    public record ChatForm(@NotNull @Size(min = MIN_SESSION_ID_LENGTH, max = MAX_SESSION_ID_LENGTH) String sessionId,
                           @Size(max = MAX_MESSAGE_LENGTH) String message,
                           @NotNull MultipartFile image) {
        public ChatForm {
            message = message == null ? "" : message;
        }

        public ChatRequest request() {
            return new ChatRequest(sessionId, message);
        }
    }

    /** The fields of a post being written, as far as the author has filled them in. */
    public record PriceRequest(@NotNull @Size(max = MAX_SLUG_LENGTH) String categorySlug,
                               @NotBlank @Size(max = MAX_TITLE_LENGTH) String title,
                               @Size(max = MAX_DESCRIPTION_LENGTH) String description,
                               @Size(max = MAX_BRAND_LENGTH) String brand,
                               @Size(max = MAX_MODEL_LENGTH) String model,
                               @Size(max = MAX_CONDITION_LENGTH) String condition,
                               @Min(0) @Max(MAX_PERCENT) Integer conditionPercent,
                               @Size(max = MAX_SPECS) Map<String, Object> specs) {
        public PriceRequest {
            specs = specs == null ? Map.of() : specs;
        }
    }

    public record Conversation(String sessionId, String title, Instant createdAt, Instant updatedAt) {
    }

    public record ConversationDetail(Conversation conversation, List<Turn> turns) {
    }

    public record Turn(String message, JsonNode constraints, JsonNode results, JsonNode evidence,
                       String answer, Done done) {
    }

    public record Done(String mode, JsonNode warnings) {
    }

    /** indexed: số bài đăng; documents: số tài liệu tri thức. */
    public record ReindexResult(long indexed, long documents) {
    }
}
