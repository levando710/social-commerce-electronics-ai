package com.techmarket.auth.service;

import com.techmarket.auth.entity.OtpCode;
import com.techmarket.auth.entity.OtpPurpose;
import com.techmarket.auth.repository.OtpCodeRepository;
import com.techmarket.common.config.AppProperties;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.common.util.TimeProvider;
import com.techmarket.user.entity.User;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;
import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.time.Duration;
import java.time.Instant;
import java.util.HexFormat;

/**
 * OTP 6 chữ số, lưu HMAC-SHA256 (mục 4.4, Q31). Mọi method chạy trong transaction của người gọi;
 * lỗi nghiệp vụ không đánh dấu rollback-only để người gọi tự quyết định (lưu số lần nhập sai).
 */
@Service
@Transactional(propagation = Propagation.MANDATORY, noRollbackFor = BusinessException.class)
public class OtpService {

    private final OtpCodeRepository repository;
    private final ApplicationEventPublisher events;
    private final TimeProvider time;
    private final AppProperties.Otp cfg;
    private final SecretKeySpec key;
    private final SecureRandom random = new SecureRandom();

    public OtpService(OtpCodeRepository repository, ApplicationEventPublisher events, TimeProvider time,
                      AppProperties props) {
        this.repository = repository;
        this.events = events;
        this.time = time;
        this.cfg = props.otp();
        this.key = new SecretKeySpec(cfg.secret().getBytes(StandardCharsets.UTF_8), "HmacSHA256");
    }

    public long ttlSeconds() {
        return cfg.ttl().toSeconds();
    }

    public long resendIntervalSeconds() {
        return cfg.resendInterval().toSeconds();
    }

    /** OTP mới nhất của (user, purpose) tạo chưa đủ 60 giây → 429 OTP_RESEND_TOO_SOON kèm retryAfter. */
    public void assertCanResend(long userId, OtpPurpose purpose) {
        Instant now = time.now();
        repository.findFirstByUserIdAndPurposeOrderByCreatedAtDescIdDesc(userId, purpose).ifPresent(last -> {
            Instant allowedAt = last.getCreatedAt().plus(cfg.resendInterval());
            if (allowedAt.isAfter(now)) {
                long seconds = (Duration.between(now, allowedAt).toMillis() + 999) / 1000;
                throw BusinessException.retryAfter(ErrorCode.OTP_RESEND_TOO_SOON, seconds);
            }
        });
    }

    /** Vô hiệu OTP cũ, tạo OTP mới và gửi email sau commit. Không kiểm tra giãn cách. */
    public void issue(User user, OtpPurpose purpose) {
        Instant now = time.now();
        repository.invalidateUnused(user.getId(), purpose, now);
        String code = String.format("%06d", random.nextInt(1_000_000));
        OtpCode otp = new OtpCode();
        otp.setUserId(user.getId());
        otp.setPurpose(purpose);
        otp.setCodeHash(hash(code));
        otp.setAttempts(0);
        otp.setExpiresAt(now.plus(cfg.ttl()));
        otp.setCreatedAt(now);
        repository.save(otp);
        events.publishEvent(new OtpIssuedEvent(user.getEmail(), user.getFullName(), purpose, code,
                cfg.ttl().toMinutes()));
    }

    /**
     * Kiểm tra OTP theo thứ tự mục 4.4. Sai mã thì tăng attempts — người gọi phải dùng
     * {@code noRollbackFor = BusinessException.class} để số lần sai được lưu.
     */
    public void verify(long userId, OtpPurpose purpose, String code) {
        Instant now = time.now();
        OtpCode otp = repository.findFirstByUserIdAndPurposeAndUsedAtIsNullOrderByCreatedAtDescIdDesc(userId, purpose)
                .orElseThrow(() -> new BusinessException(ErrorCode.OTP_INVALID));
        if (otp.getAttempts() >= cfg.maxAttempts()) {
            throw new BusinessException(ErrorCode.OTP_TOO_MANY_ATTEMPTS);
        }
        if (otp.getExpiresAt().isBefore(now)) {
            throw new BusinessException(ErrorCode.OTP_EXPIRED);
        }
        boolean match = code != null && MessageDigest.isEqual(
                hash(code).getBytes(StandardCharsets.US_ASCII), otp.getCodeHash().getBytes(StandardCharsets.US_ASCII));
        if (!match) {
            otp.setAttempts(otp.getAttempts() + 1);
            if (otp.getAttempts() >= cfg.maxAttempts()) {
                otp.setUsedAt(now);
                throw new BusinessException(ErrorCode.OTP_TOO_MANY_ATTEMPTS);
            }
            throw new BusinessException(ErrorCode.OTP_INVALID);
        }
        otp.setUsedAt(now);
    }

    private String hash(String code) {
        try {
            Mac mac = Mac.getInstance("HmacSHA256");
            mac.init(key);
            return HexFormat.of().formatHex(mac.doFinal(code.getBytes(StandardCharsets.UTF_8)));
        } catch (GeneralSecurityException e) {
            throw new IllegalStateException(e);
        }
    }
}
