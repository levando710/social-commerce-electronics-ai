package com.techmarket.admin.service;

import com.techmarket.common.security.AuthUser;
import com.techmarket.common.util.JsonUtil;
import com.techmarket.common.util.TimeProvider;
import com.techmarket.common.web.ClientInfo;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

import java.util.Map;

/**
 * Nhật ký thao tác Admin (mục 7.15, Q41). Ghi trong CÙNG transaction với thao tác: rollback thì nhật ký
 * cũng rollback. Chỉ ghi các trường thay đổi; không ghi mật khẩu/token/nội dung tin nhắn.
 */
@Service
public class AdminAuditService {

    private final NamedParameterJdbcTemplate jdbc;
    private final JsonUtil json;
    private final ClientInfo clientInfo;
    private final TimeProvider time;

    public AdminAuditService(NamedParameterJdbcTemplate jdbc, JsonUtil json, ClientInfo clientInfo,
                             TimeProvider time) {
        this.jdbc = jdbc;
        this.json = json;
        this.clientInfo = clientInfo;
        this.time = time;
    }

    @Transactional(propagation = Propagation.MANDATORY)
    public void log(String action, String targetType, long targetId, Map<String, ?> before, Map<String, ?> after,
                    String note) {
        jdbc.update("""
                INSERT INTO admin_audit_logs (admin_id, action, target_type, target_id, before_data, after_data,
                  note, ip_address, request_id, created_at)
                VALUES (:admin, :action, :tt, :tid, CAST(:before AS jsonb), CAST(:after AS jsonb), :note, :ip,
                  :rid, :now)""",
                new MapSqlParameterSource("admin", currentAdminId()).addValue("action", action)
                        .addValue("tt", targetType).addValue("tid", targetId)
                        .addValue("before", before == null ? null : json.write(before))
                        .addValue("after", after == null ? null : json.write(after))
                        .addValue("note", truncate(note))
                        .addValue("ip", clientInfo.currentIp()).addValue("rid", clientInfo.currentRequestId())
                        .addValue("now", java.sql.Timestamp.from(time.now())));
    }

    private static long currentAdminId() {
        Authentication auth = SecurityContextHolder.getContext().getAuthentication();
        if (auth != null && auth.getPrincipal() instanceof AuthUser u) {
            return u.id();
        }
        throw new IllegalStateException("Không xác định được Admin đang thao tác");
    }

    private static String truncate(String s) {
        return s == null || s.length() <= 500 ? s : s.substring(0, 500);
    }
}
