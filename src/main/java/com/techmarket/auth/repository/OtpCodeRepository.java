package com.techmarket.auth.repository;

import com.techmarket.auth.entity.OtpCode;
import com.techmarket.auth.entity.OtpPurpose;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.time.Instant;
import java.util.Optional;

public interface OtpCodeRepository extends JpaRepository<OtpCode, Long> {

    Optional<OtpCode> findFirstByUserIdAndPurposeOrderByCreatedAtDescIdDesc(Long userId, OtpPurpose purpose);

    Optional<OtpCode> findFirstByUserIdAndPurposeAndUsedAtIsNullOrderByCreatedAtDescIdDesc(Long userId,
                                                                                             OtpPurpose purpose);

    /** Vô hiệu mọi OTP chưa dùng của (user, purpose) trước khi tạo mã mới. */
    @Modifying(flushAutomatically = true, clearAutomatically = true)
    @Query("""
            update OtpCode o set o.usedAt = :now
            where o.userId = :userId and o.purpose = :purpose and o.usedAt is null
            """)
    int invalidateUnused(@Param("userId") long userId, @Param("purpose") OtpPurpose purpose,
                         @Param("now") Instant now);

    @Modifying
    @Query(value = "DELETE FROM otp_codes WHERE created_at < :before", nativeQuery = true)
    int deleteCreatedBefore(@Param("before") Instant before);

    @Modifying
    @Query(value = "DELETE FROM otp_codes WHERE user_id = :userId", nativeQuery = true)
    int deleteByUserId(@Param("userId") long userId);
}
