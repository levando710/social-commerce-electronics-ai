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
 * Gợi ý thô của ai-service cho bảng tin. Không bao giờ ném lỗi: bảng tin phải hiện dù AI hỏng. Sau một lần lỗi
 * thì nghỉ gọi một lúc để mọi lượt tải bảng tin không phải chờ hết timeout. Không tính vào giới hạn
 * ai-recommendations.
 */
@Slf4j
@Component
public class FeedRecommendations {

    // Several times what the queue keeps, since many are filtered out before one is shown.
    private static final int LIMIT = 2 * FeedBlender.QUEUE_SIZE;
    private static final Duration TTL = Duration.ofSeconds(60);
    private static final Duration PAUSE = Duration.ofSeconds(30);

    private final AiClient client;
    private final TimeProvider time;
    private final Cache<Long, List<FeedBlender.Entry>> cache;
    private volatile Instant pausedUntil = Instant.MIN;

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
        List<FeedBlender.Entry> found;
        try {
            found = entries(client.feedRecommendations(userId, LIMIT));
        } catch (RuntimeException ex) {
            pausedUntil = pause(ex);
            return List.of();
        }
        cache.put(userId, found);
        return found;
    }

    private Instant pause(RuntimeException ex) {
        log.warn("Feed recommendations unavailable, pausing for {}s ({})", PAUSE.toSeconds(),
                ex.getClass().getSimpleName());
        return time.now().plus(PAUSE);
    }

    /** For tests: forget cached answers and any pause. */
    void reset() {
        cache.invalidateAll();
        pausedUntil = Instant.MIN;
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
