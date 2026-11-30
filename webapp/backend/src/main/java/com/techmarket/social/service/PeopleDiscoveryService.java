package com.techmarket.social.service;

import com.techmarket.common.api.PageQuery;
import com.techmarket.common.api.PageResponse;
import com.techmarket.common.db.SqlArrays;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.ratelimit.RateLimited;
import com.techmarket.common.util.SlugUtil;
import com.techmarket.social.dto.SocialDtos;
import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.RowMapper;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.text.Normalizer;
import java.util.List;

/**
 * Tìm người theo tên và gợi ý theo dõi. Chỉ trả tài khoản ACTIVE chưa xóa, bỏ chính mình và người có quan hệ
 * chặn (hai chiều). Không tìm theo và không trả email / số điện thoại.
 *
 * <p>Bạn chung = người là bạn (follow chéo) của cả hai. Nhóm chung = nhóm đang hoạt động mà cả hai là thành viên,
 * tức luôn là nhóm người xem đã tham gia nên không lộ thành viên của nhóm riêng tư khác. Cùng khu vực = hai chuỗi
 * khu vực giống nhau sau khi bỏ dấu, không phân biệt hoa thường.
 */
@Service
@RequiredArgsConstructor
public class PeopleDiscoveryService {

    public static final int MIN_QUERY_LENGTH = 2;
    public static final int MAX_QUERY_LENGTH = 100;
    public static final int DEFAULT_SUGGESTIONS = 10;

    /** Số người cùng khu vực tối đa đưa vào xếp hạng (mới đăng ký trước). */
    private static final int NEARBY_POOL = 500;

    /** Số người tối đa lấy từ nhóm "có bạn chung" và nhóm "có nhóm chung" đưa vào xếp hạng. */
    private static final int NETWORK_POOL = 300;

    /** Tài khoản được phép hiển thị (alias u). */
    private static final String VISIBLE =
            " u.status = 'ACTIVE' AND u.deleted_at IS NULL AND u.id <> :me AND u.id <> ALL(:blocked) ";

    /** Được gợi ý: hiển thị được, không phải Admin và chưa theo dõi. */
    private static final String SUGGESTIBLE = VISIBLE
            + " AND u.role <> 'ADMIN' AND NOT EXISTS"
            + " (SELECT 1 FROM follows done WHERE done.follower_id = :me AND done.following_id = u.id) ";

    /** Bạn của người xem, và khu vực đã chuẩn hóa của người xem (NULL nếu để trống). */
    private static final String VIEWER_CTES = """
            WITH my_friends AS (
              SELECT f.following_id AS id FROM follows f
              JOIN follows r ON r.follower_id = f.following_id AND r.following_id = f.follower_id
              JOIN users x ON x.id = f.following_id AND x.status = 'ACTIVE' AND x.deleted_at IS NULL
              WHERE f.follower_id = :me AND f.following_id <> ALL(:blocked)),
            viewer AS (
              SELECT nullif(lower(unaccent_immutable(btrim(location))), '') AS area FROM users WHERE id = :me)
            """;

    private static final String SAME_AREA =
            " coalesce(lower(unaccent_immutable(btrim(u.location))) = viewer.area, FALSE) ";

    private static final String CARD_COLUMNS =
            " u.id, u.full_name, u.avatar_url, u.rating_avg, u.location, "
                    + " EXISTS (SELECT 1 FROM follows f WHERE f.follower_id = u.id AND f.following_id = :me)"
                    + " AS is_followed_by, "
                    + SAME_AREA + "AS same_area ";

    private static final RowMapper<SocialDtos.Person> PERSON = (rs, i) -> new SocialDtos.Person(
            rs.getLong("id"), rs.getString("full_name"), rs.getString("avatar_url"), rs.getBigDecimal("rating_avg"),
            rs.getString("location"), rs.getBoolean("is_following"), rs.getBoolean("is_followed_by"),
            rs.getInt("mutual_friends"), rs.getInt("shared_groups"), rs.getBoolean("same_area"));

    private final NamedParameterJdbcTemplate jdbc;
    private final BlockService blockService;
    private final PopularUsers popularUsers;

