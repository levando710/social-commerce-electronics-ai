package com.techmarket.common.perf;

import com.techmarket.common.db.Jdbc;
import com.techmarket.common.storage.StorageService;
import com.techmarket.common.util.SlugUtil;
import com.techmarket.common.util.TimeProvider;
import com.techmarket.upload.service.ImageProcessor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.context.annotation.Profile;
import org.springframework.core.annotation.Order;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Component;
import org.springframework.transaction.support.TransactionTemplate;

import javax.imageio.ImageIO;
import java.awt.BasicStroke;
import java.awt.Color;
import java.awt.Font;
import java.awt.FontMetrics;
import java.awt.GradientPaint;
import java.awt.Graphics2D;
import java.awt.RenderingHints;
import java.awt.image.BufferedImage;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.sql.Timestamp;
import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.Set;
import java.util.UUID;

/**
 * Dữ liệu demo để kiểm thử thủ công qua giao diện — profile "demo", chỉ chạy một lần (bỏ qua nếu đã có
 * an.nguyen@demo.local). Người dùng thật (tên, ảnh đại diện, ảnh bìa), bài đăng có ảnh thật đi qua đúng
 * pipeline xử lý ảnh, nhóm, bình luận, hội thoại, đánh giá, báo cáo, thông báo. Mật khẩu mọi tài khoản: Password1.
 */
@Slf4j
@Component
@Profile("demo")
@Order(200)
public class DemoDataSeeder implements ApplicationRunner {

    public static final String PASSWORD = "Password1";

    private static final String[] NAMES = {
            "Nguyễn Văn An", "Trần Thị Bình", "Lê Hoàng Cường", "Phạm Minh Dũng", "Hoàng Thị Em", "Vũ Đức Phong",
            "Đặng Thu Giang", "Bùi Quốc Huy", "Đỗ Ngọc Hà", "Ngô Thanh Khoa", "Dương Mỹ Linh", "Lý Gia Minh",
            "Trịnh Bảo Ngọc", "Mai Xuân Phúc", "Hồ Thị Quỳnh", "Phan Văn Sơn", "Tạ Minh Tâm", "Chu Thị Uyên",
            "Lâm Quang Vinh", "Kiều Anh Xuân", "Đinh Công Bảo", "Tôn Nữ Cẩm", "Quách Đức Duy", "Võ Thị Hạnh",
            "Từ Minh Khang", "Lưu Thị Lan", "Thái Văn Nam", "Cao Thị Oanh", "Hà Quốc Trung", "Mạc Thị Yến"};
    private static final String[] CITIES = {"Hà Nội", "TP Hồ Chí Minh", "Đà Nẵng", "Hải Phòng", "Cần Thơ", "Huế",
            "Nha Trang", "Biên Hòa"};
    private static final String[] BIOS = {
            "Dân văn phòng, hay đổi đồ công nghệ. Giao dịch nhanh gọn, uy tín.",
            "Sinh viên IT, chuyên laptop cũ giá tốt cho sinh viên.",
            "Mê Apple từ 2012. Máy nào bán cũng kiểm tra kỹ trước khi đăng.",
            "Bán đồ cá nhân dùng kỹ, không qua sửa chữa. Ưu tiên giao dịch trực tiếp.",
            "Thợ sửa điện thoại 8 năm kinh nghiệm, nhận test máy miễn phí.",
            "Thích săn deal, đổi máy liên tục nên hay thanh lý.",
            "Game thủ, chuyên gaming gear và laptop cấu hình cao.",
            "Mẹ bỉm sữa thanh lý đồ công nghệ của cả nhà :)"};

    /** Mẫu sản phẩm: danh mục, thương hiệu, model (null nếu không có), tên hiển thị, giá gốc, thông số. */
    private record Product(String category, String brand, String model, String name, long price, String cpu,
                           Integer ram, Integer storage, Double screen, String[] colors) {
    }

