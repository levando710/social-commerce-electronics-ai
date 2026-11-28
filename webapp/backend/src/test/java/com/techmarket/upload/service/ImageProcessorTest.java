package com.techmarket.upload.service;

import com.techmarket.common.config.AppProperties;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.support.TestImages;
import org.junit.jupiter.api.Test;
import org.springframework.util.unit.DataSize;

import java.nio.charset.StandardCharsets;
import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

class ImageProcessorTest {

    private final ImageProcessor processor = new ImageProcessor(new AppProperties(null, null, null, null,
            new AppProperties.Upload(DataSize.ofMegabytes(5), List.of("image/jpeg", "image/png", "image/webp"),
                    "http://localhost/files", "./uploads", 40_000_000L, 2048, 400, 0.85),
            null, null, "Asia/Ho_Chi_Minh", null, null, null, null, null));

    @Test
    void detectsTypeByMagicBytes() {
        assertThat(ImageProcessor.detectType(TestImages.jpeg(4, 4))).isEqualTo("image/jpeg");
        assertThat(ImageProcessor.detectType(TestImages.png(4, 4, false))).isEqualTo("image/png");
        assertThat(ImageProcessor.detectType("GIF89a....".getBytes(StandardCharsets.US_ASCII))).isNull();
        assertThat(ImageProcessor.detectType(new byte[0])).isNull();
    }

    @Test
    void resizesToMaxDimensionAndMakesThumbnail() {
        ImageProcessor.Processed p = processor.process(TestImages.jpeg(3000, 1500));
        assertThat(p.main().width()).isEqualTo(2048);
        assertThat(p.main().height()).isEqualTo(1024);
        assertThat(Math.max(p.thumbnail().width(), p.thumbnail().height())).isEqualTo(400);
        assertThat(p.main().mime()).isEqualTo("image/jpeg");
    }

    @Test
    void keepsSmallImageSizeAndAlpha() {
        ImageProcessor.Processed p = processor.process(TestImages.png(300, 200, true));
        assertThat(p.main().width()).isEqualTo(300);
        assertThat(p.main().mime()).isEqualTo("image/png");
    }

    @Test
    void stripsExif() {
        ImageProcessor.Processed p = processor.process(TestImages.jpegWithGps(50, 50));
        assertThat(TestImages.containsExif(p.main().data())).isFalse();
    }

    @Test
    void rejectsPixelBombAndGarbage() {
        assertThatThrownBy(() -> processor.process(TestImages.hugePng(8000, 6000)))
                .isInstanceOfSatisfying(BusinessException.class,
                        e -> assertThat(e.getCode()).isEqualTo(ErrorCode.VALIDATION_ERROR));
        assertThatThrownBy(() -> processor.process("not an image".getBytes(StandardCharsets.US_ASCII)))
                .isInstanceOfSatisfying(BusinessException.class,
                        e -> assertThat(e.getCode()).isEqualTo(ErrorCode.UNSUPPORTED_FILE_TYPE));
    }
}
