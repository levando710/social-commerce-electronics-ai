package com.techmarket.user.repository;

import com.techmarket.user.entity.UserLockHistory;
import org.springframework.data.jpa.repository.JpaRepository;

public interface UserLockHistoryRepository extends JpaRepository<UserLockHistory, Long> {
}
