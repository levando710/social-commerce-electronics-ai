package com.techmarket.common.ratelimit;

import java.lang.annotation.ElementType;
import java.lang.annotation.Retention;
import java.lang.annotation.RetentionPolicy;
import java.lang.annotation.Target;

/**
 * Giới hạn tần suất theo user (mục 4.6). Đặt trên method service; userId lấy từ tham số đầu tiên
 * có kiểu {@code long}/{@code Long} hoặc {@link com.techmarket.common.security.AuthUser}.
 * Dùng chung cho REST và STOMP vì gắn ở tầng service.
 */
@Target(ElementType.METHOD)
@Retention(RetentionPolicy.RUNTIME)
public @interface RateLimited {
    String action();
}
