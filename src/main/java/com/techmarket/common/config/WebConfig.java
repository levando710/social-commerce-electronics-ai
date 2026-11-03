package com.techmarket.common.config;

import com.techmarket.common.storage.LocalStorageService;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.servlet.config.annotation.ResourceHandlerRegistry;
import org.springframework.web.servlet.config.annotation.WebMvcConfigurer;

/** Phục vụ ảnh đã lưu local qua /files/**. */
@Configuration
public class WebConfig implements WebMvcConfigurer {

    private final LocalStorageService storage;

    public WebConfig(LocalStorageService storage) {
        this.storage = storage;
    }

    @Override
    public void addResourceHandlers(ResourceHandlerRegistry registry) {
        registry.addResourceHandler("/files/**")
                .addResourceLocations(storage.root().toUri().toString() + "/")
                .setCachePeriod(86400);
    }
}
