package com.techmarket.auth.service;

import com.techmarket.auth.entity.RefreshToken;
import com.techmarket.auth.entity.RevokeReason;
import com.techmarket.auth.repository.RefreshTokenRepository;
import com.techmarket.common.config.AppProperties;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.common.metrics.AppMetrics;
import com.techmarket.common.security.JwtService;
import com.techmarket.common.util.TimeProvider;
import com.techmarket.user.entity.User;
import com.techmarket.user.entity.UserStatus;
import com.techmarket.user.repository.UserRepository;
import com.techmarket.user.service.UserLockService;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.security.SecureRandom;
import java.time.Instant;
import java.util.Base64;
import java.util.HashMap;
import java.util.HexFormat;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;

/** Cấp access token + refresh token, rotation, khoảng ân hạn và phát hiện dùng lại (mục 4.2). */
@Service
public class TokenService {

    public record ClientMeta(String ip, String userAgent) {
    }

    public record IssuedTokens(String accessToken, String refreshToken, long expiresIn, User user) {
    }

    private final RefreshTokenRepository repository;
    private final UserRepository userRepository;
    private final UserLockService lockService;
    private final JwtService jwtService;
    private final AppMetrics metrics;
    private final TimeProvider time;
    private final AppProperties.Jwt cfg;
    private final SecureRandom random = new SecureRandom();

    public TokenService(RefreshTokenRepository repository, UserRepository userRepository,
                        UserLockService lockService, JwtService jwtService, AppMetrics metrics, TimeProvider time,
                        AppProperties props) {
        this.repository = repository;
        this.userRepository = userRepository;
        this.lockService = lockService;
        this.jwtService = jwtService;
        this.metrics = metrics;
        this.time = time;
        this.cfg = props.jwt();
    }

    /** Đăng nhập / xác thực email: tạo family mới. */
    @Transactional(propagation = Propagation.MANDATORY)
    public IssuedTokens issueNewFamily(User user, ClientMeta meta) {
        String raw = newRawToken();
        save(user.getId(), raw, UUID.randomUUID(), meta);
        return new IssuedTokens(jwtService.issueAccessToken(user.getId(), user.getRole()), raw,
                jwtService.accessTtlSeconds(), user);
    }

    /**
     * AUTH-05. Khóa dòng token bằng FOR UPDATE. Không rollback khi ném lỗi để việc thu hồi
     * do REUSE_DETECTED vẫn được lưu.
     */
    @Transactional(noRollbackFor = BusinessException.class)
    public IssuedTokens refresh(String raw, ClientMeta meta) {
        if (raw == null || raw.isBlank()) {
            metrics.refresh("invalid");
            throw new BusinessException(ErrorCode.REFRESH_TOKEN_INVALID);
        }
        Instant now = time.now();
        RefreshToken token = repository.findByTokenHashForUpdate(hash(raw)).orElse(null);
        if (token == null) {
            metrics.refresh("invalid");
            throw new BusinessException(ErrorCode.REFRESH_TOKEN_INVALID);
        }
        if (token.getRevokedAt() != null) {
            if (withinGrace(token, now)) {
                User user = requireUsableUser(token.getUserId());
                String newRaw = newRawToken();
                save(user.getId(), newRaw, token.getFamilyId(), meta);
                metrics.refresh("grace");
                return new IssuedTokens(jwtService.issueAccessToken(user.getId(), user.getRole()), newRaw,
                        jwtService.accessTtlSeconds(), user);
            }
            // Chỉ token bị thay do rotation mới là dấu hiệu đánh cắp. Token đã thu hồi hợp lệ (LOGOUT, đổi/đặt lại
            // mật khẩu, Admin khóa, REUSE_DETECTED) → chỉ báo không hợp lệ, không đăng xuất mọi thiết bị.
            if (token.getRevokedReason() != RevokeReason.ROTATED) {
                metrics.refresh("invalid");
                throw new BusinessException(ErrorCode.REFRESH_TOKEN_INVALID);
            }
            repository.revokeAllOfUser(token.getUserId(), RevokeReason.REUSE_DETECTED, now);
            metrics.refresh("reuse_detected");
            throw new BusinessException(ErrorCode.REFRESH_TOKEN_REUSED);
        }
        if (!token.getExpiresAt().isAfter(now)) {
            metrics.refresh("expired");
            throw new BusinessException(ErrorCode.REFRESH_TOKEN_EXPIRED);
        }
        User user = requireUsableUser(token.getUserId());
        String newRaw = newRawToken();
        RefreshToken next = save(user.getId(), newRaw, token.getFamilyId(), meta);
        token.setRevokedAt(now);
        token.setRevokedReason(RevokeReason.ROTATED);
        token.setReplacedById(next.getId());
        metrics.refresh("success");
        return new IssuedTokens(jwtService.issueAccessToken(user.getId(), user.getRole()), newRaw,
                jwtService.accessTtlSeconds(), user);
    }

