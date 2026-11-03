package com.techmarket.common.security;

import com.techmarket.common.exception.BusinessException;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.http.HttpHeaders;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;
import java.util.List;

/**
 * Đọc Bearer token nếu có. Không có token → khách. Có token mà sai/hết hạn → 401 ngay,
 * không hạ xuống quyền khách (mục 4.1).
 */
public class JwtAuthFilter extends OncePerRequestFilter {

    private final JwtService jwtService;
    private final AccountStatusChecker statusChecker;
    private final ErrorResponseWriter errorWriter;

    public JwtAuthFilter(JwtService jwtService, AccountStatusChecker statusChecker, ErrorResponseWriter errorWriter) {
        this.jwtService = jwtService;
        this.statusChecker = statusChecker;
        this.errorWriter = errorWriter;
    }

    @Override
    protected boolean shouldNotFilter(HttpServletRequest request) {
        String path = request.getRequestURI();
        return path.startsWith("/ws") || path.startsWith("/files/");
    }

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain chain)
            throws ServletException, IOException {
        String header = request.getHeader(HttpHeaders.AUTHORIZATION);
        if (header == null || header.isBlank()) {
            chain.doFilter(request, response);
            return;
        }
        try {
            if (!header.regionMatches(true, 0, "Bearer ", 0, 7)) {
                throw new BusinessException(com.techmarket.common.exception.ErrorCode.UNAUTHORIZED);
            }
            JwtService.ParsedToken parsed = jwtService.parse(header.substring(7).trim());
            AuthUser user = parsed.user();
            statusChecker.check(user.id());
            var auth = new UsernamePasswordAuthenticationToken(user, null,
                    List.of(new SimpleGrantedAuthority("ROLE_" + user.role().name())));
            SecurityContextHolder.getContext().setAuthentication(auth);
        } catch (BusinessException ex) {
            SecurityContextHolder.clearContext();
            errorWriter.write(response, ex);
            return;
        }
        chain.doFilter(request, response);
    }
}