    private static final Product[] PRODUCTS = {
            new Product("dien-thoai", "Apple", "iPhone 13 Pro", "iPhone 13 Pro", 13_500_000, "Apple A15 Bionic", 6, 256, 6.1,
                    new String[]{"Xanh Sierra", "Bạc", "Vàng", "Than chì"}),
            new Product("dien-thoai", "Apple", "iPhone 14", "iPhone 14", 15_500_000, "Apple A15 Bionic", 6, 128, 6.1,
                    new String[]{"Tím", "Đen", "Trắng", "Xanh"}),
            new Product("dien-thoai", "Samsung", "Galaxy S23", "Galaxy S23", 12_000_000, "Snapdragon 8 Gen 2", 8, 256, 6.1,
                    new String[]{"Đen", "Kem", "Xanh lá", "Tím"}),
            new Product("dien-thoai", "Samsung", "Galaxy A54", "Galaxy A54 5G", 6_500_000, "Exynos 1380", 8, 128, 6.4,
                    new String[]{"Đen", "Trắng", "Tím"}),
            new Product("dien-thoai", "Xiaomi", "Redmi Note 12", "Redmi Note 12", 3_800_000, "Snapdragon 685", 6, 128, 6.67,
                    new String[]{"Xám", "Xanh", "Vàng"}),
            new Product("dien-thoai", "OPPO", "Reno8 T", "OPPO Reno8 T", 5_200_000, "Helio G99", 8, 256, 6.4,
                    new String[]{"Đen", "Cam"}),
            new Product("laptop", "Apple", "MacBook Air M1", "MacBook Air M1", 14_000_000, "Apple M1 8 nhân", 8, 256, 13.3,
                    new String[]{"Xám", "Bạc", "Vàng hồng"}),
            new Product("laptop", "Dell", "XPS 13 9310", "Dell XPS 13 9310", 16_000_000, "Core i7-1185G7", 16, 512, 13.4,
                    new String[]{"Bạc", "Trắng"}),
            new Product("laptop", "HP", "EliteBook 840 G8", "HP EliteBook 840 G8", 11_000_000, "Core i5-1145G7", 16, 512, 14.0,
                    new String[]{"Bạc"}),
            new Product("laptop", "Lenovo", "ThinkPad T14 Gen 2", "ThinkPad T14 Gen 2", 10_500_000, "Ryzen 5 Pro 5650U", 16, 512, 14.0,
                    new String[]{"Đen"}),
            new Product("laptop", "ASUS", "ZenBook 14 UX425", "ZenBook 14 UX425", 9_000_000, "Core i5-1135G7", 8, 512, 14.0,
                    new String[]{"Xám", "Xanh"}),
            new Product("may-tinh-bang", "Apple", "iPad Air 5", "iPad Air 5 WiFi", 11_000_000, "Apple M1", 8, 64, 10.9,
                    new String[]{"Xanh dương", "Tím", "Xám"}),
            new Product("may-tinh-bang", "Samsung", "Galaxy Tab S8", "Galaxy Tab S8", 10_000_000, "Snapdragon 8 Gen 1", 8, 128, 11.0,
                    new String[]{"Đen", "Bạc"}),
            new Product("dong-ho-thong-minh", "Apple", "Apple Watch Series 8", "Apple Watch Series 8 45mm", 6_500_000, null,
                    null, 32, 1.9, new String[]{"Đen", "Bạc", "Đỏ"}),
            new Product("phu-kien", "Apple", null, "AirPods Pro 2", 3_900_000, null, null, null, null, new String[]{"Trắng"}),
            new Product("phu-kien", "Samsung", null, "Củ sạc nhanh Samsung 25W chính hãng", 250_000, null, null, null, null,
                    new String[]{"Đen", "Trắng"}),
            new Product("phu-kien", "Xiaomi", null, "Pin dự phòng Xiaomi 20000mAh", 350_000, null, null, null, null,
                    new String[]{"Đen", "Trắng"}),
            new Product("phu-kien", "Lenovo", null, "Chuột không dây Lenovo", 300_000, null, null, null, null,
                    new String[]{"Đen"}),
            new Product("phu-kien", "ASUS", null, "Bàn phím cơ ASUS ROG Strix", 1_900_000, null, null, null, null,
                    new String[]{"Đen"}),
    };

    private static final String[] TITLE_SUFFIX = {"đẹp keng", "zin 100%", "fullbox", "giá tốt", "pin trâu",
            "như mới", "chính hãng VN/A", "bảo hành dài", "ít dùng", "cần bán gấp"};
    private static final String[] DESC_OPENING = {
            "Mình dùng được khoảng {m} tháng, nay lên đời nên để lại cho bạn nào cần.",
            "Máy mua chính hãng, dùng cẩn thận, chưa rơi rớt hay vào nước.",
            "Thanh lý vì công ty cấp máy mới, máy còn rất đẹp.",
            "Bán giúp người nhà, máy dùng kỹ, ngoại hình còn đẹp.",
            "Hàng xách tay, đã test đầy đủ chức năng."};
    private static final String[] DESC_DETAIL = {
            "Ngoại hình còn đẹp, có vài vết xước dăm rất nhỏ ở cạnh, màn hình không ám, không điểm chết.",
            "Pin còn tốt, dùng cả ngày thoải mái. Loa, mic, camera hoạt động bình thường.",
            "Máy chưa qua sửa chữa, còn tem bảo hành, có hóa đơn mua hàng.",
            "Tặng kèm ốp lưng và cường lực đã dán sẵn.",
            "Kèm hộp, sạc và cáp zin theo máy."};
    private static final String[] DESC_CLOSING = {
            "Ưu tiên giao dịch trực tiếp, bao test 7 ngày.",
            "Có ship COD toàn quốc, kiểm tra hàng rồi mới thanh toán.",
            "Giá có thương lượng nhẹ cho bạn thiện chí.",
            "Không trả giá qua tin nhắn, xem máy ưng thì bớt chút xăng xe."};
    private static final String[] COMMENTS = {"Còn hàng không bạn?", "Giá cuối bao nhiêu ạ?",
            "Máy có trầy xước gì không bạn?", "Ship về Đà Nẵng được không ạ?", "Bảo hành còn bao lâu vậy?",
            "Pin còn bao nhiêu % vậy shop?", "Có hộp và phụ kiện đầy đủ không?", "Cho mình xem thêm ảnh thực tế nhé",
            "Đổi ngang máy khác được không bạn?", "Mình ở gần, chiều nay qua xem được không?",
            "Giá này hơi cao so với thị trường nha", "Đã inbox, check tin nhắn nhé"};
    private static final String[] REPLIES = {"Còn bạn nhé, inbox mình", "Giá đã tốt rồi bạn ơi, bớt xăng xe thôi",
            "Máy đẹp lắm bạn, không có vết gì đáng kể", "Ship được bạn, COD toàn quốc", "Còn bảo hành 6 tháng bạn ạ",
            "Mình gửi ảnh qua tin nhắn rồi nhé", "Bạn qua xem trực tiếp cho yên tâm"};
    private static final String[][] CHAT = {
            {"Chào bạn, máy còn không ạ?", "Còn bạn ơi"},
            {"Máy có lỗi gì không bạn?", "Không lỗi gì bạn, dùng rất ổn"},
            {"Giá cuối bao nhiêu ạ?", "Bớt cho bạn 200k nhé"},
            {"Mình lấy nhé, mai qua xem máy được không?", "Ok bạn, 7h tối mai nha"},
            {"Bạn ở khu nào vậy?", "Mình ở gần trung tâm, có gửi định vị"},
            {"Ship COD được không?", "Được bạn, gửi thông tin nhận hàng nhé"}};
    private static final String[] RATING_COMMENTS = {"Giao dịch nhanh, máy đúng mô tả. Rất uy tín!",
            "Người bán nhiệt tình, đóng gói cẩn thận.", "Máy ổn, giao hơi chậm một chút.",
            "Hàng như hình, sẽ ủng hộ tiếp.", "Thái độ tốt, có bớt giá cho mình.", "Tạm ổn, máy có xước hơn mô tả."};

