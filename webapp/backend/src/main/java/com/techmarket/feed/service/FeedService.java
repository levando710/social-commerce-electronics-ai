package com.techmarket.feed.service;

import com.techmarket.common.api.CursorResponse;
import com.techmarket.common.api.PageQuery;
import com.techmarket.common.util.CursorCodec;
import com.techmarket.common.util.TimeProvider;
import com.techmarket.post.dto.PostDtos.PostSummary;
import com.techmarket.post.service.PostQueryService;
import com.techmarket.post.service.ViewerContext;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * FEED-01 với bài gợi ý trộn vào. Cố ý không @Transactional: gọi AI xong mới mở giao dịch, để AI chậm không giữ
 * kết nối DB. Trang đầu lập hàng đợi gợi ý; các trang sau lấy hàng đợi từ cursor và không gọi AI nữa.
 */
@Service
@RequiredArgsConstructor
public class FeedService {

    private final PostQueryService posts;
    private final FeedRecommendations recommendations;
    private final TimeProvider time;

    public CursorResponse<PostSummary> feed(ViewerContext viewer, String cursor, Integer size) {
        FeedCursor from = FeedCursor.decode(cursor);
        String position = from == null ? null
                : CursorCodec.encode(from.position().createdAt(), from.position().id());
        if (viewer.isGuest()) {
            return posts.feed(viewer, position, size);
        }
        List<FeedBlender.Entry> candidates = from == null
                ? recommendations.forUser(viewer.viewerId()) : from.queue();
        List<Long> excluded = from == null ? List.of() : from.excluded();
        if (candidates.isEmpty() && excluded.isEmpty()) {
            return posts.feed(viewer, position, size);
        }

        // One query for the whole queue, on every page: what the viewer may see can change while scrolling.
        Map<Long, PostSummary> visible = new HashMap<>();
        posts.visibleAvailableSummaries(candidates.stream().map(FeedBlender.Entry::postId).toList(), viewer)
                .forEach(post -> visible.put(post.id(), post));
        List<FeedBlender.Entry> queue = from == null
                ? FeedBlender.queue(candidates, visible, viewer.viewerId(), time.now()) : candidates;
        FeedBlender.Blended page = FeedBlender.blend(PageQuery.clampSize(size, PageQuery.DEFAULT_SIZE), queue,
                visible, excluded, (rows, skip) -> posts.feed(viewer, position, rows, skip));
        String next = page.boundary() == null ? null
                : FeedCursor.encode(page.boundary(), page.queue(), page.excluded());
        return new CursorResponse<>(page.items(), next);
    }
}
