package com.techmarket.common.mail;

import com.techmarket.common.config.AppProperties;
import com.techmarket.common.metrics.AppMetrics;
import lombok.extern.slf4j.Slf4j;
import org.springframework.mail.SimpleMailMessage;
import org.springframework.mail.javamail.JavaMailSender;
import org.springframework.stereotype.Service;

/** Gửi email văn bản thuần. Lỗi chỉ log, không ném ra ngoài (mục 4.4). */
@Slf4j
@Service
public class MailService {

    private final JavaMailSender sender;
    private final AppMetrics metrics;
    private final String from;

    public MailService(JavaMailSender sender, AppMetrics metrics, AppProperties props) {
        this.sender = sender;
        this.metrics = metrics;
        this.from = props.mail().from();
    }

    public boolean send(String to, String subject, String text) {
        try {
            SimpleMailMessage msg = new SimpleMailMessage();
            msg.setFrom(from);
            msg.setTo(to);
            msg.setSubject(subject);
            msg.setText(text);
            sender.send(msg);
            metrics.mailSend("success");
            return true;
        } catch (RuntimeException e) {
            metrics.mailSend("failure");
            log.warn("Gửi email thất bại: {}", e.getMessage());
            return false;
        }
    }
}
