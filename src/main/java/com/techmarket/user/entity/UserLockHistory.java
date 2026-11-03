package com.techmarket.user.entity;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import lombok.Getter;
import lombok.Setter;

import java.time.Instant;

/** Lịch sử khóa/mở khóa tài khoản (Q6), phục vụ ADM-03 lockHistory. */
@Entity
@Table(name = "user_lock_history")
@Getter
@Setter
public class UserLockHistory {

    public static final String LOCK = "LOCK";
    public static final String UNLOCK = "UNLOCK";
    public static final String SOURCE_MANUAL = "MANUAL";
    public static final String SOURCE_REPORT = "REPORT";
    public static final String SOURCE_AUTO_EXPIRE = "AUTO_EXPIRE";

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "user_id", nullable = false)
    private Long userId;

    @Column(nullable = false)
    private String action;

    private String reason;

    @Column(name = "locked_until")
    private Instant lockedUntil;

    @Column(nullable = false)
    private String source;

    @Column(name = "report_id")
    private Long reportId;

    /** NULL khi AUTO_EXPIRE. */
    @Column(name = "performed_by")
    private Long performedBy;

    @Column(name = "created_at", nullable = false, updatable = false)
    private Instant createdAt;
}
