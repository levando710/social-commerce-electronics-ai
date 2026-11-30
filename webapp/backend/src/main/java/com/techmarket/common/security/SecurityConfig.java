package com.techmarket.common.security;

import com.techmarket.common.config.AppProperties;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.common.ratelimit.RateLimitService;
import com.techmarket.common.web.ClientInfo;
import jakarta.servlet.DispatcherType;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.HttpMethod;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configuration.EnableWebSecurity;
import org.springframework.security.config.http.SessionCreationPolicy;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.security.web.authentication.UsernamePasswordAuthenticationFilter;
import org.springframework.security.web.util.matcher.RequestMatcher;
import org.springframework.web.cors.CorsConfiguration;
import org.springframework.web.cors.CorsConfigurationSource;
import org.springframework.web.cors.UrlBasedCorsConfigurationSource;

import java.util.List;

@Configuration
@EnableWebSecurity
public class SecurityConfig {

    private static final String API = "/api/v1";

    @Bean
    public PasswordEncoder passwordEncoder() {
        return new BCryptPasswordEncoder(10);
    }

    @Bean
    public SecurityFilterChain filterChain(HttpSecurity http, JwtService jwtService,
                                           AccountStatusChecker statusChecker, ErrorResponseWriter errorWriter,
                                           RateLimitService rateLimitService, ClientInfo clientInfo,
                                           AppProperties props,
                                           @Value("${management.server.port:-1}") int managementPort,
                                           @Value("${server.port:8080}") int serverPort) throws Exception {
        JwtAuthFilter jwtFilter = new JwtAuthFilter(jwtService, statusChecker, errorWriter);
        RateLimitFilter rateLimitFilter = new RateLimitFilter(rateLimitService, clientInfo, errorWriter, props);

        http.csrf(c -> c.disable())
                .cors(c -> c.configurationSource(corsSource(props)))
                .sessionManagement(s -> s.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
                .formLogin(f -> f.disable())
                .httpBasic(b -> b.disable())
                .logout(l -> l.disable())
                .exceptionHandling(e -> e
                        .authenticationEntryPoint((req, res, ex) -> errorWriter.write(res, ErrorCode.UNAUTHORIZED))
                        .accessDeniedHandler((req, res, ex) -> errorWriter.write(res, ErrorCode.FORBIDDEN)))
                .authorizeHttpRequests(a -> a
                        .requestMatchers("/error").permitAll()
                        .requestMatchers(HttpMethod.OPTIONS, "/**").permitAll()
                        .requestMatchers(HttpMethod.POST,
                                API + "/auth/register", API + "/auth/verify-email", API + "/auth/resend-otp",
                                API + "/auth/login", API + "/auth/refresh", API + "/auth/forgot-password",
                                API + "/auth/reset-password").permitAll()
                        // các route /users/me/** luôn cần đăng nhập (đặt trước pattern công khai /users/*)
                        .requestMatchers(API + "/users/me", API + "/users/me/**").authenticated()
                        .requestMatchers(API + "/users/search", API + "/users/suggestions").authenticated()
                        .requestMatchers(HttpMethod.GET,
                                API + "/users/*", API + "/users/*/posts", API + "/users/*/followers",
                                API + "/users/*/following", API + "/users/*/ratings", API + "/users/*/timeline",
                                API + "/feed", API + "/posts/search", API + "/posts/*", API + "/posts/*/comments",
                                API + "/posts/*/reactions",
                                API + "/categories", API + "/brands", API + "/models",
                                API + "/groups", API + "/groups/*", API + "/groups/*/members",
                                API + "/groups/*/posts").permitAll()
                        .requestMatchers("/files/**", "/ws", "/ws/**").permitAll()
                        .requestMatchers("/swagger-ui.html", "/swagger-ui/**", "/v3/api-docs/**").permitAll()
                        // Actuator: mở không cần đăng nhập CHỈ khi request đến từ cổng quản trị riêng
                        // (không public ra internet); nếu chạy chung cổng với API thì phải là ADMIN.
                        .requestMatchers(managementPortMatcher(managementPort, serverPort)).permitAll()
                        .requestMatchers("/actuator/**").hasRole("ADMIN")
                        .requestMatchers(API + "/admin/**").hasRole("ADMIN")
                        .requestMatchers(request -> request.getDispatcherType() == DispatcherType.ASYNC
                                && (request.getContextPath() + API + "/ai/chat").equals(request.getRequestURI())).permitAll()
                        .anyRequest().authenticated())
                .addFilterBefore(rateLimitFilter, UsernamePasswordAuthenticationFilter.class)
                .addFilterAfter(jwtFilter, RateLimitFilter.class);
        return http.build();
    }

    /** Khớp request /actuator/** đi vào cổng quản trị riêng (khác cổng API). */
    static RequestMatcher managementPortMatcher(int managementPort, int serverPort) {
        return request -> managementPort > 0 && managementPort != serverPort
                && request.getLocalPort() == managementPort
                && request.getRequestURI().startsWith("/actuator");
    }

    private CorsConfigurationSource corsSource(AppProperties props) {
        CorsConfiguration cfg = new CorsConfiguration();
        cfg.setAllowedOrigins(props.cors().allowedOrigins());
        cfg.setAllowedMethods(List.of("GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"));
        cfg.setAllowedHeaders(List.of("Authorization", "Content-Type", "X-Request-Id"));
        cfg.setExposedHeaders(List.of("Retry-After", "X-Request-Id"));
        cfg.setAllowCredentials(true);
        cfg.setMaxAge(3600L);
        UrlBasedCorsConfigurationSource source = new UrlBasedCorsConfigurationSource();
        source.registerCorsConfiguration("/**", cfg);
        return source;
    }
}
