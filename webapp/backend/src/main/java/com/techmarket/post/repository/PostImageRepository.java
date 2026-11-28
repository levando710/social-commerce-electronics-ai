package com.techmarket.post.repository;

import com.techmarket.post.entity.PostImage;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.util.List;

public interface PostImageRepository extends JpaRepository<PostImage, Long> {

    List<PostImage> findByPostIdOrderBySortOrder(Long postId);

    @Modifying(flushAutomatically = true)
    @Query("delete from PostImage i where i.postId = :postId")
    void deleteByPostId(@Param("postId") Long postId);
}
