package com.techmarket.auth.repository;

import com.techmarket.auth.entity.RefreshToken;
import com.techmarket.auth.entity.RevokeReason;
import jakarta.persistence.LockModeType;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.time.Instant;
import java.util.Optional;
import java.util.UUID;

public interface RefreshTokenRepository extends JpaRepository<RefreshToken, Long> {

    Optional<RefreshToken> findByTokenHash(String tokenHash);

    /** SELECT ... FOR UPDATE để hai request cùng một token không cùng rotate (mục 4.2). */
    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select t from RefreshToken t where t.tokenHash = :hash")
    Optional<RefreshToken> findByTokenHashForUpdate(@Param("hash") String hash);

    @Modifying(flushAutomatically = true, clearAutomatically = true)
    @Query("""
            update RefreshToken t set t.revokedAt = :now, t.revokedReason = :reason
            where t.userId = :userId and t.revokedAt is null
            """)
    int revokeAllOfUser(@Param("userId") long userId, @Param("reason") RevokeReason reason,
                        @Param("now") Instant now);

    @Modifying(flushAutomatically = true, clearAutomatically = true)
    @Query("""
            update RefreshToken t set t.revokedAt = :now, t.revokedReason = :reason
            where t.userId = :userId and t.revokedAt is null and t.familyId <> :keepFamily
            """)
    int revokeAllOfUserExceptFamily(@Param("userId") long userId, @Param("keepFamily") UUID keepFamily,
                                    @Param("reason") RevokeReason reason, @Param("now") Instant now);

    @Modifying
    @Query(value = """
            UPDATE refresh_tokens SET replaced_by_id = NULL
            WHERE replaced_by_id IN (SELECT id FROM refresh_tokens WHERE expires_at < :before)
            """, nativeQuery = true)
    int detachExpiredReplacements(@Param("before") Instant before);

    @Modifying
    @Query(value = "DELETE FROM refresh_tokens WHERE expires_at < :before", nativeQuery = true)
    int deleteExpiredBefore(@Param("before") Instant before);
}
