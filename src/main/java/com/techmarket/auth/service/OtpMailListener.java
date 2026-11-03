package com.techmarket.auth.service;

import com.techmarket.auth.entity.OtpPurpose;
import com.techmarket.common.mail.MailService;
import com.techmarket.common.metrics.AppMetrics;
import org.springframework.scheduling.annotation.Async;
import org.springframework.stereotype.Component;
import org.springframework.transaction.event.TransactionPhase;
import org.springframework.transaction.event.TransactionalEventListener;

/** Gửi OTP bất đồng bộ sau commit; lỗi gửi mail không làm hỏng request (mục 4.4). */
@Component
public class OtpMailListener {

    private final MailService mailService;
    private final AppMetrics metrics;

    public OtpMailListener(MailService mailService, AppMetrics metrics) {
        this.mailService = mailService;
        this.metrics = metrics;
    }

    @Async
    @TransactionalEventListener(phase = TransactionPhase.AFTER_COMMIT)
    public void onOtpIssued(OtpIssuedEvent event) {
        String subject = event.purpose() == OtpPurpose.VERIFY_EMAIL
                ? "TechMarket - Mã xác thực email"
                : "TechMarket - Mã đặt lại mật khẩu";
        String action = event.purpose() == OtpPurpose.VERIFY_EMAIL ? "xác thực email" : "đặt lại mật khẩu";
        String text = "Xin chào " + event.fullName() + ",\n\n"
                + "Mã " + action + " của bạn là: " + event.code() + "\n"
                + "Mã có hiệu lực trong " + event.ttlMinutes() + " phút. Không chia sẻ mã này với bất kỳ ai.\n\n"
                + "Nếu bạn không yêu cầu, hãy bỏ qua email này.\n\nTechMarket";
        mailService.send(event.email(), subject, text);
        metrics.otpSent(event.purpose().name());
    }
}