    private final JdbcTemplate jdbc;
    private final TransactionTemplate tx;
    private final PasswordEncoder passwordEncoder;
    private final ImageProcessor imageProcessor;
    private final StorageService storage;
    private final TimeProvider time;
    private final Random rnd = new Random(20261102L);

    public DemoDataSeeder(JdbcTemplate jdbc, TransactionTemplate tx, PasswordEncoder passwordEncoder,
                          ImageProcessor imageProcessor, StorageService storage, TimeProvider time) {
        this.jdbc = jdbc;
        this.tx = tx;
        this.passwordEncoder = passwordEncoder;
        this.imageProcessor = imageProcessor;
        this.storage = storage;
        this.time = time;
    }

    @Override
    public void run(ApplicationArguments args) {
        Integer exists = jdbc.queryForObject("SELECT count(*) FROM users WHERE email = 'an.nguyen@demo.local'",
                Integer.class);
        if (exists != null && exists > 0) {
            log.info("DemoDataSeeder: dữ liệu demo đã có, bỏ qua");
            return;
        }
        long start = System.currentTimeMillis();
        tx.executeWithoutResult(s -> seed());
        log.info("DemoDataSeeder: hoàn tất sau {} giây — 30 tài khoản *@demo.local, mật khẩu {}",
                (System.currentTimeMillis() - start) / 1000, PASSWORD);
    }

    // =====================================================================

    private void seed() {
        Instant now = time.now();
        List<Long> users = seedUsers(now);
        long locked = users.get(users.size() - 1);
        Set<String> blocks = seedSocial(users, now);
        Map<Long, List<Long>> groupsOf = new HashMap<>();
        List<Long> groups = seedGroups(users, locked, groupsOf, now);
        List<long[]> posts = seedPosts(users, locked, groupsOf, now); // [postId, authorId, status(0=available)]
        seedComments(posts, users, locked, blocks, now);
        seedSaved(posts, users, now);
        List<long[]> convs = seedConversations(posts, users, locked, blocks, now);
        seedRatings(convs, now);
        seedReports(users, posts, groups, convs, locked, now);
        seedFollowNotifications(now);
        recalcCounters();
        log.info("DemoDataSeeder: {} users, {} nhóm, {} bài, {} hội thoại", users.size(), groups.size(), posts.size(),
                convs.size());
    }

    private List<Long> seedUsers(Instant now) {
        String hash = passwordEncoder.encode(PASSWORD);
        List<Long> ids = new ArrayList<>();
        for (int i = 0; i < NAMES.length; i++) {
            String name = NAMES[i];
            String[] parts = name.split(" ");
            String email = SlugUtil.slugify(parts[parts.length - 1]) + "." + SlugUtil.slugify(parts[0]) + "@demo.local";
            Instant created = now.minus(Duration.ofDays(30 + rnd.nextInt(300)));
            boolean isLocked = i == NAMES.length - 1;
            long id = jdbc.queryForObject("""
                    INSERT INTO users (email, password_hash, full_name, bio, phone, location, status, locked_reason,
                                       created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?) RETURNING id""", Long.class,
                    email, hash, name, BIOS[i % BIOS.length], "09" + (10_000_000 + rnd.nextInt(89_999_999)),
                    CITIES[i % CITIES.length], isLocked ? "LOCKED" : "ACTIVE",
                    isLocked ? "Đăng bán hàng giả, nhiều người báo cáo lừa đảo" : null, ts(created), ts(created));
            String[] avatar = storeImage(id, "AVATAR", avatarImage(name, i), created);
            String[] cover = storeImage(id, "COVER", coverImage(name, i), created);
            jdbc.update("UPDATE users SET avatar_url = ?, cover_url = ? WHERE id = ?", avatar[0], cover[0], id);
            if (isLocked) {
                jdbc.update("""
                        INSERT INTO user_lock_history (user_id, action, reason, source, created_at)
                        VALUES (?, 'LOCK', 'Đăng bán hàng giả, nhiều người báo cáo lừa đảo', 'MANUAL', ?)""", id, ts(now));
            }
            ids.add(id);
        }
        return ids;
    }

    /** Theo dõi (vòng bạn bè chắc chắn + ngẫu nhiên) và 2 cặp chặn. Trả tập "a-b" đã chặn. */
    private Set<String> seedSocial(List<Long> users, Instant now) {
        int n = users.size() - 1; // bỏ user bị khóa
        Set<String> follows = new HashSet<>();
        for (int i = 0; i < n; i++) {
            follow(follows, users.get(i), users.get((i + 1) % n), now);
            follow(follows, users.get((i + 1) % n), users.get(i), now);
            int extra = 4 + rnd.nextInt(7);
            for (int k = 0; k < extra; k++) {
                follow(follows, users.get(i), users.get(rnd.nextInt(n)), now);
            }
        }
        Set<String> blocks = new HashSet<>();
        long[][] pairs = {{users.get(7), users.get(20)}, {users.get(12), users.get(25)}};
        for (long[] p : pairs) {
            jdbc.update("INSERT INTO user_blocks (blocker_id, blocked_id, created_at) VALUES (?, ?, ?)", p[0], p[1], ts(now));
            jdbc.update("DELETE FROM follows WHERE (follower_id = ? AND following_id = ?) OR (follower_id = ? AND following_id = ?)",
                    p[0], p[1], p[1], p[0]);
            blocks.add(p[0] + "-" + p[1]);
            blocks.add(p[1] + "-" + p[0]);
        }
        return blocks;
    }

    private void follow(Set<String> follows, long a, long b, Instant now) {
        if (a == b || !follows.add(a + "-" + b)) {
            return;
        }
        jdbc.update("INSERT INTO follows (follower_id, following_id, created_at) VALUES (?, ?, ?) ON CONFLICT DO NOTHING",
                a, b, ts(now.minus(Duration.ofHours(1 + rnd.nextInt(24 * 60)))));
    }

