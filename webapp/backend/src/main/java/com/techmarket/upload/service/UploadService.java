package com.techmarket.upload.service;

import com.techmarket.common.config.AppProperties;
import com.techmarket.common.db.SqlArrays;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.common.metrics.AppMetrics;
import com.techmarket.common.ratelimit.RateLimitService;
import com.techmarket.common.storage.StorageService;
import com.techmarket.common.util.TimeProvider;
import com.techmarket.upload.dto.UploadResult;
import com.techmarket.upload.entity.UploadPurpose;
import com.techmarket.upload.entity.UploadedFile;
import com.techmarket.upload.repository.UploadedFileRepository;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.time.ZoneId;
import java.time.format.DateTimeFormatter;
import java.time.Instant;
import java.util.ArrayList;
import java.util.Collection;
import java.util.HashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.ExecutorService;

@Service
public class UploadService {

    private static final DateTimeFormatter DIR = DateTimeFormatter.ofPattern("yyyy/MM");

    private final ImageProcessor processor;
    private final StorageService storage;
    private final UploadedFileRepository repository;
    private final NamedParameterJdbcTemplate jdbc;
    private final RateLimitService rateLimit;
    private final AppMetrics metrics;
    private final ExecutorService executor;
    private final TimeProvider time;
    private final ZoneId zone;
    private final long maxFileSize;

    public UploadService(ImageProcessor processor, StorageService storage, UploadedFileRepository repository,
                         NamedParameterJdbcTemplate jdbc, RateLimitService rateLimit, AppMetrics metrics,
                         @Qualifier("imageProcessingExecutor") ExecutorService executor, TimeProvider time,
                         ZoneId appZone, AppProperties props) {
        this.processor = processor;
        this.storage = storage;
        this.repository = repository;
        this.jdbc = jdbc;
        this.rateLimit = rateLimit;
        this.metrics = metrics;
        this.executor = executor;
        this.time = time;
        this.zone = appZone;
        this.maxFileSize = props.upload().maxFileSize().toBytes();
    }

    /**
     * UPL-01. Rate limit "upload-file" đếm theo số file (mục 4.6).
     * Không mở giao dịch chung để không giữ kết nối CSDL khi chờ kho ảnh. Nếu một ảnh lỗi, các ảnh đã lưu trước đó
     * thành file mồ côi và được purgeOrphans dọn.
     */
    public List<UploadResult> upload(long userId, boolean admin, UploadPurpose purpose, List<MultipartFile> files) {
        if (purpose == UploadPurpose.BRAND && !admin) {
            throw new BusinessException(ErrorCode.FORBIDDEN);
        }
        List<MultipartFile> nonEmpty = files == null ? List.of()
                : files.stream().filter(f -> f != null && !f.isEmpty()).toList();
        if (nonEmpty.isEmpty()) {
            throw BusinessException.validation("files", "Cần ít nhất 1 ảnh");
        }
        if (nonEmpty.size() > purpose.maxFiles()) {
            throw new BusinessException(ErrorCode.TOO_MANY_FILES);
        }
        for (MultipartFile f : nonEmpty) {
            if (f.getSize() > maxFileSize) {
                throw new BusinessException(ErrorCode.FILE_TOO_LARGE);
            }
        }
        rateLimit.checkUser("upload-file", userId, nonEmpty.size());
        List<UploadResult> results = new ArrayList<>();
        for (MultipartFile f : nonEmpty) {
            byte[] bytes;
            try {
                bytes = f.getBytes();
            } catch (IOException e) {
                throw BusinessException.validation("files", "Không đọc được file");
            }
            ImageProcessor.Processed p = metrics.timeUpload(purpose.name(), () -> processAsync(bytes));
            results.add(save(userId, purpose, p));
        }
        return results;
    }

    /** URL phải do chính người gọi upload với đúng purpose; sai → 400 INVALID_IMAGE_URL (Q7). */
    @Transactional(readOnly = true)
    public void assertOwnedUrls(long userId, Collection<String> urls, UploadPurpose purpose) {
        if (urls == null || urls.isEmpty()) {
            return;
        }
        Set<String> distinct = new LinkedHashSet<>(urls);
        if (distinct.stream().anyMatch(u -> u == null || u.isBlank())) {
            throw new BusinessException(ErrorCode.INVALID_IMAGE_URL);
        }
        Integer n = jdbc.queryForObject("""
                        SELECT count(*) FROM uploaded_files
                        WHERE owner_id = :owner AND purpose = :purpose AND url = ANY(:urls)""",
                new MapSqlParameterSource("owner", userId).addValue("purpose", purpose.name())
                        .addValue("urls", SqlArrays.text(distinct), SqlArrays.arrayType()),
                Integer.class);
        if (n == null || n != distinct.size()) {
            throw new BusinessException(ErrorCode.INVALID_IMAGE_URL);
        }
    }

    /** url → thumbnail_url. */
    @Transactional(readOnly = true)
    public Map<String, String> thumbnails(Collection<String> urls) {
        Map<String, String> map = new HashMap<>();
        if (urls == null || urls.isEmpty()) {
            return map;
        }
        jdbc.query("SELECT url, thumbnail_url FROM uploaded_files WHERE url = ANY(:urls)",
                new MapSqlParameterSource().addValue("urls", SqlArrays.text(urls), SqlArrays.arrayType()),
                rs -> {
                    map.put(rs.getString("url"), rs.getString("thumbnail_url"));
                });
        return map;
    }

    /** Job hằng ngày 04:00: xóa file mồ côi tạo quá 24 giờ. */
    @Transactional
    public int purgeOrphans() {
        List<UploadedFile> orphans = repository.findOrphans(time.now().minus(java.time.Duration.ofHours(24)));
        for (UploadedFile f : orphans) {
            storage.delete(f.getStorageKey());
            if (f.getThumbnailKey() != null) {
                storage.delete(f.getThumbnailKey());
            }
        }
        repository.deleteAll(orphans);
        return orphans.size();
    }

    private ImageProcessor.Processed processAsync(byte[] bytes) {
        try {
            return executor.submit(() -> processor.process(bytes)).get();
        } catch (ExecutionException e) {
            if (e.getCause() instanceof RuntimeException re) {
                throw re;
            }
            throw new IllegalStateException(e.getCause());
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new IllegalStateException(e);
        }
    }

    private UploadResult save(long userId, UploadPurpose purpose, ImageProcessor.Processed p) {
        Instant now = time.now();
        String base = DIR.format(now.atZone(zone)) + "/" + UUID.randomUUID();
        String key = base + "." + p.main().ext();
        String thumbKey = base + "_thumb." + p.thumbnail().ext();
        String url = storage.store(key, p.main().data(), p.main().mime());
        String thumbUrl;
        try {
            thumbUrl = storage.store(thumbKey, p.thumbnail().data(), p.thumbnail().mime());
        } catch (RuntimeException e) {
            storage.delete(key);
            throw e;
        }
        UploadedFile f = new UploadedFile();
        f.setOwnerId(userId);
        f.setPurpose(purpose);
        f.setUrl(url);
        f.setStorageKey(key);
        f.setMimeType(p.main().mime());
        f.setSizeBytes(p.main().data().length);
        f.setWidth(p.main().width());
        f.setHeight(p.main().height());
        f.setThumbnailUrl(thumbUrl);
        f.setThumbnailKey(thumbKey);
        f.setCreatedAt(now);
        repository.save(f);
        return new UploadResult(url, thumbUrl, p.main().width(), p.main().height());
    }
}
