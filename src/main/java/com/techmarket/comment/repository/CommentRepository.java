package com.techmarket.comment.repository;

import com.techmarket.comment.entity.Comment;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.time.Instant;
import java.util.Optional;

public interface CommentRepository extends JpaRepository<Comment, Long> {

    @Query("select c from Comment c where c.id = :id and c.deletedAt is null")
    Optional<Comment> findActive(@Param("id") long id);

    /** Xóa mềm các trả lời chưa xóa của bình luận gốc (Q14); trả số dòng bị xóa. */
    @Modifying(flushAutomatically = true)
    @Query("update Comment c set c.deletedAt = :now where c.parentId = :parentId and c.deletedAt is null")
    int softDeleteReplies(@Param("parentId") long parentId, @Param("now") Instant now);
}
