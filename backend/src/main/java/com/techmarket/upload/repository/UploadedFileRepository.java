package com.techmarket.upload.repository;

import com.techmarket.upload.entity.UploadedFile;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.time.Instant;
import java.util.List;

public interface UploadedFileRepository extends JpaRepository<UploadedFile, Long> {

    /** File tạo trước :before mà URL không còn được tham chiếu ở đâu (mục 11 — dọn upload mồ côi). */
    @Query(value = """
            SELECT f.* FROM uploaded_files f
            WHERE f.created_at < :before
              AND NOT EXISTS (SELECT 1 FROM post_images pi WHERE pi.url = f.url)
              AND NOT EXISTS (SELECT 1 FROM report_images ri WHERE ri.url = f.url)
              AND NOT EXISTS (SELECT 1 FROM messages m WHERE m.image_url = f.url)
              AND NOT EXISTS (SELECT 1 FROM users u WHERE u.avatar_url = f.url OR u.cover_url = f.url)
              AND NOT EXISTS (SELECT 1 FROM groups g WHERE g.cover_url = f.url)
              AND NOT EXISTS (SELECT 1 FROM brands b WHERE b.logo_url = f.url)
            ORDER BY f.id LIMIT 1000
            """, nativeQuery = true)
    List<UploadedFile> findOrphans(@Param("before") Instant before);
}
