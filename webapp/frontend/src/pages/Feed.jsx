import { useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api/client.js';
import AiProductCard from '../components/AiProductCard.jsx';
import { Avatar, ErrorBox, LoadMore, PresenceAvatar, useCursorList, useLoad } from '../components/common.jsx';
import { PostFeed } from '../components/FeedPost.jsx';
import { FeedLayout } from '../components/layout/PageLayouts.jsx';
import { MainNav } from '../components/MainNav.jsx';
import { useAuth } from '../context/AuthContext.jsx';

const RECOMMENDATION_LIMIT = 3;

function Recommendations() {
  // Chế độ mô hình đồ thị là thử nghiệm: mặc định tắt.
  const [graph, setGraph] = useState(false);
  const { data } = useLoad(() => api.get('/ai/recommendations', { limit: RECOMMENDATION_LIMIT, graph }), [graph]);
  if (!data || (!graph && !data.results.length)) return null;
  return (
    <section className="card ai-recommendations">
      <h2>Gợi ý cho bạn</h2>
      <label style={{ display: 'flex', gap: 6, alignItems: 'center', fontSize: 13, marginBottom: 8 }}>
        <input type="checkbox" checked={graph} onChange={(e) => setGraph(e.target.checked)} style={{ width: 'auto' }} />
        Dùng mô hình đồ thị đã huấn luyện (thử nghiệm)
      </label>
      {data.mode === 'graph' && (
        <p className="muted" style={{ fontSize: 12, marginTop: 0 }}>
          Mô hình học trên dữ liệu Amazon, chưa chứng minh gợi ý tốt hơn cách mặc định.
        </p>
      )}
      <div className="ai-products">
        {data.results.map(({ postId, post, reason }) => (
          <AiProductCard key={postId} post={post}><div className="small">{reason}</div></AiProductCard>
        ))}
      </div>
    </section>
  );
}

function RightSidebar() {
  const { user } = useAuth();
  const friends = useLoad(() => (user ? api.get('/users/me/friends', { size: 15 }) : Promise.resolve(null)), [user?.id]);
  const groups = useLoad(() => api.get('/groups', { size: 5 }), []);
  return (
    <div className="fb-rail">
      {user && (
        <>
          <h4>Bạn bè</h4>
          {!friends.data?.items?.length && <div className="muted" style={{ padding: '0 8px' }}>Theo dõi chéo nhau để trở thành bạn bè.</div>}
          {friends.data?.items?.map((f) => (
            <Link key={f.id} to={`/users/${f.id}`} className="contact"><PresenceAvatar user={f} />{f.fullName}</Link>
          ))}
          <hr />
        </>
      )}
      <h4>Gợi ý nhóm</h4>
      {groups.data?.items?.map((g) => (
        <Link key={g.id} to={`/groups/${g.id}`} className="contact">
          <span className="avatar" style={{ borderRadius: 8 }}>👥</span>
          <span>{g.name}<div className="muted">{g.memberCount} thành viên · {g.privacy === 'PRIVATE' ? 'Riêng tư' : 'Công khai'}</div></span>
        </Link>
      ))}
    </div>
  );
}

/** Ô "Bạn đang muốn bán gì?" như ô đăng trạng thái. */
export function Composer({ groupId }) {
  const { user } = useAuth();
  if (!user) {
    return (
      <div className="card" style={{ marginBottom: 16 }}>
        <Link to="/login">Đăng nhập</Link> để đăng bán, bình luận và nhắn tin với người bán.
      </div>
    );
  }
  const to = groupId ? `/posts/new?groupId=${groupId}` : '/posts/new';
  return (
    <div className="card" style={{ marginBottom: 16 }}>
      <div className="composer">
        <Avatar user={user} />
        <Link to={to} className="fake-input">{user.fullName.split(' ').pop()} ơi, bạn đang muốn bán gì?</Link>
      </div>
      <div className="composer-actions">
        <Link to={to}>🖼 Ảnh sản phẩm</Link>
        <Link to={to}>🏷 Đặt giá</Link>
        <Link to={to}>👥 Bán trong nhóm</Link>
      </div>
    </div>
  );
}

export default function Feed() {
  const { user } = useAuth();
  const list = useCursorList((cursor) => api.get('/feed', { cursor, size: 10 }), [user?.id], `feed:${user?.id ?? 'guest'}`);
  return (
    <FeedLayout left={<MainNav showGroups />} right={<RightSidebar />}>
      <Composer />
      {user && <Recommendations key={user.id} />}
      <ErrorBox error={list.error} />
      <PostFeed items={list.items} empty={list.loading ? 'Đang tải bảng tin…' : 'Chưa có bài nào trên bảng tin'} />
      <LoadMore list={list} />
    </FeedLayout>
  );
}
