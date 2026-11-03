package com.techmarket.common.ratelimit;

import com.github.benmanes.caffeine.cache.Cache;
import com.github.benmanes.caffeine.cache.Caffeine;
import com.techmarket.common.ratelimit.RateLimitService.Limit;
import io.github.bucket4j.Bandwidth;
import io.github.bucket4j.Bucket;
import io.github.bucket4j.ConsumptionProbe;
import org.springframework.stereotype.Component;

import java.time.Duration;

/** Bucket4j trong bộ nhớ; bucket nằm trong Caffeine và hết hạn khi lâu không dùng (tránh rò rỉ bộ nhớ). */
@Component
public class LocalBucketStore implements BucketStore {

    private final Cache<String, Bucket> buckets = Caffeine.newBuilder()
            .expireAfterAccess(Duration.ofDays(1).plusHours(1))
            .maximumSize(500_000)
            .build();

    @Override
    public Consumption tryConsume(String key, Limit limit, long cost) {
        Bucket bucket = buckets.get(key + "|" + limit.capacity() + "/" + limit.period().toSeconds(), k ->
                Bucket.builder()
                        .addLimit(Bandwidth.builder().capacity(limit.capacity())
                                .refillGreedy(limit.capacity(), limit.period()).build())
                        .build());
        ConsumptionProbe probe = bucket.tryConsumeAndReturnRemaining(cost);
        return new Consumption(probe.isConsumed(), probe.getNanosToWaitForRefill());
    }

    @Override
    public void clear() {
        buckets.invalidateAll();
    }
}
