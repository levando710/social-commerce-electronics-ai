import { Link } from 'react-router-dom';
import { api } from '../api/client.js';
import { Avatar, ErrorBox, LoadMore, PresenceAvatar, useCursorList, useLoad } from '../components/common.jsx';
import { PostFeed } from '../components/FeedPost.jsx';
import { MainNav } from '../components/MainNav.jsx';
import { useAuth } from '../context/AuthContext.jsx';

function RightSidebar() {
  const { user } = useAuth();
  const friends = useLoad(() => (user ? api.get('/users/me/friends', { size: 15 }) : Promise.resolve(null)), [user?.id]);
  const groups = useLoad(() => api.get('/groups', { size: 5 }), []);
  return (
    <aside className="fb-side right">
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
    </aside>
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
    <div className="fb-home">
      <MainNav showGroups />
      <section>
        <Composer />
        <ErrorBox error={list.error} />
        <PostFeed items={list.items} empty={list.loading ? 'Đang tải bảng tin…' : 'Chưa có bài nào trên bảng tin'} />
        <LoadMore list={list} />
      </section>
      <RightSidebar />
    </div>
  );
}
