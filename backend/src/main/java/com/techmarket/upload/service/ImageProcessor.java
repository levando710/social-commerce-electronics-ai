package com.techmarket.upload.service;

import com.techmarket.common.config.AppProperties;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import net.coobird.thumbnailator.Thumbnails;
import org.springframework.stereotype.Component;

import javax.imageio.IIOImage;
import javax.imageio.ImageIO;
import javax.imageio.ImageReader;
import javax.imageio.ImageWriteParam;
import javax.imageio.ImageWriter;
import javax.imageio.stream.ImageInputStream;
import javax.imageio.stream.ImageOutputStream;
import java.awt.Color;
import java.awt.Graphics2D;
import java.awt.image.BufferedImage;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.util.Iterator;

/**
 * Xử lý ảnh trước khi lưu (mục 7.2, Q36): kiểm tra magic bytes, chống pixel bomb, xoay theo EXIF,
 * thu nhỏ, encode lại để bỏ toàn bộ metadata (EXIF/GPS/XMP/ICC), tạo thumbnail. Không bao giờ giữ file gốc.
 */
@Component
public class ImageProcessor {

    public record Encoded(byte[] data, String ext, String mime, int width, int height) {
    }

    public record Processed(Encoded main, Encoded thumbnail) {
    }

    private final AppProperties.Upload cfg;

    static {
        ImageIO.scanForPlugins();
        ImageIO.setUseCache(false);
    }

    public ImageProcessor(AppProperties props) {
        this.cfg = props.upload();
    }

    public Processed process(byte[] data) {
        if (detectType(data) == null) {
            throw new BusinessException(ErrorCode.UNSUPPORTED_FILE_TYPE);
        }
        long pixels = readPixelCount(data);
        if (pixels > cfg.maxPixels()) {
            throw BusinessException.validation("files", "Ảnh có độ phân giải quá lớn");
        }
        BufferedImage img;
        try {
            img = resize(Thumbnails.of(new ByteArrayInputStream(data)).useExifOrientation(true).scale(1.0)
                    .asBufferedImage(), cfg.maxDimension());
        } catch (IOException | RuntimeException e) {
            throw new BusinessException(ErrorCode.UNSUPPORTED_FILE_TYPE);
        }
        boolean alpha = img.getColorModel().hasAlpha();
        Encoded main = encode(img, alpha);
        Encoded thumb = encode(resize(img, cfg.thumbnailDimension()), alpha);
        return new Processed(main, thumb);
    }

    /** jpg, png, webp theo magic bytes; null nếu không hỗ trợ. */
    public static String detectType(byte[] d) {
        if (d.length >= 3 && (d[0] & 0xFF) == 0xFF && (d[1] & 0xFF) == 0xD8 && (d[2] & 0xFF) == 0xFF) {
            return "image/jpeg";
        }
        if (d.length >= 8 && (d[0] & 0xFF) == 0x89 && d[1] == 'P' && d[2] == 'N' && d[3] == 'G'
                && d[4] == 0x0D && d[5] == 0x0A && d[6] == 0x1A && d[7] == 0x0A) {
            return "image/png";
        }
        if (d.length >= 12 && d[0] == 'R' && d[1] == 'I' && d[2] == 'F' && d[3] == 'F'
                && d[8] == 'W' && d[9] == 'E' && d[10] == 'B' && d[11] == 'P') {
            return "image/webp";
        }
        return null;
    }

    /** Đọc kích thước từ header mà chưa decode toàn bộ ảnh. */
    private static long readPixelCount(byte[] data) {
        try (ImageInputStream iis = ImageIO.createImageInputStream(new ByteArrayInputStream(data))) {
            Iterator<ImageReader> readers = ImageIO.getImageReaders(iis);
            if (!readers.hasNext()) {
                throw new BusinessException(ErrorCode.UNSUPPORTED_FILE_TYPE);
            }
            ImageReader reader = readers.next();
            try {
                reader.setInput(iis, true, true);
                return (long) reader.getWidth(0) * reader.getHeight(0);
            } finally {
                reader.dispose();
            }
        } catch (IOException | RuntimeException e) {
            if (e instanceof BusinessException be) {
                throw be;
            }
            throw new BusinessException(ErrorCode.UNSUPPORTED_FILE_TYPE);
        }
    }

    private static BufferedImage resize(BufferedImage img, int maxDim) {
        if (Math.max(img.getWidth(), img.getHeight()) <= maxDim) {
            return img;
        }
        try {
            return Thumbnails.of(img).size(maxDim, maxDim).asBufferedImage();
        } catch (IOException e) {
            throw new BusinessException(ErrorCode.UNSUPPORTED_FILE_TYPE);
        }
    }

    private Encoded encode(BufferedImage img, boolean alpha) {
        try {
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            if (alpha) {
                ImageIO.write(img, "png", out);
                return new Encoded(out.toByteArray(), "png", "image/png", img.getWidth(), img.getHeight());
            }
            BufferedImage rgb = img;
            if (img.getType() != BufferedImage.TYPE_INT_RGB) {
                rgb = new BufferedImage(img.getWidth(), img.getHeight(), BufferedImage.TYPE_INT_RGB);
                Graphics2D g = rgb.createGraphics();
                g.setColor(Color.WHITE);
                g.fillRect(0, 0, img.getWidth(), img.getHeight());
                g.drawImage(img, 0, 0, null);
                g.dispose();
            }
            ImageWriter writer = ImageIO.getImageWritersByFormatName("jpeg").next();
            ImageWriteParam param = writer.getDefaultWriteParam();
            param.setCompressionMode(ImageWriteParam.MODE_EXPLICIT);
            param.setCompressionQuality((float) cfg.jpegQuality());
            try (ImageOutputStream ios = ImageIO.createImageOutputStream(out)) {
                writer.setOutput(ios);
                writer.write(null, new IIOImage(rgb, null, null), param);
            } finally {
                writer.dispose();
            }
            return new Encoded(out.toByteArray(), "jpg", "image/jpeg", rgb.getWidth(), rgb.getHeight());
        } catch (IOException e) {
            throw new IllegalStateException("Không encode được ảnh", e);
        }
    }
}
