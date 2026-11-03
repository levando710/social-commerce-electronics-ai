package com.techmarket.common.web;

import com.techmarket.common.config.AppProperties;
import jakarta.servlet.http.HttpServletRequest;
import org.springframework.stereotype.Component;
import org.springframework.web.context.request.RequestContextHolder;
import org.springframework.web.context.request.ServletRequestAttributes;

/** Lấy IP / User-Agent / requestId của request hiện tại. */
@Component
public class ClientInfo {

    private final boolean trustedProxy;

    public ClientInfo(AppProperties props) {
        this.trustedProxy = props.rateLimit() != null && props.rateLimit().trustedProxy();
    }

    public String ip(HttpServletRequest request) {
        if (trustedProxy) {
            String xff = request.getHeader("X-Forwarded-For");
            if (xff != null && !xff.isBlank()) {
                return truncate(xff.split(",")[0].trim(), 45);
            }
        }
        return truncate(request.getRemoteAddr(), 45);
    }

    public String userAgent(HttpServletRequest request) {
        return truncate(request.getHeader("User-Agent"), 255);
    }

    public HttpServletRequest current() {
        if (RequestContextHolder.getRequestAttributes() instanceof ServletRequestAttributes attrs) {
            return attrs.getRequest();
        }
        return null;
    }

    public String currentIp() {
        HttpServletRequest r = current();
        return r == null ? null : ip(r);
    }

    public String currentRequestId() {
        HttpServletRequest r = current();
        Object id = r == null ? null : r.getAttribute(RequestIdFilter.ATTR);
        return id == null ? null : id.toString();
    }

    private static String truncate(String s, int max) {
        if (s == null) {
            return null;
        }
        return s.length() > max ? s.substring(0, max) : s;
    }
}
