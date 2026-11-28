package com.techmarket.support;

import jakarta.mail.Session;
import jakarta.mail.internet.MimeMessage;
import org.springframework.mail.SimpleMailMessage;
import org.springframework.mail.javamail.JavaMailSender;

import java.time.Duration;
import java.util.List;
import java.util.Properties;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Thay SMTP trong test: giữ lại email đã gửi để đọc mã OTP. */
public class CapturingMailSender implements JavaMailSender {

    private static final Pattern OTP = Pattern.compile("\\b(\\d{6})\\b");

    private final List<SimpleMailMessage> sent = new CopyOnWriteArrayList<>();

    @Override
    public void send(SimpleMailMessage... messages) {
        sent.addAll(List.of(messages));
    }

    @Override
    public MimeMessage createMimeMessage() {
        return new MimeMessage(Session.getInstance(new Properties()));
    }

    @Override
    public MimeMessage createMimeMessage(java.io.InputStream contentStream) {
        throw new UnsupportedOperationException();
    }

    @Override
    public void send(MimeMessage... mimeMessages) {
        throw new UnsupportedOperationException();
    }

    public int countFor(String email) {
        return (int) sent.stream().filter(m -> m.getTo() != null && List.of(m.getTo()).contains(email)).count();
    }

    /** Chờ (email được gửi bất đồng bộ) tới khi có thư thứ {@code index} (đếm từ 1) gửi tới email, trả mã OTP. */
    public String awaitOtp(String email, int index) {
        long deadline = System.nanoTime() + Duration.ofSeconds(10).toNanos();
        while (System.nanoTime() < deadline) {
            List<SimpleMailMessage> mine = sent.stream()
                    .filter(m -> m.getTo() != null && List.of(m.getTo()).contains(email))
                    .toList();
            if (mine.size() >= index) {
                Matcher m = OTP.matcher(mine.get(index - 1).getText());
                if (m.find()) {
                    return m.group(1);
                }
                throw new AssertionError("Email không chứa mã OTP");
            }
            try {
                Thread.sleep(20);
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                throw new AssertionError(e);
            }
        }
        throw new AssertionError("Không nhận được email thứ " + index + " gửi tới " + email);
    }

    /** OTP của email mới nhất (chờ ít nhất {@code minCount} thư). */
    public String awaitLatestOtp(String email, int minCount) {
        awaitOtp(email, minCount);
        return awaitOtp(email, countFor(email));
    }
}
