package com.techmarket.common.storage;

import com.techmarket.common.config.CloudinaryProperties;
import com.techmarket.common.util.TimeProvider;
import lombok.extern.slf4j.Slf4j;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Primary;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.web.client.RestClient;

import java.time.Duration;

/** Chọn nơi lưu ảnh mới: Cloudinary khi có khóa, ngược lại là đĩa cục bộ. */
@Slf4j
@Configuration
public class StorageConfig {

    private static final Duration CONNECT_TIMEOUT = Duration.ofSeconds(5);
    private static final Duration READ_TIMEOUT = Duration.ofSeconds(30);

    @Bean
    @Primary
    public StorageService imageStorage(CloudinaryProperties cloudinary, LocalStorageService local, TimeProvider time,
                                       RestClient.Builder builder) {
        if (!cloudinary.configured()) {
            log.info("Ảnh mới lưu trên đĩa tại {}", local.root());
            return local;
        }
        log.info("Ảnh mới lưu trên Cloudinary, cloud {}", cloudinary.cloudName());
        var factory = new SimpleClientHttpRequestFactory();
        factory.setConnectTimeout(CONNECT_TIMEOUT);
        factory.setReadTimeout(READ_TIMEOUT);
        return new CloudinaryStorageService(cloudinary, local, time, builder.requestFactory(factory));
    }
}
