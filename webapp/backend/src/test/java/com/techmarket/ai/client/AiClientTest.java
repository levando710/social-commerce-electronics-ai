package com.techmarket.ai.client;

import com.techmarket.ai.dto.AiDtos;
import com.techmarket.common.config.AppProperties;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.post.service.PostInteractionEvent;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.test.web.client.MockRestServiceServer;
import org.springframework.web.client.RestClient;

import java.io.IOException;
import java.time.Duration;
import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.content;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.header;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.method;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.requestTo;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withException;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withNoContent;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withStatus;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withSuccess;

class AiClientTest {

    private static final String BASE_URL = "http://ai.example";
    private static final String TOKEN = "stub-token";

    private final RestClient.Builder builder = RestClient.builder();
    private final MockRestServiceServer server = MockRestServiceServer.bindTo(builder).build();
    private final AiClient client = client(true, TOKEN);

    @Test
    void searchAndRecommendationsUseTheAuthenticatedUserAndLimit() {
        server.expect(requestTo(BASE_URL + "/v1/search")).andExpect(method(HttpMethod.POST))
                .andExpect(header("X-AI-Token", TOKEN))
                .andExpect(content().json("""
                        {"query":"laptop","userId":8,"limit":10}
                        """)).andRespond(withSuccess("{\"results\":[{\"postId\":2}]}", MediaType.APPLICATION_JSON));
        server.expect(requestTo(BASE_URL + "/v1/recommendations?userId=8&limit=4"))
                .andExpect(method(HttpMethod.GET))
                .andRespond(withSuccess("{\"results\":[]}", MediaType.APPLICATION_JSON));

        assertThat(client.search(8, new AiDtos.SearchRequest("laptop", null)).at("/results/0/postId").asLong()).isEqualTo(2);
        assertThat(client.recommendations(8, 4).path("results").isEmpty()).isTrue();
        server.verify();
    }

    @Test
    void indexingAndInteractionUseContractMethodsAndBodies() {
        server.expect(requestTo(BASE_URL + "/v1/posts/5")).andExpect(method(HttpMethod.PUT))
                .andExpect(content().json("{\"groupId\":3,\"groupPrivacy\":\"PRIVATE\"}"))
                .andRespond(withNoContent());
        server.expect(requestTo(BASE_URL + "/v1/posts/5")).andExpect(method(HttpMethod.DELETE)).andRespond(withNoContent());
        server.expect(requestTo(BASE_URL + "/v1/events")).andExpect(method(HttpMethod.POST))
                .andExpect(content().json("{\"userId\":8,\"postId\":5,\"type\":\"UNSAVE\"}")).andRespond(withNoContent());

        client.putPost(5, Map.of("groupId", 3, "groupPrivacy", "PRIVATE"));
        client.deletePost(5);
        client.interaction(new PostInteractionEvent(8, 5, PostInteractionEvent.Type.UNSAVE));
        server.verify();
    }

    @Test
    void chatChecksStatusAndReturnsTheOpenStream() throws Exception {
        String frame = "event: done\ndata: {}\n\n";
        server.expect(requestTo(BASE_URL + "/v1/chat")).andExpect(header("Accept", "text/event-stream"))
                .andExpect(content().json("{\"userId\":8,\"sessionId\":\"session\",\"message\":\"hi\"}"))
                .andRespond(withSuccess(frame, MediaType.TEXT_EVENT_STREAM));
        server.expect(requestTo(BASE_URL + "/v1/chat"))
                .andRespond(withStatus(HttpStatus.SERVICE_UNAVAILABLE));
        var request = new AiDtos.ChatRequest("session", "hi");

        try (var response = client.chat(8, request)) {
            assertThat(response.getBody().readAllBytes()).isEqualTo(frame.getBytes(java.nio.charset.StandardCharsets.UTF_8));
        }
        assertUnavailable(() -> client.chat(8, request));
        server.verify();
    }

    @Test
    void chatSendsAPictureInBase64WhenThereIsOne() throws Exception {
        server.expect(requestTo(BASE_URL + "/v1/chat"))
                .andExpect(content().json("{\"userId\":8,\"message\":\"hi\",\"image\":\"AQID\"}"))
                .andRespond(withSuccess("event: done\ndata: {}\n\n", MediaType.TEXT_EVENT_STREAM));
        try (var response = client.chat(8, new AiDtos.ChatRequest("session", "hi"), new byte[] {1, 2, 3})) {
            assertThat(response.getBody().readAllBytes()).isNotEmpty();
        }
        server.verify();
    }

    @Test
    void mapsDisabledMissingTokenAndTransportFailuresToUnavailable() {
        assertUnavailable(() -> client(false, TOKEN).recommendations(8, 4));
        assertUnavailable(() -> client(true, "").recommendations(8, 4));

        server.expect(requestTo(BASE_URL + "/v1/recommendations?userId=8&limit=4"))
                .andRespond(withException(new IOException("connection refused")));
        server.expect(requestTo(BASE_URL + "/v1/recommendations?userId=8&limit=4"))
                .andRespond(withStatus(HttpStatus.UNAUTHORIZED));
        assertUnavailable(() -> client.recommendations(8, 4));
        assertUnavailable(() -> client.recommendations(8, 4));
        server.verify();
    }

    private AiClient client(boolean enabled, String token) {
        return new AiClient(new AppProperties.Ai(enabled, BASE_URL, token, Duration.ofSeconds(1), Duration.ofSeconds(1),
                        Duration.ofSeconds(1), Duration.ofSeconds(1)),
                builder.clone());
    }

    private static void assertUnavailable(Runnable action) {
        assertThatThrownBy(action::run).isInstanceOfSatisfying(BusinessException.class,
                ex -> assertThat(ex.getCode()).isEqualTo(ErrorCode.AI_UNAVAILABLE));
    }
}
