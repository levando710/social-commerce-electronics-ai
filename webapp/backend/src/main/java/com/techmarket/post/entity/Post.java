package com.techmarket.post.entity;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EntityListeners;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import lombok.Getter;
import org.hibernate.annotations.DynamicUpdate;
import lombok.Setter;
import org.springframework.data.annotation.CreatedDate;
import org.springframework.data.annotation.LastModifiedDate;
import org.springframework.data.jpa.domain.support.AuditingEntityListener;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.type.SqlTypes;

import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.Map;

/** search_vector (GENERATED) và các bộ đếm được DB quản lý, không ghi từ Java. */
@Entity
// chỉ ghi cột đã đổi: sửa bài đồng thời không được xóa mất deleted_at/status mà quản trị viên vừa ghi
@DynamicUpdate
@EntityListeners(AuditingEntityListener.class)
@Table(name = "posts")
@Getter
@Setter
public class Post {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "author_id", nullable = false)
    private Long authorId;

    @Column(name = "group_id")
    private Long groupId;

    @Column(name = "category_id", nullable = false)
    private Long categoryId;

    @Column(name = "brand_id", nullable = false)
    private Long brandId;

    @Column(name = "model_id")
    private Long modelId;

    @Column(nullable = false)
    private String title;

    @Column(columnDefinition = "text")
    private String description;

    @Column(nullable = false)
    private long price;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private PostCondition condition;

    @Column(name = "condition_percent")
    private Short conditionPercent;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(nullable = false, columnDefinition = "jsonb")
    private Map<String, Object> specs = new LinkedHashMap<>();

    private String accessories;
    private String location;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private PostVisibility visibility = PostVisibility.PUBLIC;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private PostStatus status = PostStatus.AVAILABLE;

    /** Dành cho AI giai đoạn sau, hiện luôn NULL. */
    @Column(name = "suggested_price_min")
    private Long suggestedPriceMin;

    @Column(name = "suggested_price_max")
    private Long suggestedPriceMax;

    @Column(name = "view_count", nullable = false, insertable = false, updatable = false)
    private int viewCount;

    @Column(name = "comment_count", nullable = false, insertable = false, updatable = false)
    private int commentCount;

    @Column(name = "save_count", nullable = false, insertable = false, updatable = false)
    private int saveCount;

    /** Do trigger của post_reactions duy trì. */
    @Column(name = "reaction_count", nullable = false, insertable = false, updatable = false)
    private int reactionCount;

    @CreatedDate
    @Column(name = "created_at", nullable = false, updatable = false)
    private Instant createdAt;

    @LastModifiedDate
    @Column(name = "updated_at", nullable = false)
    private Instant updatedAt;

    @Column(name = "deleted_at")
    private Instant deletedAt;

}
