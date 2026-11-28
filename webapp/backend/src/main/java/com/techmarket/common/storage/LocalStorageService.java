package com.techmarket.common.storage;

import com.techmarket.common.config.AppProperties;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;

/** Lưu file trên đĩa tại app.upload.local-dir, phục vụ qua /files/**. */
@Slf4j
@Service
public class LocalStorageService implements StorageService {

    private final Path root;
    private final String baseUrl;

    public LocalStorageService(AppProperties props) {
        this.root = Path.of(props.upload().localDir()).toAbsolutePath().normalize();
        String base = props.upload().baseUrl();
        this.baseUrl = base.endsWith("/") ? base.substring(0, base.length() - 1) : base;
    }

    public Path root() {
        return root;
    }

    @Override
    public String store(String key, byte[] data, String contentType) {
        Path target = resolve(key);
        try {
            Files.createDirectories(target.getParent());
            Files.write(target, data);
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
        return url(key);
    }

    @Override
    public void delete(String key) {
        try {
            Files.deleteIfExists(resolve(key));
        } catch (IOException e) {
            log.warn("Không xóa được file {}: {}", key, e.getMessage());
        }
    }

    @Override
    public String url(String key) {
        return baseUrl + "/" + key;
    }

    public Path resolve(String key) {
        Path p = root.resolve(key).normalize();
        if (!p.startsWith(root)) {
            throw new IllegalArgumentException("Key không hợp lệ");
        }
        return p;
    }
}
