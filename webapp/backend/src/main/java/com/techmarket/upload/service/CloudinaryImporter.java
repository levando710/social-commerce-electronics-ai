package com.techmarket.upload.service;

import com.techmarket.common.storage.CloudinaryStorageService;
import com.techmarket.common.storage.LocalStorageService;
import com.techmarket.common.storage.StorageService;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.context.annotation.Profile;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;
import org.springframework.transaction.support.TransactionTemplate;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;

/**
 * Đưa ảnh đang lưu trên đĩa lên Cloudinary và sửa mọi URL trong CSDL. Chỉ chạy với profile "cloudinary-import".
 * Mỗi ảnh là một giao dịch nên bị ngắt giữa chừng thì chạy lại sẽ làm tiếp. File trên đĩa được giữ nguyên.
 * Chạy xong cần lập lại chỉ mục AI vì vector ảnh gắn với URL.
 */
@Slf4j
@Component
@Profile("cloudinary-import")
@RequiredArgsConstructor
public class CloudinaryImporter implements ApplicationRunner {

    private static final List<String> URL_COLUMNS = List.of(
            "uploaded_files.url", "uploaded_files.thumbnail_url", "post_images.url", "post_images.thumbnail_url",
            "users.avatar_url", "users.cover_url", "groups.cover_url", "brands.logo_url",
            "messages.image_url", "report_images.url");

    private final StorageService storage;
    private final LocalStorageService local;
    private final JdbcTemplate jdbc;
    private final TransactionTemplate tx;

    @Override
    public void run(ApplicationArguments args) {
        if (!(storage instanceof CloudinaryStorageService)) {
            throw new IllegalStateException("Profile cloudinary-import cần cấu hình CLOUDINARY_*");
        }
        importAll();
    }

    /** Trả về số ảnh không chuyển được. */
    int importAll() {
        List<StoredImage> images = jdbc.query("""
                SELECT url, storage_key, mime_type, thumbnail_url, thumbnail_key FROM uploaded_files
                WHERE starts_with(url, ?) ORDER BY id""", (rs, row) -> new StoredImage(
                rs.getString("url"), rs.getString("storage_key"), rs.getString("mime_type"),
                rs.getString("thumbnail_url"), rs.getString("thumbnail_key")), local.url(""));
        int failed = 0;
        for (int i = 0; i < images.size(); i++) {
            StoredImage image = images.get(i);
            try {
                move(image);
            } catch (IOException | RuntimeException e) {
                failed++;
                log.warn("Không chuyển được ảnh {}: {}", image.key(), e.toString());
            }
            if ((i + 1) % 50 == 0) {
                log.info("Đã xử lý {}/{} ảnh", i + 1, images.size());
            }
        }
        log.info("Chuyển ảnh sang Cloudinary xong: {} thành công, {} lỗi", images.size() - failed, failed);
        return failed;
    }

    private void move(StoredImage image) throws IOException {
        String url = upload(image.key(), image.mime());
        String thumbnail = image.thumbnailKey() == null ? null : upload(image.thumbnailKey(), null);
        tx.executeWithoutResult(status -> {
            replace(image.url(), url);
            if (thumbnail != null) {
                replace(image.thumbnailUrl(), thumbnail);
            }
        });
    }

    private String upload(String key, String mime) throws IOException {
        Path file = local.resolve(key);
        String type = mime != null ? mime : mimeOf(key);
        return storage.store(key, Files.readAllBytes(file), type);
    }

    private static String mimeOf(String key) {
        String ext = key.substring(key.lastIndexOf('.') + 1);
        return "image/" + ("jpg".equals(ext) ? "jpeg" : ext);
    }

    private void replace(String from, String to) {
        for (String column : URL_COLUMNS) {
            String[] parts = column.split("\\.");
            jdbc.update("UPDATE " + parts[0] + " SET " + parts[1] + " = ? WHERE " + parts[1] + " = ?", to, from);
        }
        // Kết quả tìm kiếm đã lưu trong lịch sử trò chuyện với trợ lý AI.
        jdbc.update("""
                UPDATE ai_turns SET results = replace(results::text, ?, ?)::jsonb
                WHERE position(? in results::text) > 0""", from, to, from);
    }

    private record StoredImage(String url, String key, String mime, String thumbnailUrl, String thumbnailKey) {
    }
}
