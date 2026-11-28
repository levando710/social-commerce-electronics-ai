package com.techmarket.ai.service;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ArrayNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import com.techmarket.ai.client.AiClient;
import com.techmarket.ai.dto.AiDtos;
import com.techmarket.common.ratelimit.RateLimited;
import com.techmarket.common.security.AuthUser;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

@Service
@RequiredArgsConstructor
public class AiService {

    // The AI index can lag behind and cannot know who blocked whom, so ask for spares before filtering.
    private static final int OVERFETCH = 3;

    private final AiClient client;
    private final AiPostFilter filter;
    private final ObjectMapper mapper;

    @RateLimited(action = "ai-search", user = "user")
    public ObjectNode search(AuthUser user, AiDtos.SearchRequest request) {
        int limit = request.effectiveLimit();
        JsonNode upstream = client.search(user.id(), new AiDtos.SearchRequest(request.query(), spare(limit)));
        ObjectNode response = mapper.createObjectNode();
        response.set("constraints", upstream.path("constraints"));
        response.set("results", first(filter.filter(user, upstream.path("results"), true).items(), limit));
        return response;
    }

    @RateLimited(action = "ai-searches", user = "user")
    public void recordSearch(AuthUser user, AiDtos.SearchRecord request) {
        client.recordSearch(user.id(), request);
    }

    @RateLimited(action = "ai-recommendations", user = "user")
    public ObjectNode recommendations(AuthUser user, int limit, boolean graph) {
        JsonNode upstream = graph ? client.graphRecommendations(user.id(), spare(limit))
                : client.recommendations(user.id(), spare(limit));
        ObjectNode response = mapper.createObjectNode();
        // "graph" only when the experimental model was really used
        response.put("mode", upstream.path("mode").asText("content"));
        response.set("results", first(filter.filter(user, upstream.path("results"), true).items(), limit));
        return response;
    }

    @RateLimited(action = "ai-price", user = "user")
    public JsonNode priceEstimate(AuthUser user, AiDtos.PriceRequest request) {
        return client.priceEstimate(request);
    }

    private static int spare(int limit) {
        return Math.min(limit * OVERFETCH, AiDtos.MAX_LIMIT);
    }

    private static ArrayNode first(ArrayNode items, int limit) {
        while (items.size() > limit) {
            items.remove(items.size() - 1);
        }
        return items;
    }
}
