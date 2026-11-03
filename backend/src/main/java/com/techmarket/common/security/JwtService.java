package com.techmarket.common.security;

import com.techmarket.common.config.AppProperties;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.common.util.TimeProvider;
import com.techmarket.user.entity.UserRole;
import io.jsonwebtoken.Claims;
import io.jsonwebtoken.ExpiredJwtException;
import io.jsonwebtoken.JwtException;
import io.jsonwebtoken.Jwts;
import io.jsonwebtoken.security.Keys;
import org.springframework.stereotype.Service;

import javax.crypto.SecretKey;
import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.Date;
import java.util.UUID;

@Service
public class JwtService {

    private final SecretKey key;
    private final AppProperties.Jwt cfg;
    private final TimeProvider time;

    public JwtService(AppProperties props, TimeProvider time) {
        this.cfg = props.jwt();
        byte[] secret = cfg.secret().getBytes(StandardCharsets.UTF_8);
        if (secret.length < 32) {
            throw new IllegalStateException("JWT_SECRET phải dài tối thiểu 256 bit (32 byte)");
        }
        this.key = Keys.hmacShaKeyFor(secret);
        this.time = time;
    }

    public record ParsedToken(AuthUser user, Instant expiresAt) {
    }

    public String issueAccessToken(long userId, UserRole role) {
        Instant now = time.now();
        return Jwts.builder()
                .subject(String.valueOf(userId))
                .claim("role", role.name())
                .id(UUID.randomUUID().toString())
                .issuer(cfg.issuer())
                .issuedAt(Date.from(now))
                .expiration(Date.from(now.plus(cfg.accessTtl())))
                .signWith(key, Jwts.SIG.HS256)
                .compact();
    }

    public long accessTtlSeconds() {
        return cfg.accessTtl().toSeconds();
    }

    /** Hết hạn → TOKEN_EXPIRED; sai chữ ký/thiếu claim → UNAUTHORIZED. */
    public ParsedToken parse(String token) {
        try {
            Claims c = Jwts.parser()
                    .verifyWith(key)
                    .requireIssuer(cfg.issuer())
                    .clock(() -> Date.from(time.now()))
                    .build()
                    .parseSignedClaims(token)
                    .getPayload();
            String sub = c.getSubject();
            String role = c.get("role", String.class);
            if (sub == null || role == null || c.getExpiration() == null || c.getId() == null) {
                throw new BusinessException(ErrorCode.UNAUTHORIZED);
            }
            return new ParsedToken(new AuthUser(Long.parseLong(sub), UserRole.valueOf(role)),
                    c.getExpiration().toInstant());
        } catch (ExpiredJwtException e) {
            throw new BusinessException(ErrorCode.TOKEN_EXPIRED);
        } catch (JwtException | IllegalArgumentException e) {
            throw new BusinessException(ErrorCode.UNAUTHORIZED);
        }
    }
}
