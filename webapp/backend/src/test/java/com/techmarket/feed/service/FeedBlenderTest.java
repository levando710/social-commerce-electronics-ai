package com.techmarket.feed.service;

import com.techmarket.common.api.CursorResponse;
import com.techmarket.common.util.CursorCodec;
import com.techmarket.feed.service.FeedBlender.Basis;
import com.techmarket.feed.service.FeedBlender.Entry;
import com.techmarket.post.dto.PostDtos.PostSummary;
import com.techmarket.post.dto.PostDtos.ShareInfo;
import com.techmarket.user.dto.UserSummary;
import org.junit.jupiter.api.Test;

import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;

import static org.assertj.core.api.Assertions.assertThat;

class FeedBlenderTest {

    private static final Instant NOW = Instant.parse("2026-11-29T00:00:00Z");
    private static final long VIEWER = 999;

    private final Map<Long, PostSummary> visible = new HashMap<>();

    @Test
    void mergeAlternatesStartingWithContentAndKeepsTheFirstOccurrence() {
        var merged = FeedBlender.merge(List.of(content(1), content(2), content(3), content(4)),
                List.of(graph(5), graph(1), graph(6)));
        assertThat(merged).containsExactly(content(1), graph(5), content(2), content(3), graph(6), content(4));
        assertThat(FeedBlender.merge(List.of(), List.of(graph(1)))).containsExactly(graph(1));
        assertThat(FeedBlender.merge(List.of(content(1)), List.of())).containsExactly(content(1));
        // the same post second in the content list but first in the graph list stays a graph recommendation
        assertThat(FeedBlender.merge(List.of(content(1), content(2)), List.of(graph(2))))
                .containsExactly(content(1), graph(2));
    }

    @Test
    void queueDropsOwnSavedReactedOldAndInvisiblePosts() {
        put(post(1, 1, minutes(1)));
        put(post(2, VIEWER, minutes(1)));
        put(post(3, 1, minutes(1), false, true));
        put(post(4, 1, minutes(1), true, false));
        put(post(5, 1, NOW.minus(Duration.ofDays(31))));
        put(post(7, 1, NOW.minus(Duration.ofDays(29))));

        var queue = FeedBlender.queue(List.of(content(1), content(2), content(3), content(4), content(5),
                content(6), graph(7)), visible, VIEWER, NOW);

        // one author may have any number of places
        assertThat(queue).containsExactly(content(1), graph(7));
    }

    @Test
    void queueKeepsFifteenOfEachSourceInOrder() {
        List<Entry> ranked = new ArrayList<>();
        for (long id = 1; id <= 40; id++) {
            put(post(id, 1, minutes(id)));
            ranked.add(id % 2 == 0 ? graph(id) : content(id));
        }
        var queue = FeedBlender.queue(ranked, visible, VIEWER, NOW);
        assertThat(queue).isEqualTo(ranked.subList(0, 30));
        assertThat(queue.stream().filter(Entry::fromGraph)).hasSize(15);
    }

    @Test
    void aPageOfTenHasFourRegularThreeContentAndThreeGraphPostsInOrder() {
        var queue = recommendations(5, 5);
        var page = FeedBlender.blend(10, queue, visible, List.of(), rows(regular(20)));

        assertThat(sources(page.items())).isEqualTo("NCGNCGNCGN");
        assertThat(ids(page.items())).containsExactly(1000L, 101L, 201L, 999L, 102L, 202L, 998L, 103L, 203L, 997L);
        assertThat(page.items().get(1).recommendation().basis()).isEqualTo("SIMILAR");
        assertThat(page.items().get(2).recommendation().basis()).isEqualTo("GRAPH");
        assertThat(page.excluded()).containsExactlyInAnyOrder(101L, 102L, 103L, 201L, 202L, 203L);
        assertThat(page.queue()).extracting(Entry::postId).containsExactly(104L, 204L, 105L, 205L);
        assertThat(page.boundary()).isEqualTo(new CursorCodec.Cursor(minutes(103), 997));
    }

    @Test
    void thePatternScalesWithTheSize() {
        var queue = recommendations(15, 15);
        assertThat(sources(FeedBlender.blend(1, queue, visible, List.of(), rows(regular(30))).items())).isEqualTo("N");
        assertThat(sources(FeedBlender.blend(5, queue, visible, List.of(), rows(regular(30))).items()))
                .isEqualTo("NCGNC");
        assertThat(sources(FeedBlender.blend(20, queue, visible, List.of(), rows(regular(30))).items()))
                .isEqualTo("NCGNCGNCGNNCGNCGNCGN");
    }