    private List<Long> seedGroups(List<Long> users, long locked, Map<Long, List<Long>> groupsOf, Instant now) {
        Object[][] defs = {
                {"Hội mua bán iPhone cũ", "Nơi trao đổi iPhone cũ uy tín. Bài đăng ghi rõ giá, tình trạng, khu vực.", "PUBLIC"},
                {"Laptop sinh viên giá rẻ", "Laptop dưới 12 triệu cho sinh viên. Cấm spam, cấm đăng hàng dựng.", "PUBLIC"},
                {"Samsung Fan Club VN", "Cộng đồng người dùng Samsung, mua bán - trao đổi - hỏi đáp.", "PUBLIC"},
                {"Đồ công nghệ Hà Nội", "Mua bán đồ công nghệ khu vực Hà Nội, ưu tiên giao dịch trực tiếp.", "PUBLIC"},
                {"Đồ công nghệ Sài Gòn", "Chợ đồ công nghệ cũ TP HCM.", "PUBLIC"},
                {"Hội săn deal MacBook", "Chia sẻ deal MacBook mới và cũ. Bài bán phải kèm số lần sạc pin.", "PUBLIC"},
                {"Phụ kiện chính hãng", "Sạc, cáp, tai nghe, chuột, bàn phím chính hãng.", "PUBLIC"},
                {"Thanh lý nội bộ công ty ABC", "Nhóm kín thanh lý đồ dùng nội bộ, chỉ nhân viên công ty.", "PRIVATE"},
                {"Gaming Gear Việt Nam", "Nhóm kín cho game thủ: chuột, phím, tai nghe, laptop gaming.", "PRIVATE"}};
        List<Long> ids = new ArrayList<>();
        List<Long> active = users.subList(0, users.size() - 1);
        for (int gi = 0; gi < defs.length; gi++) {
            long owner = active.get((gi * 3) % active.size());
            String privacy = (String) defs[gi][2];
            Instant created = now.minus(Duration.ofDays(20 + rnd.nextInt(120)));
            long g = jdbc.queryForObject("""
                    INSERT INTO groups (name, description, privacy, auto_approve, owner_id, member_count, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, 1, ?, ?) RETURNING id""", Long.class, defs[gi][0], defs[gi][1], privacy,
                    "PUBLIC".equals(privacy), owner, ts(created), ts(created));
            String[] cover = storeImage(owner, "GROUP", coverImage((String) defs[gi][0], gi + 40), created);
            jdbc.update("UPDATE groups SET cover_url = ? WHERE id = ?", cover[0], g);
            addMember(g, owner, "OWNER", created, groupsOf);
            Set<Long> members = new HashSet<>(List.of(owner));
            int count = 6 + rnd.nextInt(10);
            for (int k = 0; k < count; k++) {
                long u = active.get(rnd.nextInt(active.size()));
                if (members.add(u)) {
                    addMember(g, u, members.size() == 2 ? "ADMIN" : "MEMBER", created.plus(Duration.ofDays(1 + rnd.nextInt(15))),
                            groupsOf);
                }
            }
            // yêu cầu chờ duyệt cho nhóm riêng tư, 1 người bị cấm ở nhóm đầu
            if ("PRIVATE".equals(privacy)) {
                for (int k = 0; k < 3; k++) {
                    long u = active.get(rnd.nextInt(active.size()));
                    if (!members.contains(u)) {
                        jdbc.update("""
                                INSERT INTO group_join_requests (group_id, user_id, message, status, created_at)
                                VALUES (?, ?, ?, 'PENDING', ?) ON CONFLICT DO NOTHING""", g, u,
                                "Cho mình tham gia với ạ, mình là thành viên công ty", ts(now.minus(Duration.ofHours(2 + k))));
                    }
                }
            }
            if (gi == 0) {
                jdbc.update("INSERT INTO group_bans (group_id, user_id, banned_by, reason, created_at) VALUES (?, ?, ?, ?, ?)",
                        g, locked, owner, "Đăng bán hàng giả", ts(now));
            }
            ids.add(g);
        }
        return ids;
    }

    private void addMember(long g, long u, String role, Instant at, Map<Long, List<Long>> groupsOf) {
        jdbc.update("INSERT INTO group_members (group_id, user_id, role, joined_at) VALUES (?, ?, ?, ?) ON CONFLICT DO NOTHING",
                g, u, role, ts(at));
        groupsOf.computeIfAbsent(u, k -> new ArrayList<>()).add(g);
    }

