package com.techmarket.common.ratelimit;

import com.techmarket.common.ratelimit.RateLimitService.Limit;

/**
 * Nơi giữ trạng thái token bucket. Mặc định {@link LocalBucketStore} (bộ nhớ của một instance). Khi chạy nhiều
 * instance sau load balancer, thay bằng bản dùng chung (ví dụ Bucket4j ProxyManager trên Redis hoặc PostgreSQL)
 * mà không phải sửa {@link RateLimitService}.
 */
public interface BucketStore {

    /** Kết quả lấy token: {@code nanosToWait} chỉ có ý nghĩa khi {@code consumed = false}. */
    record Consumption(boolean consumed, long nanosToWait) {
    }

    /** Lấy {@code cost} token từ bucket {@code key}; bucket chưa có thì tạo theo {@code limit}. */
    Consumption tryConsume(String key, Limit limit, long cost);

    /** Xóa mọi bucket (dùng trong test). */
    void clear();
}
