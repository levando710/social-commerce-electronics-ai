package com.techmarket.upload.service;

import com.techmarket.common.storage.LocalStorageService;
import com.techmarket.common.storage.StorageService;
import com.techmarket.support.IntegrationTest;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.transaction.support.TransactionTemplate;

import java.nio.file.Files;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

import static org.assertj.core.api.Assertions.assertThat;

class CloudinaryImporterTest extends IntegrationTest {

    private static final String CLOUD = "https://res.cloudinary.com/demo/image/upload/v1/techswap/";

    @Autowired
    private LocalStorageService local;
    @Autowired
    private TransactionTemplate tx;

    @Test
    void movesUrlsKeepsLocalFilesAndLeavesFailedImagesUntouched() throws Exception {
        TestUser user = createUser("cloud");
        String avatar = upload(user, "AVATAR");
        String missing = upload(user, "COVER");
        mvc.perform(authed(patchJson("/api/v1/users/me/images", Map.of("avatarUrl", avatar, "coverUrl", missing)), user));
        String key = avatar.substring(local.url("").length());
        Files.delete(local.resolve(missing.substring(local.url("").length())));

        FakeCloud cloud = new FakeCloud();
        CloudinaryImporter importer = new CloudinaryImporter(cloud, local, jdbc, tx);
        assertThat(importer.importAll()).isPositive();

        assertThat(cloud.files.get(key)).isEqualTo(Files.readAllBytes(local.resolve(key)));
        assertThat(jdbc.queryForMap("SELECT avatar_url, cover_url FROM users WHERE id = ?", user.id()))
                .containsEntry("avatar_url", CLOUD + key).containsEntry("cover_url", missing);
        assertThat(jdbc.queryForObject("SELECT thumbnail_url FROM uploaded_files WHERE url = ?", String.class,
                CLOUD + key)).startsWith(CLOUD).contains("_thumb.");

        cloud.files.clear();
        importer.importAll();
        assertThat(cloud.files).doesNotContainKey(key);
    }

    private static final class FakeCloud implements StorageService {

        private final Map<String, byte[]> files = new ConcurrentHashMap<>();

        @Override
        public String store(String key, byte[] data, String contentType) {
            files.put(key, data);
            return url(key);
        }

        @Override
        public void delete(String key) {
            files.remove(key);
        }

        @Override
        public String url(String key) {
            return CLOUD + key;
        }
    }
}
