package com.techmarket.feed.service;

import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.common.util.CursorCodec;
import com.techmarket.feed.service.FeedBlender.Basis;
import com.techmarket.feed.service.FeedBlender.Entry;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;

import java.time.Instant;
import java.util.List;
import java.util.stream.LongStream;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

class FeedCursorTest {

    private static final CursorCodec.Cursor POSITION =
            new CursorCodec.Cursor(Instant.ofEpochMilli(1_700_000_000_000L), -7);

    @Test
    void withoutRecommendationsItIsTheOrdinaryCursor() {
        String cursor = FeedCursor.encode(POSITION, List.of(), List.of());
        assertThat(cursor).isEqualTo(CursorCodec.encode(POSITION.createdAt(), POSITION.id()));
        assertThat(FeedCursor.decode(cursor)).isEqualTo(new FeedCursor(POSITION, List.of(), List.of()));
    }

    @Test
    void queueAndExcludedRoundTrip() {
        List<Entry> queue = List.of(new Entry(12, Basis.SIMILAR), new Entry(15, Basis.CATEGORY),
                new Entry(16, Basis.SEARCH), new Entry(17, Basis.SPECS), new Entry(18, Basis.SIMILAR));
        List<Long> excluded = List.of(3L, 4L);

        String cursor = FeedCursor.encode(POSITION, queue, excluded);

        assertThat(CursorCodec.unpack(cursor)).isEqualTo("1700000000000_-7|r=12s,15c,16q,17p,18s|x=3,4");
        assertThat(FeedCursor.decode(cursor)).isEqualTo(new FeedCursor(POSITION, queue, excluded));
        for (var only : List.of(new FeedCursor(POSITION, queue, List.of()),
                new FeedCursor(POSITION, List.of(), excluded))) {
            assertThat(FeedCursor.decode(FeedCursor.encode(only.position(), only.queue(), only.excluded())))
                    .isEqualTo(only);
        }
    }

    @Test
    void thirtyOfEachIsTheLimit() {
        assertThat(FeedCursor.decode(CursorCodec.pack("1_1|x=" + ids(30))).excluded()).hasSize(30);
        assertInvalid(CursorCodec.pack("1_1|x=" + ids(31)));
        assertInvalid(CursorCodec.pack("1_1|r=" + ids(31).replace(",", "s,") + "s"));
    }

    @Test
    void blankMeansFirstPage() {
        assertThat(FeedCursor.decode(null)).isNull();
        assertThat(FeedCursor.decode(" ")).isNull();
    }

    @ParameterizedTest
    @ValueSource(strings = {"abc", "1_1|", "1_1|r=", "1_1|x=", "1_1|r=5", "1_1|r=5z", "1_1|r=s", "1_1|r=0s",
        "1_1|r=-5s", "1_1|r=5s,", "1_1|x=0", "1_1|x=-1", "1_1|x=a", "1_1|x=1|r=2s", "1_1|x=1|x=2", "1_1|y=1",
        "1_1|r=1s|x=2|", "|r=1s"})
    void malformedCursorIsValidationError(String raw) {
        assertInvalid(CursorCodec.pack(raw));
    }

    @Test
    void notBase64IsValidationError() {
        assertInvalid("%%%");
    }

    private static String ids(int count) {
        return String.join(",", LongStream.rangeClosed(1, count).mapToObj(Long::toString).toList());
    }

    private static void assertInvalid(String cursor) {
        assertThatThrownBy(() -> FeedCursor.decode(cursor))
                .isInstanceOfSatisfying(BusinessException.class, e -> {
                    assertThat(e.getCode()).isEqualTo(ErrorCode.VALIDATION_ERROR);
                });
    }
}
