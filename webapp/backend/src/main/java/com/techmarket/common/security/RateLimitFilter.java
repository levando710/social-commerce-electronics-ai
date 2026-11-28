package com.techmarket.common.security;

import com.techmarket.common.config.AppProperties;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.ratelimit.RateLimitService;
import com.techmarket.common.web.ClientInfo;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.http.HttpHeaders;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;

/**
 * Giới hạn theo IP (mục 4.5): /api/v1/auth/** 10 request/phút; request không có token tới API công khai
 * 300 request/phút. Riêng GET /auth/me kèm token không phải chỗ dò mật khẩu và trang nào mở lại cũng gọi, nên dùng
 * giới hạn rộng riêng (bằng mức của API công khai) thay cho mức 10 request/phút.
 */
public class RateLimitFilter extends OncePerRequestFilter {

    private final RateLimitService service;
    private final ClientInfo clientInfo;
    private final ErrorResponseWriter errorWriter;
    private final AppProperties.RateLimit cfg;

    public RateLimitFilter(RateLimitService service, ClientInfo clientInfo, ErrorResponseWriter errorWriter,
                           AppProperties props) {
        this.service = service;
        this.clientInfo = clientInfo;
        this.errorWriter = errorWriter;
        this.cfg = props.rateLimit();
    }

    @Override
    protected boolean shouldNotFilter(HttpServletRequest request) {
        return !request.getRequestURI().startsWith("/api/v1/");
    }

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain chain)
            throws ServletException, IOException {
        String ip = clientInfo.ip(request);
        try {
            if (isSessionCheck(request)) {
                service.checkIp("session", ip, cfg.publicGetPerMinute());
            } else if (request.getRequestURI().startsWith("/api/v1/auth/")) {
                service.checkIp("auth", ip, cfg.authPerMinute());
            } else if (request.getHeader(HttpHeaders.AUTHORIZATION) == null) {
                service.checkIp("public-get", ip, cfg.publicGetPerMinute());
            }
        } catch (BusinessException ex) {
            errorWriter.write(response, ex);
            return;
        }
        chain.doFilter(request, response);
    }

    private static boolean isSessionCheck(HttpServletRequest request) {
        return "GET".equals(request.getMethod()) && "/api/v1/auth/me".equals(request.getRequestURI())
                && request.getHeader(HttpHeaders.AUTHORIZATION) != null;
    }
}
