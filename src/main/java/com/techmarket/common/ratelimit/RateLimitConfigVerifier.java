package com.techmarket.common.ratelimit;

import org.springframework.aop.support.AopUtils;
import org.springframework.beans.factory.SmartInitializingSingleton;
import org.springframework.context.ApplicationContext;
import org.springframework.stereotype.Component;
import org.springframework.stereotype.Service;

import java.lang.reflect.Method;

/**
 * Kiểm tra mọi {@link RateLimited} lúc khởi động: tham số người dùng tồn tại, đúng kiểu và action đã có
 * trong app.rate-limit.per-user. Sai thì dừng khởi động thay vì giới hạn nhầm người khi chạy.
 */
@Component
public class RateLimitConfigVerifier implements SmartInitializingSingleton {

    private final ApplicationContext context;
    private final RateLimitService rateLimitService;

    public RateLimitConfigVerifier(ApplicationContext context, RateLimitService rateLimitService) {
        this.context = context;
        this.rateLimitService = rateLimitService;
    }

    @Override
    public void afterSingletonsInstantiated() {
        for (Object bean : context.getBeansWithAnnotation(Service.class).values()) {
            for (Method m : AopUtils.getTargetClass(bean).getDeclaredMethods()) {
                RateLimited rl = m.getAnnotation(RateLimited.class);
                if (rl == null) {
                    continue;
                }
                RateLimitAspect.userParameterIndex(m, rl.user());
                if (!rateLimitService.isConfigured(rl.action())) {
                    throw new IllegalStateException("@RateLimited: action '" + rl.action() + "' của " + m
                            + " chưa cấu hình trong app.rate-limit.per-user");
                }
            }
        }
    }
}
