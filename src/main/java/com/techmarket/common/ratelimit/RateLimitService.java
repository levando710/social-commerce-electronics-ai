package com.techmarket.common.ratelimit;

import com.github.benmanes.caffeine.cache.Cache;
import com.github.benmanes.caffeine.cache.Caffeine;
import com.techmarket.common.config.AppProperties;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.common.metrics.AppMetrics;
import io.github.bucket4j.Bandwidth;
import io.github.bucket4j.Bucket;
import io.github.bucket4j.ConsumptionProbe;
import org.springframework.stereotype.Service;

import java.time.Duration;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Bucket4j in-memory. Bucket lưu trong Caffeine, hết hạn sau khi không dùng (tránh rò rỉ bộ nhớ).
 * Key IP: "ip:&lt;scope&gt;:&lt;ip&gt;". Key user: "user:&lt;action&gt;:&lt;userId&gt;".
 */
@Service
public class RateLimitService {

    public record Limit(long capacity, Duration period) {

        /** "20/1h", "30/1m", "5/1d", "10/30s". */
        public static Limit parse(String spec) {
            String[] parts = spec.trim().split("/");
            long capacity = Long.parseLong(parts[0].trim());
            String p = parts[1].trim().toLowerCase();
            long n = Long.parseLong(p.substring(0, p.length() - 1));
            Duration d = switch (p.charAt(p.length() - 1)) {
                case 's' -> Duration.ofSeconds(n);
                case 'm' -> Duration.ofMinutes(n);
                case 'h' -> Duration.ofHours(n);
                case 'd' -> Duration.ofDays(n);
                default -> throw new IllegalArgumentException("Sai định dạng rate limit: " + spec);
            };
            return new Limit(capacity, d);
        }
    }

    private final AppProperties.RateLimit cfg;
    private final AppMetrics metrics;
    private final Map<String, Limit> perUser = new ConcurrentHashMap<>();
    private final Cache<String, Bucket> buckets = Caffeine.newBuilder()
            .expireAfterAccess(Duration.ofDays(1).plusHours(1))
            .maximumSize(500_000)
            .build();

    public RateLimitService(AppProperties props, AppMetrics metrics) {
        this.cfg = props.rateLimit();
        this.metrics = metrics;
        if (cfg.perUser() != null) {
            cfg.perUser().forEach((k, v) -> perUser.put(k, Limit.parse(v)));
        }
    }

    public boolean isConfigured(String action) {
        return perUser.containsKey(action);
    }

    public boolean enabled() {
        return cfg.enabled();
    }

    /** Giới hạn theo user cho thao tác ghi (mục 4.6). Ném 429 TOO_MANY_REQUESTS kèm retryAfter. */
    public void checkUser(String action, long userId, long cost) {
        if (!cfg.enabled() || cost <= 0) {
            return;
        }
        Limit limit = perUser.get(action);
        if (limit == null) {
            throw new IllegalStateException("Chưa cấu hình rate limit cho action " + action);
        }
        consumeOrThrow("user:" + action + ":" + userId, limit, cost, action);
    }

    public void checkIp(String scope, String ip, long perMinute) {
        if (!cfg.enabled()) {
            return;
        }
        consumeOrThrow("ip:" + scope + ":" + ip, new Limit(perMinute, Duration.ofMinutes(1)), 1, scope);
    }

    public void reset() {
        buckets.invalidateAll();
    }

    private void consumeOrThrow(String key, Limit limit, long cost, String action) {
        Bucket bucket = buckets.get(key + "|" + limit.capacity() + "/" + limit.period().toSeconds(), k ->
                Bucket.builder()
                        .addLimit(Bandwidth.builder().capacity(limit.capacity())
                                .refillGreedy(limit.capacity(), limit.period()).build())
                        .build());
        ConsumptionProbe probe = bucket.tryConsumeAndReturnRemaining(cost);
        if (!probe.isConsumed()) {
            metrics.rateLimited(action);
            long seconds = Math.max(1, (probe.getNanosToWaitForRefill() + 999_999_999L) / 1_000_000_000L);
            throw BusinessException.retryAfter(ErrorCode.TOO_MANY_REQUESTS, seconds);
        }
    }
}
