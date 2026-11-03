package com.techmarket.support;

import javax.imageio.ImageIO;
import java.awt.Color;
import java.awt.Graphics2D;
import java.awt.image.BufferedImage;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;

/** Sinh ảnh test trong bộ nhớ. */
public final class TestImages {

    private TestImages() {
    }

    public static byte[] jpeg(int w, int h) {
        return write(colored(w, h, BufferedImage.TYPE_INT_RGB), "jpg");
    }

    public static byte[] png(int w, int h, boolean alpha) {
        return write(colored(w, h, alpha ? BufferedImage.TYPE_INT_ARGB : BufferedImage.TYPE_INT_RGB), "png");
    }

    /** Ảnh 1 bit, nén rất nhỏ nhưng có độ phân giải lớn — dùng thử "pixel bomb". */
    public static byte[] hugePng(int w, int h) {
        return write(new BufferedImage(w, h, BufferedImage.TYPE_BYTE_BINARY), "png");
    }

    /** JPEG có segment APP1 EXIF chứa thẻ GPS (GPSLatitudeRef = "N"). */
    public static byte[] jpegWithGps(int w, int h) {
        byte[] jpeg = jpeg(w, h);
        ByteBuffer tiff = ByteBuffer.allocate(44);
        tiff.put("MM".getBytes(StandardCharsets.US_ASCII)).putShort((short) 42).putInt(8);
        // IFD0: 1 entry — GPSInfo (0x8825) LONG trỏ tới GPS IFD tại offset 26
        tiff.putShort((short) 1).putShort((short) 0x8825).putShort((short) 4).putInt(1).putInt(26).putInt(0);
        // GPS IFD: GPSLatitudeRef ASCII "N"
        tiff.putShort((short) 1).putShort((short) 0x0001).putShort((short) 2).putInt(2)
                .put(new byte[]{'N', 0, 0, 0}).putInt(0);
        byte[] exifHeader = "Exif\0\0".getBytes(StandardCharsets.US_ASCII);
        int segLen = 2 + exifHeader.length + tiff.capacity();
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        out.write(jpeg, 0, 2); // SOI
        out.write(0xFF);
        out.write(0xE1);
        out.write((segLen >> 8) & 0xFF);
        out.write(segLen & 0xFF);
        out.writeBytes(exifHeader);
        out.writeBytes(tiff.array());
        out.write(jpeg, 2, jpeg.length - 2);
        return out.toByteArray();
    }

    public static boolean containsExif(byte[] data) {
        byte[] marker = "Exif\0\0".getBytes(StandardCharsets.US_ASCII);
        outer:
        for (int i = 0; i + marker.length <= data.length; i++) {
            for (int j = 0; j < marker.length; j++) {
                if (data[i + j] != marker[j]) {
                    continue outer;
                }
            }
            return true;
        }
        return false;
    }

    private static BufferedImage colored(int w, int h, int type) {
        BufferedImage img = new BufferedImage(w, h, type);
        Graphics2D g = img.createGraphics();
        g.setColor(new Color(30, 120, 200, type == BufferedImage.TYPE_INT_ARGB ? 128 : 255));
        g.fillRect(0, 0, w, h);
        g.setColor(Color.ORANGE);
        g.fillOval(0, 0, Math.max(1, w / 2), Math.max(1, h / 2));
        g.dispose();
        return img;
    }

    private static byte[] write(BufferedImage img, String format) {
        try {
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            ImageIO.write(img, format, out);
            return out.toByteArray();
        } catch (IOException e) {
            throw new IllegalStateException(e);
        }
    }
}