    /** Token còn hiệu lực và thuộc user; dùng cho logout / đổi mật khẩu. */
    @Transactional(readOnly = true)
    public Optional<RefreshToken> findActive(String raw, long userId) {
        if (raw == null || raw.isBlank()) {
            return Optional.empty();
        }
        Instant now = time.now();
        return repository.findByTokenHash(hash(raw))
                .filter(t -> t.getUserId() == userId && t.isActiveAt(now));
    }

    @Transactional
    public void revoke(RefreshToken token, RevokeReason reason) {
        repository.findById(token.getId()).filter(t -> t.getRevokedAt() == null).ifPresent(t -> {
            t.setRevokedAt(time.now());
            t.setRevokedReason(reason);
        });
    }

    @Transactional
    public int revokeAll(long userId, RevokeReason reason) {
        return repository.revokeAllOfUser(userId, reason, time.now());
    }

    @Transactional
    public int revokeAllExceptFamily(long userId, UUID keepFamily, RevokeReason reason) {
        return repository.revokeAllOfUserExceptFamily(userId, keepFamily, reason, time.now());
    }

    public long refreshTtlSeconds() {
        return cfg.refreshTtl().toSeconds();
    }

    /** Job hằng ngày: xóa token hết hạn quá 30 ngày. */
    @Transactional
    public int purgeExpired() {
        Instant before = time.now().minus(java.time.Duration.ofDays(30));
        repository.detachExpiredReplacements(before);
        return repository.deleteExpiredBefore(before);
    }

    private boolean withinGrace(RefreshToken token, Instant now) {
        if (token.getRevokedReason() != RevokeReason.ROTATED || token.getReplacedById() == null
                || !token.getRevokedAt().isAfter(now.minus(cfg.refreshReuseGrace()))) {
            return false;
        }
        return repository.findById(token.getReplacedById()).map(r -> r.isActiveAt(now)).orElse(false);
    }

    private User requireUsableUser(long userId) {
        User user = userRepository.findById(userId)
                .filter(u -> !u.isDeleted())
                .orElseThrow(() -> new BusinessException(ErrorCode.REFRESH_TOKEN_INVALID));
        lockService.autoUnlockIfExpired(user);
        if (user.getStatus() == UserStatus.LOCKED) {
            Map<String, Object> extra = new HashMap<>();
            extra.put("reason", user.getLockedReason());
            extra.put("lockedUntil", user.getLockedUntil());
            throw new BusinessException(ErrorCode.ACCOUNT_LOCKED, extra);
        }
        if (user.getStatus() != UserStatus.ACTIVE) {
            throw new BusinessException(ErrorCode.REFRESH_TOKEN_INVALID);
        }
        return user;
    }

    private RefreshToken save(long userId, String raw, UUID familyId, ClientMeta meta) {
        Instant now = time.now();
        RefreshToken t = new RefreshToken();
        t.setUserId(userId);
        t.setTokenHash(hash(raw));
        t.setFamilyId(familyId);
        t.setDeviceInfo(meta == null ? null : meta.userAgent());
        t.setIpAddress(meta == null ? null : meta.ip());
        t.setExpiresAt(now.plus(cfg.refreshTtl()));
        t.setCreatedAt(now);
        return repository.save(t);
    }

    private String newRawToken() {
        byte[] bytes = new byte[32];
        random.nextBytes(bytes);
        return Base64.getUrlEncoder().withoutPadding().encodeToString(bytes);
    }

    static String hash(String raw) {
        try {
            MessageDigest md = MessageDigest.getInstance("SHA-256");
            return HexFormat.of().formatHex(md.digest(raw.getBytes(StandardCharsets.UTF_8)));
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);
        }
    }
}