    private List<long[]> seedPosts(List<Long> users, long locked, Map<Long, List<Long>> groupsOf, Instant now) {
        Map<String, Long> categoryIds = idMap("SELECT slug AS k, id FROM categories");
        Map<String, Long> brandIds = idMap("SELECT name AS k, id FROM brands");
        Map<String, Long> modelIds = idMap("SELECT name AS k, id FROM product_models");
        List<long[]> posts = new ArrayList<>();
        int total = 150;
        for (int i = 0; i < total; i++) {
            long author = i < 4 ? locked : users.get(rnd.nextInt(users.size() - 1));
            Product p = PRODUCTS[rnd.nextInt(PRODUCTS.length)];
            String color = p.colors()[rnd.nextInt(p.colors().length)];
            long price = Math.max(100_000, Math.round(p.price() * (0.75 + rnd.nextDouble() * 0.5) / 50_000) * 50_000);
            int battery = 78 + rnd.nextInt(22);
            String title = p.name() + (p.storage() != null && p.ram() != null ? " " + p.storage() + "GB" : "") + " "
                    + color.toLowerCase() + ", " + TITLE_SUFFIX[rnd.nextInt(TITLE_SUFFIX.length)];
            String description = DESC_OPENING[rnd.nextInt(DESC_OPENING.length)].replace("{m}", String.valueOf(3 + rnd.nextInt(20)))
                    + "\n\n" + DESC_DETAIL[rnd.nextInt(DESC_DETAIL.length)] + "\n" + DESC_DETAIL[rnd.nextInt(DESC_DETAIL.length)]
                    + (p.cpu() != null ? "\n\nCấu hình: " + p.cpu() + (p.ram() != null ? ", RAM " + p.ram() + "GB" : "")
                    + (p.storage() != null ? ", bộ nhớ " + p.storage() + "GB" : "") + "." : "")
                    + "\n\n" + DESC_CLOSING[rnd.nextInt(DESC_CLOSING.length)];
            int roll = rnd.nextInt(100);
            String status = roll < 74 ? "AVAILABLE" : roll < 89 ? "SOLD" : roll < 97 ? "HIDDEN" : "REMOVED";
            List<Long> myGroups = groupsOf.getOrDefault(author, List.of());
            Long group = !myGroups.isEmpty() && rnd.nextInt(100) < 25 ? myGroups.get(rnd.nextInt(myGroups.size())) : null;
            String visibility = group == null && rnd.nextInt(100) < 12 ? "FRIENDS" : "PUBLIC";
            String condition = new String[]{"NEW", "LIKE_NEW", "LIKE_NEW", "GOOD", "GOOD", "FAIR", "POOR"}[rnd.nextInt(7)];
            Instant created = now.minus(Duration.ofMinutes(10 + (long) i * 190 + rnd.nextInt(120)));
            String specs = specsJson(p, color, battery);
            long id = jdbc.queryForObject("""
                    INSERT INTO posts (author_id, group_id, category_id, brand_id, model_id, title, description, price,
                      condition, condition_percent, specs, accessories, location, visibility, status, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CAST(? AS jsonb), ?, ?, ?, ?, ?, ?) RETURNING id""", Long.class,
                    author, group, categoryIds.get(p.category()), brandIds.get(p.brand()),
                    p.model() == null ? null : modelIds.get(p.model()), title, description, price, condition,
                    85 + rnd.nextInt(15), specs, rnd.nextBoolean() ? "Hộp, sạc, cáp zin" : null,
                    CITIES[rnd.nextInt(CITIES.length)], visibility, status, ts(created), ts(created));
            int images = 1 + rnd.nextInt(3);
            for (int k = 0; k < images; k++) {
                String[] img = storeImage(author, "POST", productImage(p, color, k, images, i), created);
                jdbc.update("INSERT INTO post_images (post_id, url, thumbnail_url, sort_order) VALUES (?, ?, ?, ?)",
                        id, img[0], img[1], k);
            }
            posts.add(new long[]{id, author, "AVAILABLE".equals(status) ? 0 : 1, group == null ? 0 : group,
                    "FRIENDS".equals(visibility) ? 1 : 0});
            if (i % 30 == 29) {
                log.info("DemoDataSeeder: đã tạo {}/{} bài", i + 1, total);
            }
        }
        return posts;
    }

    private String specsJson(Product p, String color, int battery) {
        StringBuilder sb = new StringBuilder("{\"color\":\"").append(color).append('"');
        if (p.cpu() != null) {
            sb.append(",\"cpu\":\"").append(p.cpu()).append('"');
        }
        if (p.ram() != null) {
            sb.append(",\"ramGb\":").append(p.ram());
        }
        if (p.storage() != null) {
            sb.append(",\"storageGb\":").append(p.storage());
        }
        if (p.screen() != null) {
            sb.append(",\"screenInch\":").append(p.screen());
        }
        if (!"phu-kien".equals(p.category())) {
            sb.append(",\"batteryHealth\":").append(battery);
        }
        return sb.append('}').toString();
    }

    private void seedComments(List<long[]> posts, List<Long> users, long locked, Set<String> blocks, Instant now) {
        for (long[] post : posts) {
            if (post[1] == locked || rnd.nextInt(100) >= 65) {
                continue;
            }
            Instant postAt = jdbc.queryForObject("SELECT created_at FROM posts WHERE id = ?", Timestamp.class, post[0]).toInstant();
            String title = jdbc.queryForObject("SELECT title FROM posts WHERE id = ?", String.class, post[0]);
            int roots = 1 + rnd.nextInt(5);
            for (int k = 0; k < roots; k++) {
                long u = users.get(rnd.nextInt(users.size() - 1));
                if (u == post[1] || blocks.contains(u + "-" + post[1])) {
                    continue;
                }
                Instant at = between(postAt, now);
                String content = COMMENTS[rnd.nextInt(COMMENTS.length)];
                long c = insertComment(post[0], u, null, content, at);
                notification(post[1], "POST_COMMENTED", u, "POST", post[0],
                        "{\"postTitle\":" + q(title) + ",\"commentId\":" + c + ",\"commentExcerpt\":" + q(content) + "}", at);
                if (rnd.nextInt(100) < 60) {
                    insertComment(post[0], post[1], c, REPLIES[rnd.nextInt(REPLIES.length)], between(at, now));
                }
            }
        }
    }

    private long insertComment(long post, long user, Long parent, String content, Instant at) {
        return jdbc.queryForObject("""
                INSERT INTO comments (post_id, user_id, parent_id, content, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?) RETURNING id""", Long.class, post, user, parent, content, ts(at), ts(at));
    }

    private void seedSaved(List<long[]> posts, List<Long> users, Instant now) {
        for (int i = 0; i < users.size() - 1; i++) {
            long u = users.get(i);
            int n = 2 + rnd.nextInt(5);
            for (int k = 0; k < n; k++) {
                long[] p = posts.get(rnd.nextInt(posts.size()));
                if (p[1] != u && p[2] == 0 && p[3] == 0 && p[4] == 0) {
                    jdbc.update("INSERT INTO saved_posts (user_id, post_id, created_at) VALUES (?, ?, ?) ON CONFLICT DO NOTHING",
                            u, p[0], ts(now.minus(Duration.ofHours(rnd.nextInt(200)))));
                }
            }
        }
    }

