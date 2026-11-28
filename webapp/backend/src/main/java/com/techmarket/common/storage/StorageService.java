package com.techmarket.common.storage;

/** Lưu file (Q25). Giai đoạn này chỉ có bản lưu local; S3/MinIO chỉ cần thêm implementation. */
public interface StorageService {

    /** Lưu nội dung theo key (vd "2026/10/uuid.jpg"), trả URL công khai. */
    String store(String key, byte[] data, String contentType);

    void delete(String key);

    String url(String key);
}
