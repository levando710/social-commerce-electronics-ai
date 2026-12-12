package com.techmarket.common.config;

import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.boot.context.properties.bind.DefaultValue;
import org.springframework.util.StringUtils;

import java.util.stream.Stream;

/** Tài khoản Cloudinary. Để trống cả ba giá trị thì ảnh lưu trên đĩa; chỉ điền một phần thì ứng dụng không chạy. */
@ConfigurationProperties(prefix = "app.cloudinary")
public record CloudinaryProperties(@DefaultValue("") String cloudName, @DefaultValue("") String apiKey,
                                   @DefaultValue("") String apiSecret, @DefaultValue("techswap") String folder) {

    public CloudinaryProperties {
        long filled = Stream.of(cloudName, apiKey, apiSecret).filter(StringUtils::hasText).count();
        if (filled != 0 && filled != 3) {
            throw new IllegalArgumentException(
                    "Cần đủ CLOUDINARY_CLOUD_NAME, CLOUDINARY_API_KEY và CLOUDINARY_API_SECRET, hoặc để trống cả ba");
        }
        if (filled == 3 && !cloudName.matches("[A-Za-z0-9_-]+")) {
            throw new IllegalArgumentException("CLOUDINARY_CLOUD_NAME không hợp lệ");
        }
        if (!folder.matches("[A-Za-z0-9_-]+")) {
            throw new IllegalArgumentException("CLOUDINARY_FOLDER không hợp lệ");
        }
    }

    public boolean configured() {
        return StringUtils.hasText(cloudName);
    }

    /** Không in khóa ra log. */
    @Override
    public String toString() {
        return "CloudinaryProperties[cloudName=" + cloudName + ", folder=" + folder + "]";
    }
}
