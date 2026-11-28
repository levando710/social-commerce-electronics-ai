package com.techmarket.common.ratelimit;

import com.techmarket.common.config.AppProperties;
import com.techmarket.common.security.ErrorResponseWriter;
import com.techmarket.common.security.RateLimitFilter;
import com.techmarket.common.web.ClientInfo;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpHeaders;
import org.springframework.mock.web.MockFilterChain;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.mock.web.MockHttpServletResponse;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoMoreInteractions;
import static org.mockito.Mockito.when;

/** Giới hạn theo IP được tắt trong kiểm thử tích hợp, nên chọn đúng nhóm giới hạn được kiểm ở đây. */
class RateLimitFilterTest {

    private final RateLimitService service = mock(RateLimitService.class);
    private final AppProperties properties = mock(AppProperties.class);
    private final ClientInfo client = mock(ClientInfo.class);

    private void send(String method, String uri, boolean withToken) throws Exception {
        when(properties.rateLimit()).thenReturn(new AppProperties.RateLimit(true, false, 10, 300, null));
        when(client.ip(any())).thenReturn("1.2.3.4");
        var request = new MockHttpServletRequest(method, uri);
        if (withToken) {
            request.addHeader(HttpHeaders.AUTHORIZATION, "Bearer token");
        }
        new RateLimitFilter(service, client, mock(ErrorResponseWriter.class), properties)
                .doFilter(request, new MockHttpServletResponse(), new MockFilterChain());
    }

    @Test
    void sessionCheckWithTokenUsesItsOwnWiderLimit() throws Exception {
        send("GET", "/api/v1/auth/me", true);
        verify(service).checkIp("session", "1.2.3.4", 300);
        verifyNoMoreInteractions(service);
    }

    @Test
    void credentialRoutesKeepTheStrictLimit() throws Exception {
        send("POST", "/api/v1/auth/login", false);
        send("GET", "/api/v1/auth/me", false);
        send("POST", "/api/v1/auth/me", true);
        send("POST", "/api/v1/auth/refresh", true);
        verify(service, org.mockito.Mockito.times(4)).checkIp("auth", "1.2.3.4", 10);
        verifyNoMoreInteractions(service);
    }

    @Test
    void otherRoutesAreLimitedOnlyWithoutAToken() throws Exception {
        send("GET", "/api/v1/posts", true);
        send("GET", "/api/v1/posts", false);
        verify(service).checkIp("public-get", "1.2.3.4", 300);
        verifyNoMoreInteractions(service);
    }
}
