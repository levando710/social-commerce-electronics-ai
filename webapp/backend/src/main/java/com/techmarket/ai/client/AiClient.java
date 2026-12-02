package com.techmarket.ai.client;

import com.fasterxml.jackson.databind.JsonNode;
import com.techmarket.ai.dto.AiDtos;
import com.techmarket.common.config.AppProperties;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.post.service.PostInteractionEvent;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.MediaType;
import org.springframework.http.client.ClientHttpResponse;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.stereotype.Component;
import org.springframework.util.StringUtils;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;

import java.io.IOException;
import java.net.HttpURLConnection;
import java.time.Duration;
import java.util.Base64;
import java.util.HashMap;
import java.util.Map;
import java.util.Objects;
import java.util.function.Supplier;

@Slf4j
@Component
public class AiClient {

    private static final String POSTS = "/v1/posts/{postId}";
    private static final String DOCUMENTS = "/v1/documents/{documentId}";

    private final AppProperties.Ai settings;
    private final RestClient http;
    private final RestClient feedHttp;

    @Autowired
    public AiClient(AppProperties properties, RestClient.Builder builder) {
        this(properties.ai(),
                builder.clone().requestFactory(requestFactory(
                        properties.ai().feedConnectTimeout(), properties.ai().feedReadTimeout())),
                builder.requestFactory(requestFactory(
                        properties.ai().connectTimeout(), properties.ai().readTimeout())));
    }

    AiClient(AppProperties.Ai settings, RestClient.Builder builder) {
        this(settings, builder.clone(), builder);
    }

    private AiClient(AppProperties.Ai settings, RestClient.Builder feedBuilder, RestClient.Builder builder) {
        this.settings = settings;
        http = configure(settings, builder);
        feedHttp = configure(settings, feedBuilder);
    }

    private static RestClient configure(AppProperties.Ai settings, RestClient.Builder builder) {
        return builder.baseUrl(settings.baseUrl())
                .defaultHeader("X-AI-Token", Objects.requireNonNullElse(settings.token(), ""))
                .defaultStatusHandler(status -> !status.is2xxSuccessful(), (request, response) -> {
                    log.warn("AI service returned HTTP {}", response.getStatusCode().value());
                    throw new BusinessException(ErrorCode.AI_UNAVAILABLE);
                }).build();
    }

    private static SimpleClientHttpRequestFactory requestFactory(Duration connectTimeout, Duration readTimeout) {
        var factory = new SimpleClientHttpRequestFactory() {
            @Override
            protected void prepareConnection(HttpURLConnection connection, String method) throws IOException {
                super.prepareConnection(connection, method);
                connection.setInstanceFollowRedirects(false);
            }
        };
        factory.setConnectTimeout(connectTimeout);
        factory.setReadTimeout(readTimeout);
        return factory;
    }

    public boolean isAvailable() {
        return settings.enabled() && StringUtils.hasText(settings.token());
    }

    public void requireAvailable() {
        if (!isAvailable()) {
            throw new BusinessException(ErrorCode.AI_UNAVAILABLE);
        }
    }

    public JsonNode search(long userId, AiDtos.SearchRequest request) {
        return call(() -> post("/v1/search",
                Map.of("userId", userId, "query", request.query(), "limit", request.effectiveLimit()))
                .retrieve().body(JsonNode.class));
    }

    public void recordSearch(long userId, AiDtos.SearchRecord request) {
        Map<String, Object> body = new HashMap<>();
        body.put("userId", userId);
        body.put("query", request.query());
        body.put("categorySlug", request.categorySlug());
        call(() -> post("/v1/searches", body).retrieve().toBodilessEntity());
    }

    public JsonNode recommendations(long userId, int limit) {
        return call(() -> http.get().uri("/v1/recommendations?userId={userId}&limit={limit}", userId, limit)
                .retrieve().body(JsonNode.class));
    }

    /** With the short timeouts of the home feed; graph asks for the experimental graph model. */
    public JsonNode feedRecommendations(long userId, int limit, boolean graph) {
        String uri = "/v1/recommendations?userId={userId}&limit={limit}" + (graph ? "&mode=graph" : "");
        return call(() -> feedHttp.get().uri(uri, userId, limit).retrieve().body(JsonNode.class));
    }

    public JsonNode graphRecommendations(long userId, int limit) {
        return call(() -> http.get()
                .uri("/v1/recommendations?userId={userId}&limit={limit}&mode=graph", userId, limit)
                .retrieve().body(JsonNode.class));
    }

    public JsonNode priceEstimate(AiDtos.PriceRequest request) {
        return call(() -> post("/v1/price-estimate", request).retrieve().body(JsonNode.class));
    }

    public ClientHttpResponse chat(long userId, AiDtos.ChatRequest request) {
        return chat(userId, request, null);
    }

    /** With a picture to search by, sent in base64 and never stored by the AI service. */
    public ClientHttpResponse chat(long userId, AiDtos.ChatRequest request, byte[] image) {
        Map<String, Object> body = new HashMap<>();
        body.put("userId", userId);
        body.put("sessionId", request.sessionId());
        body.put("message", request.message());
        if (image != null) {
            body.put("image", Base64.getEncoder().encodeToString(image));
        }
        return call(() -> post("/v1/chat", body)
                .accept(MediaType.TEXT_EVENT_STREAM)
                .exchange((sent, response) -> openStream(response), false));
    }

    public void putPost(long postId, Object payload) {
        call(() -> http.put().uri(POSTS, postId).contentType(MediaType.APPLICATION_JSON).body(payload)
                .retrieve().toBodilessEntity());
    }

    public void deletePost(long postId) {
        call(() -> http.delete().uri(POSTS, postId).retrieve().toBodilessEntity());
    }

    public void putDocument(long documentId, Object payload) {
        call(() -> http.put().uri(DOCUMENTS, documentId).contentType(MediaType.APPLICATION_JSON).body(payload)
                .retrieve().toBodilessEntity());
    }

    public void retainDocuments(Object ids) {
        call(() -> post("/v1/documents/retain", ids).retrieve().toBodilessEntity());
    }

    public void deleteDocument(long documentId) {
        call(() -> http.delete().uri(DOCUMENTS, documentId).retrieve().toBodilessEntity());
    }

    public void interaction(PostInteractionEvent event) {
        call(() -> post("/v1/events", event).retrieve().toBodilessEntity());
    }

    private RestClient.RequestBodySpec post(String path, Object body) {
        return http.post().uri(path).contentType(MediaType.APPLICATION_JSON).body(body);
    }

    private static ClientHttpResponse openStream(ClientHttpResponse response) throws IOException {
        try {
            MediaType type = response.getHeaders().getContentType();
            if (response.getStatusCode().is2xxSuccessful() && MediaType.TEXT_EVENT_STREAM.isCompatibleWith(type)) {
                return response;
            }
            log.warn("AI chat returned HTTP {} with an unexpected response", response.getStatusCode().value());
        } catch (IOException | RuntimeException ex) {
            response.close();
            throw ex;
        }
        response.close();
        throw new BusinessException(ErrorCode.AI_UNAVAILABLE);
    }

    private <T> T call(Supplier<T> request) {
        requireAvailable();
        try {
            T response = request.get();
            if (response != null) {
                return response;
            }
        } catch (RestClientException | IllegalArgumentException ex) {
            log.warn("AI service request failed ({})", ex.getClass().getSimpleName());
        }
        throw new BusinessException(ErrorCode.AI_UNAVAILABLE);
    }
}
