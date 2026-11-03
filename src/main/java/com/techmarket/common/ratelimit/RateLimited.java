package com.techmarket.common.ratelimit;

import java.lang.annotation.ElementType;
import java.lang.annotation.Retention;
import java.lang.annotation.RetentionPolicy;
import java.lang.annotation.Target;

/**
 * Giới hạn tần suất theo user (mục 4.6). Đặt trên method service để REST và STOMP dùng chung.
 * {@link #user()} là TÊN tham số chứa người dùng — kiểu {@code long}/{@code Long} (userId) hoặc
 * {@link com.techmarket.common.security.AuthUser}. Sai tên/kiểu hoặc action chưa cấu hình → ứng dụng
 * không khởi động được ({@link RateLimitConfigVerifier}).
 */
@Target(ElementType.METHOD)
@Retention(RetentionPolicy.RUNTIME)
public @interface RateLimited {

    String action();

    /** Tên tham số chứa người dùng bị giới hạn. */
    String user() default "userId";
}
