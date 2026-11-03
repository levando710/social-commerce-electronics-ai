package com.techmarket.user.repository;

import com.techmarket.user.entity.User;
import jakarta.persistence.LockModeType;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.time.Instant;
import java.util.List;
import java.util.Optional;

public interface UserRepository extends JpaRepository<User, Long> {

    @Query("select u from User u where lower(u.email) = lower(:email)")
    Optional<User> findByEmailIgnoreCase(@Param("email") String email);

    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select u from User u where u.id = :id")
    Optional<User> findByIdForUpdate(@Param("id") Long id);

    @Query("""
            select u from User u
            where u.status = com.techmarket.user.entity.UserStatus.LOCKED
              and u.lockedUntil is not null and u.lockedUntil <= :now and u.deletedAt is null
            """)
    List<User> findLockedExpired(@Param("now") Instant now);

    @Query(value = """
            SELECT id FROM users
            WHERE status = 'PENDING_VERIFY' AND created_at < :before
            ORDER BY id LIMIT 500
            """, nativeQuery = true)
    List<Long> findStalePendingIds(@Param("before") Instant before);

    /** Tính lại rating_avg (HALF_UP 1 chữ số) và rating_count từ user_ratings — an toàn đồng thời. */
    @Modifying
    @Query(value = """
            UPDATE users SET
              rating_avg = COALESCE((SELECT ROUND(AVG(stars)::numeric, 1) FROM user_ratings WHERE ratee_id = :id), 0),
              rating_count = (SELECT COUNT(*) FROM user_ratings WHERE ratee_id = :id)
            WHERE id = :id
            """, nativeQuery = true)
    void recalcRating(@Param("id") long id);
}
