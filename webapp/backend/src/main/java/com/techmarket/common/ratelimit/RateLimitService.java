package com.techmarket.common.ratelimit;

import com.techmarket.common.config.AppProperties;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.common.metrics.AppMetrics;
import org.springframework.stereotype.Service;

import java.time.Duration;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Rate limit kiểu token bucket (Bucket4j). Trạng thái bucket nằm ở {@link BucketStore} (mặc định trong bộ nhớ).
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
    private final BucketStore store;
    private final Map<String, Limit> perUser = new ConcurrentHashMap<>();

    public RateLimitService(AppProperties props, AppMetrics metrics, BucketStore store) {
        this.cfg = props.rateLimit();
        this.metrics = metrics;
        this.store = store;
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
        store.clear();
    }

    private void consumeOrThrow(String key, Limit limit, long cost, String action) {
        BucketStore.Consumption result = store.tryConsume(key, limit, cost);
        if (!result.consumed()) {
            metrics.rateLimited(action);
            long seconds = Math.max(1, (result.nanosToWait() + 999_999_999L) / 1_000_000_000L);
            throw BusinessException.retryAfter(ErrorCode.TOO_MANY_REQUESTS, seconds);
        }
    }
}
