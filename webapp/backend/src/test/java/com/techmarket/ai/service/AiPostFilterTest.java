package com.techmarket.ai.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.security.AuthUser;
import com.techmarket.post.dto.PostDtos.PostSummary;
import com.techmarket.post.service.PostQueryService;
import com.techmarket.post.service.ViewerContext;
import com.techmarket.post.service.ViewerContextFactory;
import com.techmarket.user.entity.UserRole;
import org.junit.jupiter.api.Test;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

class AiPostFilterTest {

    private final PostQueryService posts = mock(PostQueryService.class);
    private final ViewerContextFactory viewers = mock(ViewerContextFactory.class);
    private final ObjectMapper mapper = new ObjectMapper();
    private final AiPostFilter filter = new AiPostFilter(posts, viewers, mapper);
    private final AuthUser user = new AuthUser(13, UserRole.MEMBER);

    @Test
    void preservesAiOrderAndMetadataWhileDroppingUnavailablePosts() throws Exception {
        var viewer = ViewerContext.guest();
        when(viewers.of(user)).thenReturn(viewer);
        when(posts.visibleAvailableSummaries(List.of(7L, 9L, 2L), viewer)).thenReturn(List.of(summary(2), summary(7)));
        var items = mapper.readTree("""
                [{"postId":7,"score":0.8}, {"postId":9,"reason":"private title"},
                 {"postId":2,"score":0.4}, {"postId":"7"}, {"postId":7,"score":0.2}]
                """);

        var filtered = filter.filter(user, items, true);
        assertThat(filtered.dropped()).isTrue();
        assertThat(filtered.items()).hasSize(3);
        assertThat(filtered.items().at("/0/post/id").asLong()).isEqualTo(7);
        assertThat(filtered.items().at("/1/post/id").asLong()).isEqualTo(2);
        assertThat(filtered.items().at("/2/score").asDouble()).isEqualTo(0.2);
        assertThat(filtered.items().toString()).doesNotContain("private title");
        assertThat(items.at("/0/post").isMissingNode()).isTrue();

        when(posts.visibleAvailableSummaries(List.of(2L), viewer)).thenReturn(List.of(summary(2)));
        var evidence = filter.filter(user, mapper.readTree("""
                [{"postId":2,"field":"title","value":"laptop"}]
                """), false);
        assertThat(evidence.items().at("/0/post").isMissingNode()).isTrue();
    }

    @Test
    void rejectsMalformedListsAndSkipsLookupForEmptyResults() throws Exception {
        assertThatThrownBy(() -> filter.filter(user, mapper.readTree("{}"), true)).isInstanceOf(BusinessException.class);
        var filtered = filter.filter(user, mapper.createArrayNode(), false);
        assertThat(filtered.dropped()).isFalse();
        assertThat(filtered.items()).isEmpty();
        verifyNoInteractions(posts, viewers);
    }

    private static PostSummary summary(long id) {
        return new PostSummary(id, "Visible laptop", 12000, null, null, List.of(), 0, null,
                null, null, null, null, 0, 0, false, false, null, null, null);
    }
}
