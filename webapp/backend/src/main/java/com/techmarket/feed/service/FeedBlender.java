package com.techmarket.feed.service;

import com.techmarket.common.api.CursorResponse;
import com.techmarket.common.util.CursorCodec;
import com.techmarket.post.dto.PostDtos;
import com.techmarket.post.dto.PostDtos.PostSummary;

import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Iterator;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.function.Predicate;

/**
 * Trộn bài gợi ý vào bảng tin (hàm thuần, không I/O).
 * <p>
 * Mỗi trang 10 mục gồm 4 bài thường (theo thời gian), 3 gợi ý theo nội dung và 3 gợi ý của mô hình đồ thị.
 * Thành viên vốn đã thấy các bài được gợi ý ở đúng vị trí thời gian của chúng, nên mỗi bài phải xuất hiện đúng
 * một lần: gợi ý của trang được chọn trước và loại khỏi truy vấn bài thường từ đó về sau; bài còn chờ mà đã tới
 * lượt ở vị trí thường thì bỏ khỏi hàng đợi.
 */
public final class FeedBlender {

    static final Duration MAX_AGE = Duration.ofDays(30);
    static final int QUEUE_PER_SOURCE = 15;
    /** N = bài thường, C = gợi ý theo nội dung, G = gợi ý của mô hình đồ thị; lặp lại khi trang dài hơn. */
    private static final String PATTERN = "NCGNCGNCGN";

    private FeedBlender() {
    }

    /** Các lý do đủ riêng cho người xem; "newest" của ai-service không được chèn. */
    public enum Basis {
        SIMILAR('s', "Nội dung gần với bài bạn đã xem, lưu hoặc hỏi người bán"),
        CATEGORY('c', "Cùng loại hàng hoặc thương hiệu bạn đã quan tâm"),
        SEARCH('q', "Khớp với nội dung bạn vừa tìm"),
        SPECS('p', "Cấu hình và giá gần với món bạn đã quan tâm"),
        GRAPH('g', "Theo mô hình đồ thị đã huấn luyện (thử nghiệm)");

        private final char code;
        private final String reason;

        Basis(char code, String reason) {
            this.code = code;
            this.reason = reason;
        }

        char code() {
            return code;
        }

        /** Mã basis của ai-service ("similar"…); null nếu không dùng cho bảng tin. */
        static Basis of(String name) {
            for (Basis b : values()) {
                if (b.name().toLowerCase(Locale.ROOT).equals(name)) {
                    return b;
                }
            }
            return null;
        }

        static Basis ofCode(char code) {
            for (Basis b : values()) {
                if (b.code == code) {
                    return b;
                }
            }
            return null;
        }

        PostDtos.Recommendation recommendation() {
            return new PostDtos.Recommendation(name(), reason);
        }
    }

    /** Một bài gợi ý chờ được chèn; basis GRAPH nghĩa là của mô hình đồ thị, còn lại là theo nội dung. */
    public record Entry(long postId, Basis basis) {

        boolean fromGraph() {
            return basis == Basis.GRAPH;
        }
    }

    /** Nguồn bài thường: tối đa size mục kể từ vị trí hiện tại, bỏ các bài trong excluded. */
    @FunctionalInterface
    interface Rows {
        CursorResponse<PostSummary> fetch(int size, List<Long> excluded);
    }

    /**
     * items: trang đã trộn; boundary: vị trí cho trang sau (null nếu hết); queue: còn chờ; excluded: đã chèn,
     * các trang sau phải bỏ qua.
     */
    record Blended(List<PostSummary> items, CursorCodec.Cursor boundary, List<Entry> queue, List<Long> excluded) {
    }

    /**
     * Xen kẽ hai danh sách, bắt đầu từ content; bài trùng giữ lần xuất hiện đầu (và basis của lần đó); hết một
     * danh sách thì lấy tiếp từ danh sách kia.
     */
    static List<Entry> merge(List<Entry> content, List<Entry> graph) {
        Set<Long> seen = new HashSet<>();
        List<Entry> merged = new ArrayList<>(content.size() + graph.size());
        for (int i = 0; i < Math.max(content.size(), graph.size()); i++) {
            for (List<Entry> source : List.of(content, graph)) {
                if (i < source.size() && seen.add(source.get(i).postId())) {
                    merged.add(source.get(i));
                }
            }
        }
        return merged;
    }

