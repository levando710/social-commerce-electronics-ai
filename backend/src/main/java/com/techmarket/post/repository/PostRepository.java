package com.techmarket.post.repository;

import com.techmarket.post.entity.Post;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.util.Optional;

public interface PostRepository extends JpaRepository<Post, Long> {

    @Query("select p from Post p where p.id = :id and p.deletedAt is null")
    Optional<Post> findActive(@Param("id") long id);

    @Modifying
    @Query(value = "UPDATE posts SET view_count = view_count + 1 WHERE id = :id", nativeQuery = true)
    void incrementViewCount(@Param("id") long id);

    @Modifying
    @Query(value = "UPDATE posts SET save_count = save_count + :delta WHERE id = :id", nativeQuery = true)
    void addSaveCount(@Param("id") long id, @Param("delta") int delta);

    @Modifying
    @Query(value = "UPDATE posts SET comment_count = GREATEST(comment_count + :delta, 0) WHERE id = :id",
            nativeQuery = true)
    void addCommentCount(@Param("id") long id, @Param("delta") int delta);
}
