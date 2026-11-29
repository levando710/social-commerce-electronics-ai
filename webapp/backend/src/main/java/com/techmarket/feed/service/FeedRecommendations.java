package com.techmarket.feed.service;

import com.fasterxml.jackson.databind.JsonNode;
import com.github.benmanes.caffeine.cache.Cache;
import com.github.benmanes.caffeine.cache.Caffeine;
import com.techmarket.ai.client.AiClient;
import com.techmarket.common.util.TimeProvider;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Component;

import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.TimeUnit;

/**
 * Gợi ý thô của ai-service cho bảng tin: chế độ nội dung xen kẽ chế độ đồ thị. Không bao giờ ném lỗi: bảng tin
 * phải hiện dù AI hỏng. Sau một lần lỗi thì nghỉ gọi một lúc để mọi lượt tải bảng tin không phải chờ hết timeout;
 * chế độ đồ thị nghỉ riêng, lỗi của nó không làm mất gợi ý theo nội dung. Không tính vào giới hạn
 * ai-recommendations.
 */
@Slf4j
@Component
public class FeedRecommendations {

    // Per mode; several times what the queue keeps, since many are filtered out before one is shown.
    private static final int LIMIT = 4 * FeedBlender.QUEUE_PER_SOURCE;
    private static final Duration TTL = Duration.ofSeconds(60);
    private static final Duration PAUSE = Duration.ofSeconds(30);

    private final AiClient client;
    private final TimeProvider time;
    private final Cache<Long, List<FeedBlender.Entry>> cache;
    private volatile Instant pausedUntil = Instant.MIN;
    private volatile Instant graphPausedUntil = Instant.MIN;

    public FeedRecommendations(AiClient client, TimeProvider time) {
        this.client = client;
        this.time = time;
        this.cache = Caffeine.newBuilder()
                .expireAfterWrite(TTL)
                .maximumSize(10_000)
                .ticker(() -> TimeUnit.MILLISECONDS.toNanos(time.now().toEpochMilli()))
                .build();
    }

    /** Bài gợi ý theo thứ tự của AI, chưa lọc quyền xem; rỗng khi AI tắt hoặc lỗi. */
    public List<FeedBlender.Entry> forUser(long userId) {
        if (!client.isAvailable()) {
            return List.of();
        }
        List<FeedBlender.Entry> cached = cache.getIfPresent(userId);
        if (cached != null) {
            return cached;
        }
        if (time.now().isBefore(pausedUntil)) {
            return List.of();
        }
        List<FeedBlender.Entry> content;
        try {
            content = entries(client.feedRecommendations(userId, LIMIT, false));
        } catch (RuntimeException ex) {
            pausedUntil = pause("content", ex);
            return List.of();
        }
        List<FeedBlender.Entry> found = FeedBlender.merge(content, graph(userId));
        cache.put(userId, found);
        return found;
    }

    /** Empty when the call fails or the service has no graph model (it then answers in content mode). */
    private List<FeedBlender.Entry> graph(long userId) {
        if (time.now().isBefore(graphPausedUntil)) {
            return List.of();
        }
        try {
            JsonNode response = client.feedRecommendations(userId, LIMIT, true);
            return "graph".equals(response.path("mode").asText()) ? entries(response) : List.of();
        } catch (RuntimeException ex) {
            graphPausedUntil = pause("graph", ex);
            return List.of();
        }
    }

    private Instant pause(String mode, RuntimeException ex) {
        log.warn("Feed recommendations ({}) unavailable, pausing for {}s ({})", mode, PAUSE.toSeconds(),
                ex.getClass().getSimpleName());
        return time.now().plus(PAUSE);
    }

    /** For tests: forget cached answers and any pause. */
    void reset() {
        cache.invalidateAll();
        pausedUntil = Instant.MIN;
        graphPausedUntil = Instant.MIN;
    }

    private static List<FeedBlender.Entry> entries(JsonNode response) {
        JsonNode results = response.path("results");
        if (!results.isArray()) {
            throw new IllegalStateException("results missing");
        }
        List<FeedBlender.Entry> entries = new ArrayList<>();
        for (JsonNode item : results) {
            JsonNode id = item.path("postId");
            FeedBlender.Basis basis = FeedBlender.Basis.of(item.path("basis").asText());
            if (basis != null && id.isIntegralNumber() && id.canConvertToLong() && id.longValue() > 0) {
                entries.add(new FeedBlender.Entry(id.longValue(), basis));
            }
        }
        return List.copyOf(entries);
    }
}