    /**
     * Hàng đợi lập ở trang đầu, giữ thứ tự của AI: bỏ bài của chính mình, đã lưu, đã thả tim, cũ hơn 30 ngày;
     * mỗi nguồn tối đa {@link #QUEUE_PER_SOURCE} bài.
     *
     * @param visible các bài người xem được thấy và còn bán
     */
    static List<Entry> queue(List<Entry> ranked, Map<Long, PostSummary> visible, long viewerId, Instant now) {
        Instant oldest = now.minus(MAX_AGE);
        List<Entry> queue = new ArrayList<>();
        int content = 0;
        int graph = 0;
        for (Entry entry : ranked) {
            PostSummary post = visible.get(entry.postId());
            if (post == null || post.author().id() == viewerId || post.isSaved() || post.isReacted()
                    || post.createdAt().isBefore(oldest)
                    || (entry.fromGraph() ? graph : content) == QUEUE_PER_SOURCE) {
                continue;
            }
            queue.add(entry);
            if (entry.fromGraph()) {
                graph++;
            } else {
                content++;
            }
        }
        return queue;
    }

    /**
     * Một trang: chọn gợi ý cho các ô C và G, lấy bài thường cho phần còn lại, rồi ghép theo mẫu.
     *
     * @param size     số mục tối đa của trang (≥ 1)
     * @param visible  các bài trong queue mà người xem còn được thấy (kiểm tra lại ở mỗi trang)
     * @param excluded các bài đã chèn ở những trang trước
     */
    static Blended blend(int size, List<Entry> queue, Map<Long, PostSummary> visible, List<Long> excluded, Rows rows) {
        Set<Long> taken = new HashSet<>(excluded);
        List<Entry> waiting = new ArrayList<>(queue.stream()
                .filter(e -> visible.containsKey(e.postId()) && taken.add(e.postId())).toList());
        Map<Integer, Entry> picks = pick(size, waiting, visible);

        List<Long> placed = new ArrayList<>(excluded);
        picks.values().forEach(e -> placed.add(e.postId()));
        // The first slot of the pattern is always a regular one, so at least one row is asked for.
        CursorResponse<PostSummary> page = rows.fetch(size - picks.size(), placed);
        CursorCodec.Cursor boundary = CursorCodec.decode(page.nextCursor());

        List<PostSummary> items = new ArrayList<>(size);
        Iterator<PostSummary> regular = page.items().iterator();
        for (int slot = 0; slot < size; slot++) {
            Entry pick = picks.get(slot);
            if (pick != null) {
                items.add(visible.get(pick.postId()).withRecommendation(pick.basis().recommendation()));
            } else if (regular.hasNext()) {
                items.add(regular.next());
            }
        }

        // Dropped for good: its turn at the normal position has come (on this page, or there is no later page).
        Set<Long> shown = new HashSet<>();
        page.items().stream().filter(i -> i.share() == null).forEach(i -> shown.add(i.id()));
        waiting.removeIf(e -> boundary == null || shown.contains(e.postId())
                || !isAfter(visible.get(e.postId()), boundary));
        return new Blended(items, boundary, waiting, placed);
    }

    /**
     * Chọn bài cho các ô gợi ý và bỏ chúng khỏi waiting. Hết nguồn của ô thì lấy nguồn kia; hết cả hai thì ô đó
     * dành cho bài thường. Nếu được thì tránh hai gợi ý liền nhau của cùng một người bán.
     */
    private static Map<Integer, Entry> pick(int size, List<Entry> waiting, Map<Long, PostSummary> visible) {
        Map<Integer, Entry> picks = new HashMap<>();
        for (int slot = 0; slot < size; slot++) {
            char kind = PATTERN.charAt(slot % PATTERN.length());
            if (kind == 'N' || waiting.isEmpty()) {
                continue;
            }
            Predicate<Entry> own = e -> e.fromGraph() == (kind == 'G');
            List<Entry> candidates = waiting.stream().filter(own).toList();
            if (candidates.isEmpty()) {
                candidates = waiting;
            }
            Entry previous = picks.get(slot - 1);
            Long avoid = previous == null ? null : visible.get(previous.postId()).author().id();
            Entry chosen = candidates.stream()
                    .filter(e -> avoid == null || visible.get(e.postId()).author().id() != avoid)
                    .findFirst().orElse(candidates.getFirst());
            picks.put(slot, chosen);
            waiting.remove(chosen);
        }
        return picks;
    }

    /** Bài còn nằm sau vị trí này trong thứ tự (createdAt DESC, id DESC), tức là thuộc một trang sau. */
    private static boolean isAfter(PostSummary post, CursorCodec.Cursor position) {
        int byTime = post.createdAt().compareTo(position.createdAt());
        return byTime < 0 || (byTime == 0 && post.id() < position.id());
    }
}
