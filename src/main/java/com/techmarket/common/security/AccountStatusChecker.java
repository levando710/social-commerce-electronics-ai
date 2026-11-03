package com.techmarket.common.security;

import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.common.util.TimeProvider;
import com.techmarket.user.service.UserStatusCache;
import org.springframework.stereotype.Component;

import java.util.HashMap;
import java.util.Map;

/** Kiểm tra trạng thái tài khoản ở mỗi request REST và mỗi CONNECT STOMP (Q1). */
@Component
public class AccountStatusChecker {

    private final UserStatusCache cache;
    private final TimeProvider time;

    public AccountStatusChecker(UserStatusCache cache, TimeProvider time) {
        this.cache = cache;
        this.time = time;
    }

    /** Đã xóa/không tồn tại → 401 UNAUTHORIZED; LOCKED còn hạn → 403 ACCOUNT_LOCKED. */
    public void check(long userId) {
        UserStatusCache.Snapshot s = cache.get(userId)
                .orElseThrow(() -> new BusinessException(ErrorCode.UNAUTHORIZED));
        if (s.deleted()) {
            throw new BusinessException(ErrorCode.UNAUTHORIZED);
        }
        if (s.lockedAt(time.now())) {
            Map<String, Object> extra = new HashMap<>();
            extra.put("reason", s.lockedReason());
            extra.put("lockedUntil", s.lockedUntil());
            throw new BusinessException(ErrorCode.ACCOUNT_LOCKED, extra);
        }
    }
}