    /** Hội thoại người mua ↔ người bán quanh một bài đang bán. Trả [convId, buyer, seller]. */
    private List<long[]> seedConversations(List<long[]> posts, List<Long> users, long locked, Set<String> blocks,
                                           Instant now) {
        List<long[]> convs = new ArrayList<>();
        Set<String> pairs = new HashSet<>();
        int attempts = 0;
        while (convs.size() < 45 && attempts++ < 500) {
            long[] p = posts.get(rnd.nextInt(posts.size()));
            long seller = p[1];
            long buyer = users.get(rnd.nextInt(users.size() - 1));
            if (p[2] != 0 || p[3] != 0 || p[4] != 0 || seller == locked || buyer == seller
                    || blocks.contains(buyer + "-" + seller)) {
                continue;
            }
            long a = Math.min(buyer, seller);
            long b = Math.max(buyer, seller);
            if (!pairs.add(a + "-" + b)) {
                continue;
            }
            Instant at = now.minus(Duration.ofHours(1 + rnd.nextInt(24 * 12)));
            long conv = jdbc.queryForObject("INSERT INTO conversations (user1_id, user2_id, created_at) VALUES (?, ?, ?) RETURNING id",
                    Long.class, a, b, ts(at));
            message(conv, buyer, "POST_LINK", null, p[0], at, true);
            int rounds = 1 + rnd.nextInt(4);
            boolean lastUnread = rnd.nextInt(100) < 40;
            for (int r = 0; r < rounds; r++) {
                String[] qa = CHAT[(r + rnd.nextInt(CHAT.length)) % CHAT.length];
                at = at.plus(Duration.ofMinutes(2 + rnd.nextInt(30)));
                message(conv, buyer, "TEXT", qa[0], null, at, true);
                at = at.plus(Duration.ofMinutes(1 + rnd.nextInt(30)));
                message(conv, seller, "TEXT", qa[1], null, at, !(lastUnread && r == rounds - 1));
            }
            jdbc.update("UPDATE conversations SET last_message_at = ? WHERE id = ?", ts(at), conv);
            convs.add(new long[]{conv, buyer, seller});
        }
        return convs;
    }

    private long message(long conv, long sender, String type, String content, Long postId, Instant at, boolean read) {
        return jdbc.queryForObject("""
                INSERT INTO messages (conversation_id, sender_id, type, content, post_id, read_at, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?) RETURNING id""", Long.class, conv, sender, type, content, postId,
                read ? ts(at.plus(Duration.ofMinutes(1))) : null, ts(at));
    }

    /** Đã trao đổi hai chiều (Q38) nên được đánh giá; người mua đánh giá người bán, đôi khi ngược lại. */
    private void seedRatings(List<long[]> convs, Instant now) {
        for (int i = 0; i < convs.size(); i++) {
            long[] c = convs.get(i);
            if (i % 3 == 2) {
                continue;
            }
            int stars = rnd.nextInt(100) < 70 ? 5 : 3 + rnd.nextInt(2);
            Instant at = now.minus(Duration.ofHours(rnd.nextInt(100)));
            rating(c[1], c[2], stars, RATING_COMMENTS[rnd.nextInt(RATING_COMMENTS.length)], at);
            notification(c[2], "RATING_RECEIVED", c[1], "RATING", c[1], "{\"stars\":" + stars + "}", at);
            if (i % 4 == 0) {
                rating(c[2], c[1], 5, "Người mua dễ thương, giao dịch nhanh.", at);
            }
        }
    }

    private void rating(long rater, long ratee, int stars, String comment, Instant at) {
        jdbc.update("""
                INSERT INTO user_ratings (rater_id, ratee_id, stars, comment, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT DO NOTHING""", rater, ratee, stars, comment, ts(at), ts(at));
    }

    private void seedReports(List<Long> users, List<long[]> posts, List<Long> groups, List<long[]> convs, long locked,
                             Instant now) {
        long lockedPost = jdbc.queryForObject("SELECT id FROM posts WHERE author_id = ? ORDER BY id LIMIT 1", Long.class, locked);
        long anyPost = posts.get(10)[0];
        long anyPostAuthor = posts.get(10)[1];
        Long comment = jdbc.queryForObject("SELECT id FROM comments ORDER BY id LIMIT 1", Long.class);
        long commentAuthor = jdbc.queryForObject("SELECT user_id FROM comments WHERE id = ?", Long.class, comment);
        long[] conv = convs.get(0);
        long msg = jdbc.queryForObject("SELECT id FROM messages WHERE conversation_id = ? AND sender_id = ? ORDER BY id DESC LIMIT 1",
                Long.class, conv[0], conv[2]);
        Object[][] reports = {
                {users.get(0), "POST", lockedPost, "SCAM", "Người này nhận cọc rồi chặn liên lạc, ảnh lấy trên mạng."},
                {users.get(1), "POST", lockedPost, "FAKE_INFO", "Máy dựng, thông tin sai."},
                {users.get(2), "USER", locked, "SCAM", "Lừa đảo nhiều người trong nhóm."},
                {pick(users, anyPostAuthor), "POST", anyPost, "SPAM", "Đăng lặp lại nhiều lần trong ngày."},
                {pick(users, commentAuthor), "COMMENT", comment, "HARASSMENT", "Bình luận khiếm nhã."},
                {conv[1], "MESSAGE", msg, "HARASSMENT", "Nhắn tin gây khó chịu sau khi từ chối mua."},
                {users.get(5), "GROUP", groups.get(6), "PROHIBITED_ITEM", "Nhóm có nhiều bài bán hàng không rõ nguồn gốc."},
                {users.get(6), "USER", users.get(9), "OTHER", "Hẹn giao dịch nhưng không đến."}};
        for (Object[] r : reports) {
            if (((Number) r[0]).longValue() == ownerOf((String) r[1], ((Number) r[2]).longValue())) {
                continue;
            }
            jdbc.update("""
                    INSERT INTO reports (reporter_id, target_type, target_id, reason, description, created_at)
                    VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT DO NOTHING""", r[0], r[1], r[2], r[3], r[4],
                    ts(now.minus(Duration.ofHours(1 + rnd.nextInt(48)))));
        }
    }

