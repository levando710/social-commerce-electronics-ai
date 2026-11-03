package com.techmarket.user.service;

import com.techmarket.common.util.TimeProvider;
import com.techmarket.user.entity.User;
import com.techmarket.user.entity.UserLockHistory;
import com.techmarket.user.entity.UserStatus;
import com.techmarket.user.repository.UserLockHistoryRepository;
import com.techmarket.user.repository.UserRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

import java.time.Instant;
import java.util.List;

/** Khóa/mở khóa tài khoản và tự mở khóa khi hết hạn. */
@Service
public class UserLockService {

    private final UserRepository userRepository;
    private final UserLockHistoryRepository historyRepository;
    private final UserStatusCache statusCache;
    private final TimeProvider time;

    public UserLockService(UserRepository userRepository, UserLockHistoryRepository historyRepository,
                           UserStatusCache statusCache, TimeProvider time) {
        this.userRepository = userRepository;
        this.historyRepository = historyRepository;
        this.statusCache = statusCache;
        this.time = time;
    }

    /**
     * LOCKED có locked_until đã qua → ACTIVE, ghi history AUTO_EXPIRE (không ghi audit).
     * Trả true nếu đã mở khóa. Gọi trong transaction của người gọi.
     */
    @Transactional(propagation = Propagation.MANDATORY)
    public boolean autoUnlockIfExpired(User user) {
        Instant now = time.now();
        if (user.getStatus() != UserStatus.LOCKED || user.getLockedUntil() == null
                || user.getLockedUntil().isAfter(now)) {
            return false;
        }
        user.setStatus(UserStatus.ACTIVE);
        user.setLockedReason(null);
        user.setLockedUntil(null);
        UserLockHistory h = new UserLockHistory();
        h.setUserId(user.getId());
        h.setAction(UserLockHistory.UNLOCK);
        h.setSource(UserLockHistory.SOURCE_AUTO_EXPIRE);
        h.setCreatedAt(now);
        historyRepository.save(h);
        statusCache.evict(user.getId());
        return true;
    }

    /** Job mỗi 5 phút (mục 11). */
    @Transactional
    public int unlockExpired() {
        List<User> users = userRepository.findLockedExpired(time.now());
        int n = 0;
        for (User u : users) {
            if (autoUnlockIfExpired(u)) {
                n++;
            }
        }
        return n;
    }
}
