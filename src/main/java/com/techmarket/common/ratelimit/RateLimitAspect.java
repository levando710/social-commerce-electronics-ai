package com.techmarket.common.ratelimit;

import com.techmarket.common.security.AuthUser;
import org.aspectj.lang.JoinPoint;
import org.aspectj.lang.annotation.Aspect;
import org.aspectj.lang.annotation.Before;
import org.springframework.core.annotation.Order;
import org.springframework.stereotype.Component;

@Aspect
@Component
@Order(0) // chạy trước @Transactional để không mở transaction khi đã bị từ chối
public class RateLimitAspect {

    private final RateLimitService service;

    public RateLimitAspect(RateLimitService service) {
        this.service = service;
    }

    @Before("@annotation(rateLimited)")
    public void check(JoinPoint jp, RateLimited rateLimited) {
        Long userId = null;
        for (Object arg : jp.getArgs()) {
            if (arg instanceof AuthUser u) {
                userId = u.id();
                break;
            }
            if (arg instanceof Long l) {
                userId = l;
                break;
            }
        }
        if (userId == null) {
            throw new IllegalStateException("@RateLimited cần tham số userId: " + jp.getSignature());
        }
        service.checkUser(rateLimited.action(), userId, 1);
    }
}