    private long ownerOf(String type, long id) {
        return switch (type) {
            case "POST" -> jdbc.queryForObject("SELECT author_id FROM posts WHERE id = ?", Long.class, id);
            case "COMMENT" -> jdbc.queryForObject("SELECT user_id FROM comments WHERE id = ?", Long.class, id);
            case "MESSAGE" -> jdbc.queryForObject("SELECT sender_id FROM messages WHERE id = ?", Long.class, id);
            case "GROUP" -> jdbc.queryForObject("SELECT owner_id FROM groups WHERE id = ?", Long.class, id);
            default -> id;
        };
    }

    private long pick(List<Long> users, long exclude) {
        long u;
        do {
            u = users.get(rnd.nextInt(users.size() - 1));
        } while (u == exclude);
        return u;
    }

    private void seedFollowNotifications(Instant now) {
        jdbc.update("""
                INSERT INTO notifications (recipient_id, type, actor_id, target_type, target_id, data, read_at, created_at)
                SELECT f.following_id, 'NEW_FOLLOWER', f.follower_id, 'USER', f.follower_id,
                       jsonb_build_object('becameFriends', EXISTS (SELECT 1 FROM follows r
                         WHERE r.follower_id = f.following_id AND r.following_id = f.follower_id)),
                       CASE WHEN f.created_at < ? THEN f.created_at END, f.created_at
                FROM follows f JOIN users u ON u.id = f.following_id
                WHERE u.email LIKE '%@demo.local' AND f.created_at > ?""",
                ts(now.minus(Duration.ofDays(3))), ts(now.minus(Duration.ofDays(20))));
    }

    private void notification(long recipient, String type, long actor, String targetType, long targetId, String data,
                              Instant at) {
        if (recipient == actor) {
            return;
        }
        boolean read = at.isBefore(time.now().minus(Duration.ofDays(2)));
        jdbc.update("""
                INSERT INTO notifications (recipient_id, type, actor_id, target_type, target_id, data, read_at, created_at)
                VALUES (?, ?, ?, ?, ?, CAST(? AS jsonb), ?, ?)""", recipient, type, actor, targetType, targetId, data,
                read ? ts(at.plus(Duration.ofHours(1))) : null, ts(at));
    }

    private void recalcCounters() {
        jdbc.update("""
                UPDATE posts p SET comment_count = (SELECT count(*) FROM comments c WHERE c.post_id = p.id AND c.deleted_at IS NULL),
                                   save_count = (SELECT count(*) FROM saved_posts s WHERE s.post_id = p.id)
                WHERE p.author_id IN (SELECT id FROM users WHERE email LIKE '%@demo.local')""");
        jdbc.update("""
                UPDATE groups g SET member_count = (SELECT count(*) FROM group_members m WHERE m.group_id = g.id)
                WHERE g.owner_id IN (SELECT id FROM users WHERE email LIKE '%@demo.local')""");
        jdbc.update("""
                UPDATE users u SET
                  rating_avg = COALESCE((SELECT ROUND(AVG(stars)::numeric, 1) FROM user_ratings WHERE ratee_id = u.id), 0),
                  rating_count = (SELECT count(*) FROM user_ratings WHERE ratee_id = u.id)
                WHERE u.email LIKE '%@demo.local'""");
    }

    // ===================== Ảnh =====================

    /** Mã hóa ảnh → chạy qua ImageProcessor (giống UPL-01) → lưu file + uploaded_files. Trả [url, thumbnailUrl]. */
    private String[] storeImage(long owner, String purpose, BufferedImage image, Instant at) {
        try {
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            ImageIO.write(image, "png", out);
            ImageProcessor.Processed p = imageProcessor.process(out.toByteArray());
            String base = "demo/" + UUID.randomUUID();
            String key = base + "." + p.main().ext();
            String thumbKey = base + "_thumb." + p.thumbnail().ext();
            String url = storage.store(key, p.main().data(), p.main().mime());
            String thumb = storage.store(thumbKey, p.thumbnail().data(), p.thumbnail().mime());
            jdbc.update("""
                    INSERT INTO uploaded_files (owner_id, purpose, url, storage_key, mime_type, size_bytes, width, height,
                      thumbnail_url, thumbnail_key, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""", owner, purpose, url, key, p.main().mime(),
                    p.main().data().length, p.main().width(), p.main().height(), thumb, thumbKey, ts(at));
            return new String[]{url, thumb};
        } catch (IOException e) {
            throw new IllegalStateException(e);
        }
    }