    /**
     * Tên chứa chuỗi tìm (không phân biệt dấu, hoa thường). Tên có một từ bắt đầu bằng chuỗi tìm đứng trước,
     * trong mỗi nhóm xếp theo tên đã bỏ dấu.
     */
    @RateLimited(action = "user-search", user = "me")
    @Transactional(readOnly = true)
    public PageResponse<SocialDtos.Person> search(long me, String q, PageQuery page) {
        // term đã bỏ dấu rồi mới escape, nên trong SQL không bỏ dấu mẫu thêm lần nữa
        String term = SlugUtil.likeEscape(foldedTerm(q));
        MapSqlParameterSource p = viewerParams(me)
                .addValue("contains", "%" + term + "%").addValue("wordStart", "% " + term + "%")
                .addValue("limit", page.size()).addValue("offset", page.offset());
        String from = " FROM users u WHERE" + VISIBLE
                + "AND unaccent_immutable(u.full_name) ILIKE :contains ";
        // Ngữ cảnh (bạn chung, nhóm chung…) chỉ tính cho các dòng của trang hiện tại, trong cùng một câu lệnh.
        String sql = VIEWER_CTES
                + ", hits AS (SELECT u.id, CASE WHEN ' ' || unaccent_immutable(u.full_name) ILIKE :wordStart"
                + " THEN 0 ELSE 1 END AS rank, lower(unaccent_immutable(u.full_name)) AS sort_name" + from
                + " ORDER BY rank, sort_name, u.id LIMIT :limit OFFSET :offset) "
                + "SELECT" + CARD_COLUMNS + """
                ,
                  EXISTS (SELECT 1 FROM follows f WHERE f.follower_id = :me AND f.following_id = u.id) AS is_following,
                  (SELECT count(*) FROM my_friends mf
                     WHERE EXISTS (SELECT 1 FROM follows a WHERE a.follower_id = u.id AND a.following_id = mf.id)
                       AND EXISTS (SELECT 1 FROM follows b WHERE b.follower_id = mf.id AND b.following_id = u.id))
                    AS mutual_friends,
                  (SELECT count(*) FROM group_members mine
                     JOIN groups g ON g.id = mine.group_id AND g.deleted_at IS NULL AND g.status = 'ACTIVE'
                     JOIN group_members theirs ON theirs.group_id = mine.group_id AND theirs.user_id = u.id
                     WHERE mine.user_id = :me) AS shared_groups
                FROM hits h JOIN users u ON u.id = h.id CROSS JOIN viewer
                ORDER BY h.rank, h.sort_name, u.id""";
        List<SocialDtos.Person> items = jdbc.query(sql, p, PERSON);
        Long total = jdbc.queryForObject("SELECT count(*)" + from, p, Long.class);
        return PageResponse.of(items, page, total == null ? 0 : total);
    }