    @Test
    void anEmptySourceIsFilledByTheOtherAndThenByRegularPosts() {
        var onlyGraph = recommendations(0, 8);
        assertThat(sources(FeedBlender.blend(10, onlyGraph, visible, List.of(), rows(regular(20))).items()))
                .isEqualTo("NGGNGGNGGN");

        var few = recommendations(1, 2);
        var page = FeedBlender.blend(10, few, visible, List.of(), rows(regular(20)));
        // the second content slot takes the graph post that is left, the rest are regular
        assertThat(sources(page.items())).isEqualTo("NCGNGNNNNN");
        assertThat(page.items()).hasSize(10);

        var none = FeedBlender.blend(10, List.of(), visible, List.of(), rows(regular(20)));
        assertThat(sources(none.items())).isEqualTo("NNNNNNNNNN");
    }

    @Test
    void neighbouringRecommendationsPreferDifferentSellers() {
        put(post(1, 5, minutes(500)));
        put(post(2, 5, minutes(501)));
        put(post(3, 6, minutes(502)));
        var queue = List.of(content(1), graph(2), graph(3));
        var page = FeedBlender.blend(3, queue, visible, List.of(), rows(regular(20)));
        assertThat(ids(page.items())).containsExactly(1000L, 1L, 3L);

        // with nobody else to choose, the same seller follows
        visible.remove(3L);
        page = FeedBlender.blend(3, queue, visible, List.of(), rows(regular(20)));
        assertThat(ids(page.items())).containsExactly(1000L, 1L, 2L);
    }

    @Test
    void waitingPostsAreDroppedOnceTheirNormalPositionIsReached() {
        var regular = regular(20);
        // 4 regular rows on page one end at row 3 (minute 103)
        PostSummary newer = post(50, 1, minutes(102));
        PostSummary sameTimeEarlierId = post(60, 2, minutes(103));
        PostSummary older = post(70, 3, minutes(300));
        var queue = new ArrayList<>(recommendations(3, 3));
        for (PostSummary p : List.of(newer, sameTimeEarlierId, older)) {
            put(p);
            queue.add(content(p.id()));
        }
        var page = FeedBlender.blend(10, queue, visible, List.of(), rows(regular));
        // 60 sorts after (minute 103, 997) because its id is smaller, so it is still ahead; 50 has had its turn
        assertThat(page.queue()).extracting(Entry::postId).containsExactly(60L, 70L);
    }

    @Test
    void nothingIsLeftWaitingOnTheLastPage() {
        var regular = new ArrayList<>(regular(2));
        var queue = recommendations(8, 0);
        queue.forEach(e -> regular.add(new Row(visible.get(e.postId()).createdAt(), e.postId(),
                visible.get(e.postId()))));
        var page = FeedBlender.blend(10, queue, visible, List.of(), rows(regular));

        // six picked, the two others are in the same page at their normal place
        assertThat(page.boundary()).isNull();
        assertThat(page.queue()).isEmpty();
        assertThat(ids(page.items())).containsExactlyInAnyOrder(1000L, 999L, 101L, 102L, 103L, 104L, 105L, 106L, 107L,
                108L);
    }

    /** Random feeds with shares and equal timestamps, paged to the end through the real cursor. */
    @Test
    void pagingShowsEveryPostExactlyOnceAndEveryShare() {
        Random random = new Random(42);
        for (int round = 0; round < 3000; round++) {
            visible.clear();
            int posts = random.nextInt(60);
            int times = 1 + random.nextInt(40);
            int authors = 1 + random.nextInt(4);
            List<Row> feed = new ArrayList<>();
            List<Entry> candidates = new ArrayList<>();
            List<Long> shares = new ArrayList<>();
            long shareId = 0;
            for (long id = 1; id <= posts; id++) {
                PostSummary post = post(id, 1 + random.nextInt(authors), minutes(random.nextInt(times)));
                feed.add(new Row(post.createdAt(), id, post));
                while (random.nextInt(5) == 0) {
                    Instant at = minutes(random.nextInt(times));
                    shareId++;
                    shares.add(shareId);
                    feed.add(new Row(at, -shareId, post.withShare(new ShareInfo(shareId, null, null, null, null, at))));
                }
                if (random.nextInt(3) == 0) {
                    put(post);
                    candidates.add(random.nextBoolean() ? graph(id) : content(id));
                }
            }
            Collections.shuffle(candidates, random);
            List<Entry> queue = FeedBlender.queue(candidates, visible, VIEWER, NOW);
            int size = 1 + random.nextInt(12);

            List<Long> seenPosts = new ArrayList<>();
            List<Long> seenShares = new ArrayList<>();
            List<Long> excluded = List.of();
            FeedCursor cursor = null;
            for (int page = 0; ; page++) {
                assertThat(page).as("round %s ends", round).isLessThan(200);
                // some queued posts stop being visible while scrolling, and come back in the normal feed query
                Map<Long, PostSummary> stillVisible = new HashMap<>(visible);
                var blended = FeedBlender.blend(size, queue, stillVisible, excluded,
                        rows(feed, cursor == null ? null : cursor.position()));
                assertThat(blended.items()).as("round %s", round).hasSizeLessThanOrEqualTo(size);
                for (PostSummary item : blended.items()) {
                    if (item.share() == null) {
                        seenPosts.add(item.id());
                    } else {
                        seenShares.add(item.share().id());
                    }
                }
                if (blended.boundary() == null) {
                    break;
                }
                cursor = FeedCursor.decode(
                        FeedCursor.encode(blended.boundary(), blended.queue(), blended.excluded()));
                queue = cursor.queue();
                excluded = cursor.excluded();
            }
            assertThat(seenPosts).as("round %s posts", round).doesNotHaveDuplicates().hasSize(posts);
            assertThat(seenShares).as("round %s shares", round).containsExactlyInAnyOrderElementsOf(shares);
        }
    }

