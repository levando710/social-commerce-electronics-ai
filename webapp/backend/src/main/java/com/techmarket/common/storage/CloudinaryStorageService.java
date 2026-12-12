package com.techmarket.common.storage;

import com.fasterxml.jackson.databind.JsonNode;
import com.techmarket.common.config.CloudinaryProperties;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.common.util.TimeProvider;
import lombok.extern.slf4j.Slf4j;
import org.springframework.core.io.ByteArrayResource;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;
import org.springframework.web.client.RestClientResponseException;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;
import java.util.Map;
import java.util.TreeMap;
import java.util.stream.Collectors;

/**
 * Lưu ảnh trên Cloudinary. Ảnh đã được ImageProcessor xử lý nên URL trả về không kèm phép biến đổi nào:
 * Cloudinary phục vụ đúng các byte đã gửi lên.
 */
@Slf4j
public class CloudinaryStorageService implements StorageService {

    private static final String API = "https://api.cloudinary.com/v1_1/";
    private static final String DELIVERY = "https://res.cloudinary.com/";

    private final CloudinaryProperties settings;
    private final LocalStorageService local;
    private final TimeProvider time;
    private final RestClient http;

    CloudinaryStorageService(CloudinaryProperties settings, LocalStorageService local, TimeProvider time,
                             RestClient.Builder builder) {
        this.settings = settings;
        this.local = local;
        this.time = time;
        this.http = builder.baseUrl(API + settings.cloudName() + "/image").build();
    }

    @Override
    public String store(String key, byte[] data, String contentType) {
        MultiValueMap<String, Object> body = signed(Map.of("public_id", publicId(key)));
        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.parseMediaType(contentType));
        headers.setContentDispositionFormData("file", fileName(key));
        body.add("file", new HttpEntity<>(new ByteArrayResource(data), headers));
        try {
            http.post().uri("/upload").contentType(MediaType.MULTIPART_FORM_DATA).body(body)
                    .retrieve().toBodilessEntity();
        } catch (RestClientException e) {
            log.error("Không tải được ảnh {} lên Cloudinary: {}", key, reason(e));
            throw new BusinessException(ErrorCode.STORAGE_UNAVAILABLE);
        }
        return url(key);
    }

    /** Xóa cả bản trên đĩa: ảnh tải lên trước khi chuyển sang Cloudinary vẫn còn file cục bộ. */
    @Override
    public void delete(String key) {
        local.delete(key);
        try {
            JsonNode reply = http.post().uri("/destroy").contentType(MediaType.MULTIPART_FORM_DATA)
                    .body(signed(Map.of("public_id", publicId(key), "invalidate", "true")))
                    .retrieve().body(JsonNode.class);
            String result = reply == null ? "" : reply.path("result").asText();
            if (!"ok".equals(result) && !"not found".equals(result)) {
                log.warn("Cloudinary không xóa ảnh {}: {}", key, result);
            }
        } catch (RestClientException e) {
            log.warn("Không xóa được ảnh {} trên Cloudinary: {}", key, reason(e));
        }
    }

    /** "v1" ngăn Cloudinary hiểu nhầm tên thư mục là phép biến đổi ảnh. */
    @Override
    public String url(String key) {
        return DELIVERY + settings.cloudName() + "/image/upload/v1/" + settings.folder() + "/" + key;
    }

    private MultiValueMap<String, Object> signed(Map<String, String> params) {
        Map<String, String> signed = new TreeMap<>(params);
        signed.put("timestamp", Long.toString(time.now().getEpochSecond()));
        MultiValueMap<String, Object> body = new LinkedMultiValueMap<>();
        signed.forEach(body::add);
        body.add("api_key", settings.apiKey());
        body.add("signature", sign(signed, settings.apiSecret()));
        return body;
    }

    /** SHA-1 của các tham số xếp theo tên, nối với API secret. */
    static String sign(Map<String, String> params, String secret) {
        String text = new TreeMap<>(params).entrySet().stream()
                .map(e -> e.getKey() + "=" + e.getValue()).collect(Collectors.joining("&")) + secret;
        try {
            return HexFormat.of().formatHex(
                    MessageDigest.getInstance("SHA-1").digest(text.getBytes(StandardCharsets.UTF_8)));
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);
        }
    }

    /** public_id không có đuôi file; đuôi trong URL cho biết định dạng cần trả về. */
    private String publicId(String key) {
        int dot = key.lastIndexOf('.');
        return settings.folder() + "/" + (dot > key.lastIndexOf('/') ? key.substring(0, dot) : key);
    }

    private static String fileName(String key) {
        return key.substring(key.lastIndexOf('/') + 1);
    }

    private static String reason(RestClientException e) {
        return e instanceof RestClientResponseException r
                ? "HTTP " + r.getStatusCode().value() + " " + r.getResponseBodyAsString() : e.getMessage();
    }
}
