package com.techmarket.post.entity;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import lombok.Getter;
import lombok.Setter;

@Entity
@Table(name = "post_images")
@Getter
@Setter
public class PostImage {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "post_id", nullable = false)
    private Long postId;

    @Column(nullable = false)
    private String url;

    @Column(name = "thumbnail_url", nullable = false)
    private String thumbnailUrl;

    /** 0..n-1; ảnh 0 là ảnh bìa. */
    @Column(name = "sort_order", nullable = false)
    private short sortOrder;
}