    private BufferedImage productImage(Product p, String color, int angle, int total, int seed) {
        int w = 1000;
        int h = 750;
        BufferedImage img = new BufferedImage(w, h, BufferedImage.TYPE_INT_RGB);
        Graphics2D g = graphics(img);
        int base = 200 + (seed * 7) % 40;
        g.setPaint(new GradientPaint(0, 0, gray(base + 15), w, h, gray(base - 50)));
        g.fillRect(0, 0, w, h);
        g.setColor(gray(255, 40));
        g.fillOval(-200, 420, 700, 500);
        int dark = 25 + (color.hashCode() & 0x3F);
        int cx = w / 2 + (angle - 1) * 40;
        switch (p.category()) {
            case "dien-thoai" -> {
                g.setColor(gray(dark));
                g.fillRoundRect(cx - 115, 110, 230, 460, 48, 48);
                g.setColor(angle == 1 ? gray(dark + 30) : gray(70));
                g.fillRoundRect(cx - 100, 128, 200, 424, 34, 34);
                g.setColor(gray(dark));
                if (angle == 1) {
                    g.fillRoundRect(cx - 80, 150, 80, 80, 24, 24);
                    g.setColor(gray(15));
                    g.fillOval(cx - 70, 158, 28, 28);
                    g.fillOval(cx - 36, 192, 28, 28);
                } else {
                    g.fillRoundRect(cx - 36, 136, 72, 14, 10, 10);
                }
            }
            case "laptop" -> {
                g.setColor(gray(dark));
                g.fillRoundRect(cx - 270, 130, 540, 340, 18, 18);
                g.setColor(gray(80 + angle * 15));
                g.fillRect(cx - 250, 150, 500, 300);
                g.setColor(gray(dark + 20));
                g.fillRoundRect(cx - 330, 470, 660, 28, 14, 14);
                g.setColor(gray(dark - 10 < 0 ? 0 : dark - 10));
                g.fillRect(cx - 60, 470, 120, 8);
            }
            case "may-tinh-bang" -> {
                g.setColor(gray(dark));
                g.fillRoundRect(cx - 190, 110, 380, 500, 36, 36);
                g.setColor(gray(75 + angle * 20));
                g.fillRoundRect(cx - 170, 130, 340, 460, 20, 20);
            }
            case "dong-ho-thong-minh" -> {
                g.setColor(gray(dark + 30));
                g.fillRoundRect(cx - 55, 70, 110, 600, 30, 30);
                g.setColor(gray(dark));
                g.fillRoundRect(cx - 110, 220, 220, 270, 60, 60);
                g.setColor(gray(60));
                g.fillRoundRect(cx - 92, 238, 184, 234, 46, 46);
                g.setColor(gray(dark));
                g.fillRoundRect(cx + 105, 300, 16, 50, 6, 6);
            }
            default -> {
                g.setColor(gray(dark + 160));
                g.fillRoundRect(cx - 170, 170, 340, 300, 60, 60);
                g.setColor(gray(dark));
                g.setStroke(new BasicStroke(10));
                g.drawRoundRect(cx - 170, 170, 340, 300, 60, 60);
                g.fillOval(cx - 30, 300, 60, 60);
            }
        }
        text(g, p.name(), w, 640, Font.BOLD, 44, gray(20));
        text(g, color + " · ảnh " + (angle + 1) + "/" + total, w, 690, Font.PLAIN, 26, gray(50));
        g.dispose();
        return img;
    }

    private BufferedImage avatarImage(String name, int i) {
        BufferedImage img = new BufferedImage(400, 400, BufferedImage.TYPE_INT_RGB);
        Graphics2D g = graphics(img);
        int tone = 40 + (i * 37) % 160;
        g.setPaint(new GradientPaint(0, 0, gray(tone + 40), 400, 400, gray(tone - 30 < 0 ? 0 : tone - 30)));
        g.fillRect(0, 0, 400, 400);
        String[] parts = name.split(" ");
        String initials = ("" + parts[0].charAt(0) + parts[parts.length - 1].charAt(0)).toUpperCase();
        text(g, initials, 400, 250, Font.BOLD, 150, tone > 120 ? gray(20) : gray(245));
        g.dispose();
        return img;
    }

    private BufferedImage coverImage(String title, int i) {
        BufferedImage img = new BufferedImage(1500, 500, BufferedImage.TYPE_INT_RGB);
        Graphics2D g = graphics(img);
        int tone = 60 + (i * 29) % 140;
        g.setPaint(new GradientPaint(0, 0, gray(tone), 1500, 500, gray(Math.min(255, tone + 90))));
        g.fillRect(0, 0, 1500, 500);
        g.setColor(gray(255, 30));
        for (int k = 0; k < 6; k++) {
            int r = 120 + rnd.nextInt(260);
            g.fillOval(rnd.nextInt(1500) - r / 2, rnd.nextInt(500) - r / 2, r, r);
        }
        text(g, title, 1500, 290, Font.BOLD, 56, tone > 130 ? gray(25) : gray(240));
        g.dispose();
        return img;
    }

    private static Graphics2D graphics(BufferedImage img) {
        Graphics2D g = img.createGraphics();
        g.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
        g.setRenderingHint(RenderingHints.KEY_TEXT_ANTIALIASING, RenderingHints.VALUE_TEXT_ANTIALIAS_ON);
        return g;
    }

    /** Vẽ chữ căn giữa; máy không có font (JRE headless tối giản) thì bỏ qua chữ. */
    private static void text(Graphics2D g, String s, int width, int y, int style, int size, Color color) {
        try {
            g.setFont(new Font(Font.SANS_SERIF, style, size));
            g.setColor(color);
            FontMetrics fm = g.getFontMetrics();
            g.drawString(s, (width - fm.stringWidth(s)) / 2, y);
        } catch (Throwable e) {
            // không có font → ảnh không có chữ
        }
    }

    private static Color gray(int v) {
        int c = Math.max(0, Math.min(255, v));
        return new Color(c, c, c);
    }

    private static Color gray(int v, int alpha) {
        int c = Math.max(0, Math.min(255, v));
        return new Color(c, c, c, alpha);
    }

    // ===================== Tiện ích =====================

    private Map<String, Long> idMap(String sql) {
        Map<String, Long> m = new LinkedHashMap<>();
        jdbc.query(sql, rs -> {
            m.put(rs.getString("k"), rs.getLong("id"));
        });
        return m;
    }

    private Instant between(Instant from, Instant to) {
        long span = Math.max(60_000, to.toEpochMilli() - from.toEpochMilli());
        return from.plusMillis((long) (rnd.nextDouble() * span * 0.9) + 30_000);
    }

    private static String q(String s) {
        return "\"" + s.replace("\\", "\\\\").replace("\"", "\\\"") + "\"";
    }

    private static Timestamp ts(Instant i) {
        return Jdbc.ts(i);
    }
}
