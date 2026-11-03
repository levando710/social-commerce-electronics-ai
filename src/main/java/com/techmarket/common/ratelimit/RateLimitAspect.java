package com.techmarket.common.ratelimit;

import com.techmarket.common.security.AuthUser;
import org.aspectj.lang.JoinPoint;
import org.aspectj.lang.annotation.Aspect;
import org.aspectj.lang.annotation.Before;
import org.aspectj.lang.reflect.MethodSignature;
import org.springframework.core.annotation.Order;
import org.springframework.stereotype.Component;

import java.lang.reflect.Method;
import java.lang.reflect.Parameter;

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
        Method method = ((MethodSignature) jp.getSignature()).getMethod();
        Object arg = jp.getArgs()[userParameterIndex(method, rateLimited.user())];
        long userId = arg instanceof AuthUser u ? u.id() : (Long) arg;
        service.checkUser(rateLimited.action(), userId, 1);
    }

    /**
     * Vị trí tham số người dùng theo tên; sai tên hoặc sai kiểu → IllegalStateException
     * (cần biên dịch với -parameters để đọc được tên tham số).
     */
    static int userParameterIndex(Method method, String name) {
        Parameter[] params = method.getParameters();
        for (int i = 0; i < params.length; i++) {
            if (params[i].getName().equals(name)) {
                Class<?> t = params[i].getType();
                if (t == long.class || t == Long.class || AuthUser.class.isAssignableFrom(t)) {
                    return i;
                }
                throw new IllegalStateException("@RateLimited: tham số '" + name + "' của " + method
                        + " phải là long/Long/AuthUser");
            }
        }
        throw new IllegalStateException("@RateLimited: không có tham số '" + name + "' trong " + method);
    }
}