    /**
     * Người chưa theo dõi, xếp theo: số bạn chung, số nhóm chung, cùng khu vực, số người theo dõi, mới đăng ký.
     * Ứng viên gồm người có một trong ba tín hiệu đầu, cộng thêm người được theo dõi nhiều và người mới đăng ký để
     * tài khoản mới vẫn có gợi ý.
     *
     * <p>Mỗi nhóm ứng viên đều có trần, áp sau khi đã loại trừ; số bạn chung / nhóm chung vẫn đếm đủ. Người được
     * theo dõi nhiều và số người theo dõi của họ lấy từ {@link PopularUsers} (chậm tối đa 1 phút).
     */
    @RateLimited(action = "user-suggestions", user = "me")
    @Transactional(readOnly = true)
    public List<SocialDtos.Person> suggestions(long me, int limit) {
        PopularUsers.Snapshot popular = popularUsers.get();
        MapSqlParameterSource p = viewerParams(me).addValue("limit", limit).addValue("nearby", NEARBY_POOL)
                .addValue("network", NETWORK_POOL)
                .addValue("popularIds", SqlArrays.bigint(popular.ids()), SqlArrays.arrayType())
                .addValue("popularFollowers", SqlArrays.bigint(popular.followers()), SqlArrays.arrayType());
        String sql = VIEWER_CTES + """
                , mutual AS (
                  SELECT a.following_id AS id, count(*) AS n FROM my_friends mf
                  JOIN follows a ON a.follower_id = mf.id
                  JOIN follows b ON b.follower_id = a.following_id AND b.following_id = mf.id
                  GROUP BY a.following_id),
                shared AS (
                  SELECT theirs.user_id AS id, count(*) AS n FROM group_members mine
                  JOIN groups g ON g.id = mine.group_id AND g.deleted_at IS NULL AND g.status = 'ACTIVE'
                  JOIN group_members theirs ON theirs.group_id = mine.group_id
                  WHERE mine.user_id = :me
                  GROUP BY theirs.user_id),
                popular AS (
                  SELECT t.id, t.n
                  FROM unnest(CAST(:popularIds AS bigint[]), CAST(:popularFollowers AS bigint[])) AS t(id, n)),
                """
                + "candidates AS ("
                + " (SELECT u.id FROM mutual m JOIN users u ON u.id = m.id CROSS JOIN viewer"
                + "   LEFT JOIN shared s ON s.id = m.id WHERE" + SUGGESTIBLE
                + "   ORDER BY m.n DESC, coalesce(s.n, 0) DESC," + SAME_AREA + "DESC, u.id DESC LIMIT :network)"
                // người có bạn chung luôn xếp trên, nên nhóm này chỉ cần xếp theo số nhóm chung
                + " UNION (SELECT u.id FROM shared s JOIN users u ON u.id = s.id CROSS JOIN viewer WHERE" + SUGGESTIBLE
                + "   ORDER BY s.n DESC," + SAME_AREA + "DESC, u.id DESC LIMIT :network)"
                + " UNION (SELECT u.id FROM users u CROSS JOIN viewer WHERE u.location IS NOT NULL"
                + "   AND lower(unaccent_immutable(btrim(u.location))) = viewer.area AND" + SUGGESTIBLE
                + "   ORDER BY u.id DESC LIMIT :nearby)"
                + " UNION (SELECT u.id FROM popular pop JOIN users u ON u.id = pop.id WHERE" + SUGGESTIBLE
                + "   ORDER BY pop.n DESC, u.id DESC LIMIT :limit)"
                + " UNION (SELECT u.id FROM users u WHERE" + SUGGESTIBLE + "ORDER BY u.id DESC LIMIT :limit)) "
                + "SELECT" + CARD_COLUMNS + """
                ,
                  FALSE AS is_following,
                  coalesce(m.n, 0) AS mutual_friends,
                  coalesce(s.n, 0) AS shared_groups
                FROM candidates c JOIN users u ON u.id = c.id CROSS JOIN viewer
                LEFT JOIN mutual m ON m.id = u.id
                LEFT JOIN shared s ON s.id = u.id
                LEFT JOIN popular pop ON pop.id = u.id
                """
                + "WHERE" + SUGGESTIBLE
                // chỉ người ngoài danh sách phổ biến (ít người theo dõi) mới phải đếm tại chỗ
                + "ORDER BY mutual_friends DESC, shared_groups DESC, same_area DESC,"
                + " coalesce(pop.n, (SELECT count(*) FROM follows f WHERE f.following_id = u.id)) DESC,"
                + " u.id DESC LIMIT :limit";
        return jdbc.query(sql, p, PERSON);
    }

    private MapSqlParameterSource viewerParams(long me) {
        return new MapSqlParameterSource("me", me)
                .addValue("blocked", SqlArrays.bigint(blockService.blockedIdsOf(me)), SqlArrays.arrayType());
    }

    /**
     * Chuẩn hóa NFC, gộp khoảng trắng / ký tự điều khiển rồi bỏ dấu bằng đúng hàm dùng cho cột tên. Độ dài tối thiểu
     * tính cả trên chuỗi đã bỏ dấu (dấu rời bỏ đi là rỗng); độ dài ngoài khoảng cho phép: 400.
     */
    private String foldedTerm(String q) {
        String s = collapseSpaces(q == null ? "" : Normalizer.normalize(q, Normalizer.Form.NFC));
        int length = s.codePointCount(0, s.length());
        if (length < MIN_QUERY_LENGTH || length > MAX_QUERY_LENGTH) {
            throw invalidLength();
        }
        String folded = collapseSpaces(jdbc.queryForObject("SELECT unaccent_immutable(:q)",
                new MapSqlParameterSource("q", s), String.class));
        if (folded.codePointCount(0, folded.length()) < MIN_QUERY_LENGTH) {
            throw invalidLength();
        }
        return folded;
    }

    private static String collapseSpaces(String s) {
        return s.replaceAll("(?U)[\\s\\p{Cntrl}]+", " ").strip();
    }

    private static BusinessException invalidLength() {
        return BusinessException.validation("q",
                "Từ khóa tìm kiếm phải từ " + MIN_QUERY_LENGTH + " đến " + MAX_QUERY_LENGTH + " ký tự");
    }
}