    private record Row(Instant at, long sortId, PostSummary item) {
    }

    private static FeedBlender.Rows rows(List<Row> feed) {
        return rows(feed, null);
    }

    /** The feed query: (at, sortId) descending, from the cursor, excluded posts (not their shares) left out. */
    private static FeedBlender.Rows rows(List<Row> feed, CursorCodec.Cursor from) {
        Comparator<Row> order = Comparator.comparing(Row::at).thenComparingLong(Row::sortId).reversed();
        return (size, excluded) -> {
            List<Row> found = feed.stream()
                    .filter(r -> from == null || r.at().isBefore(from.createdAt())
                            || r.at().equals(from.createdAt()) && r.sortId() < from.id())
                    .filter(r -> r.sortId() < 0 || !excluded.contains(r.sortId()))
                    .sorted(order).limit(size + 1L).toList();
            String next = null;
            if (found.size() > size) {
                found = found.subList(0, size);
                next = CursorCodec.encode(found.getLast().at(), found.getLast().sortId());
            }
            return new CursorResponse<>(found.stream().map(Row::item).toList(), next);
        };
    }

    /** Regular rows with ids 1000, 999, … at minutes 100, 101, … ago, each by its own author. */
    private static List<Row> regular(int count) {
        List<Row> rows = new ArrayList<>();
        for (int i = 0; i < count; i++) {
            PostSummary post = post(1000 - i, 1000 - i, minutes(100 + i));
            rows.add(new Row(post.createdAt(), post.id(), post));
        }
        return rows;
    }

    /** Content posts 101…, graph posts 201…, all older than the regular rows, each by its own author. */
    private List<Entry> recommendations(int contentCount, int graphCount) {
        List<Entry> content = new ArrayList<>();
        List<Entry> graph = new ArrayList<>();
        for (long id = 101; id < 101 + contentCount; id++) {
            put(post(id, id, minutes(1000 + id)));
            content.add(content(id));
        }
        for (long id = 201; id < 201 + graphCount; id++) {
            put(post(id, id, minutes(1000 + id)));
            graph.add(graph(id));
        }
        return FeedBlender.merge(content, graph);
    }

    private void put(PostSummary post) {
        visible.put(post.id(), post);
    }

    private static Entry content(long id) {
        return new Entry(id, Basis.SIMILAR);
    }

    private static Entry graph(long id) {
        return new Entry(id, Basis.GRAPH);
    }

    private static Instant minutes(long ago) {
        return NOW.minus(Duration.ofMinutes(ago));
    }

    private static String sources(List<PostSummary> items) {
        StringBuilder out = new StringBuilder();
        items.forEach(i -> out.append(i.recommendation() == null ? 'N'
                : i.recommendation().basis().equals("GRAPH") ? 'G' : 'C'));
        return out.toString();
    }

    private static List<Long> ids(List<PostSummary> items) {
        return items.stream().map(PostSummary::id).toList();
    }

    private static PostSummary post(long id, long authorId, Instant createdAt) {
        return post(id, authorId, createdAt, false, false);
    }

    private static PostSummary post(long id, long authorId, Instant createdAt, boolean reacted, boolean saved) {
        return new PostSummary(id, "Post " + id, 1000, null, null, List.of(), 0, null, null, null,
                new UserSummary(authorId, "Author " + authorId, null, null), null, 0, 0, reacted, saved, createdAt,
                null, null);
    }
}
