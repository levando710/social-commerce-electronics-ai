package com.techmarket.ai.service;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ArrayNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.common.security.AuthUser;
import com.techmarket.post.dto.PostDtos.PostSummary;
import com.techmarket.post.service.PostQueryService;
import com.techmarket.post.service.ViewerContextFactory;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Component;

import java.util.HashMap;
import java.util.Map;
import java.util.stream.StreamSupport;

@Component
@RequiredArgsConstructor
public class AiPostFilter {

    private final PostQueryService posts;
    private final ViewerContextFactory viewers;
    private final ObjectMapper mapper;

    public Filtered filter(AuthUser user, JsonNode items, boolean includeSummary) {
        if (items == null || !items.isArray()) {
            throw new BusinessException(ErrorCode.AI_UNAVAILABLE);
        }
        var ids = StreamSupport.stream(items.spliterator(), false)
                .map(AiPostFilter::postId).filter(id -> id > 0).distinct().toList();
        Map<Long, PostSummary> summaries = new HashMap<>();
        if (!ids.isEmpty()) {
            posts.visibleAvailableSummaries(ids, viewers.of(user)).forEach(post -> summaries.put(post.id(), post));
        }
        ArrayNode visible = mapper.createArrayNode();
        for (JsonNode item : items) {
            PostSummary post = summaries.get(postId(item));
            if (post != null) {
                ObjectNode result = item.deepCopy();
                if (includeSummary) {
                    result.set("post", mapper.valueToTree(post));
                }
                visible.add(result);
            }
        }
        return new Filtered(visible, visible.size() != items.size());
    }

    private static long postId(JsonNode item) {
        JsonNode id = item.path("postId");
        return id.isIntegralNumber() && id.canConvertToLong() ? id.longValue() : 0;
    }

    public record Filtered(ArrayNode items, boolean dropped) {
    }
}
