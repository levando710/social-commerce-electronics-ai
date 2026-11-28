import { useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { api } from '../api/client.js';
import { Avatar, ErrorBox, Field, LoadMore, Loading, Modal, Pager, PresenceAvatar, ReportButton, presenceText, useCursorList, useLoad } from '../components/common.jsx';
import { usePresence } from '../context/RealtimeContext.jsx';
import { PostFeed } from '../components/FeedPost.jsx';
import { Composer } from './Feed.jsx';
import { useAuth } from '../context/AuthContext.jsx';
import { useToast } from '../context/ToastContext.jsx';
import { stars, timeAgo } from '../utils.js';

/** USER-03 — trang cá nhân kiểu mạng xã hội. */
export default function Profile() {
  const { id } = useParams();
  const { user, isAdmin } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const [tab, setTab] = useState('posts');
  const profile = useLoad(() => api.get(`/users/${id}`), [id, user?.id]);
  const [rateOpen, setRateOpen] = useState(false);

  if (profile.loading && !profile.data) return <Loading />;
  if (profile.error) return <div className="fb-center"><ErrorBox error={profile.error} /></div>;
  const p = profile.data;
  const rel = p.relationship;
  const isMe = user && user.id === p.id;

  const act = async (fn, msg) => {
    try {
      await fn();
      if (msg) toast.push(msg);
      profile.reload();
    } catch (e) {
      toast.error(e);
    }
  };

  return (
    <>
      <div className="cover-wrap">
        <div className="cover-inner">
          {p.coverUrl ? <img className="cover" src={p.coverUrl} alt="" /> : <div className="cover" />}
          <div className="cover-info">
            <PresenceAvatar user={p} size="lg" />
            <div className="text">
              <h1>{p.fullName}</h1>
              <ProfilePresence userId={p.id} />
              <div className="muted" style={{ fontSize: 15 }}>
                {p.followerCount} người theo dõi · {p.followingCount} đang theo dõi · {p.postCount} bài đăng
                {' · '}<span className="stars">{stars(p.ratingAvg)}</span> {Number(p.ratingAvg).toFixed(1)} ({p.ratingCount})
              </div>
              {rel?.isFriend && <span className="tag dark" style={{ marginTop: 6 }}>Bạn bè</span>}
              {rel && !rel.isFriend && rel.isFollowedBy && <span className="tag" style={{ marginTop: 6 }}>Đang theo dõi bạn</span>}
            </div>
            <div className="row">
              {isMe && <Link to="/posts/new" className="btn">＋ Tạo bài đăng</Link>}
              {isMe && <Link to="/me" className="btn secondary">✎ Chỉnh sửa trang cá nhân</Link>}
              {rel && (
                <>
                  {rel.isFollowing
                    ? <button className="secondary" onClick={() => act(() => api.del(`/users/${p.id}/follow`), 'Đã bỏ theo dõi')}>✓ Đang theo dõi</button>
                    : <button onClick={() => act(() => api.post(`/users/${p.id}/follow`), 'Đã theo dõi')}>＋ Theo dõi</button>}
                  <button className="secondary" onClick={async () => {
                    try {
                      const c = await api.post('/conversations', { userId: p.id });
                      navigate(`/messages/${c.id}`);
                    } catch (e) { toast.error(e); }
                  }}>✉ Nhắn tin</button>
                  <button className="secondary" disabled={!rel.canRate} onClick={() => setRateOpen(true)}
                    title={rel.canRate ? '' : 'Chỉ đánh giá được người đã nhắn tin qua lại với bạn'}>★ Đánh giá</button>
                  <button className="ghost" onClick={() => confirm(`Chặn ${p.fullName}? Hai bên sẽ không thấy nhau.`)
                    && act(async () => { await api.post(`/users/${p.id}/block`); navigate('/'); }, 'Đã chặn')}>⛔ Chặn</button>
                  {!isAdmin && <ReportButton targetType="USER" targetId={p.id} />}
                </>
              )}
            </div>
          </div>
          <div className="cover-tabs">
            {[['posts', 'Bài viết'], ['ratings', 'Đánh giá'], ['followers', 'Người theo dõi'], ['following', 'Đang theo dõi']].map(([k, v]) => (
              <button key={k} className={tab === k ? 'active' : ''} onClick={() => setTab(k)}>{v}</button>
            ))}
          </div>
        </div>
      </div>

      <div className="profile-body">
        <aside className="card">
          <h2>Giới thiệu</h2>
          {p.bio ? <p style={{ whiteSpace: 'pre-wrap' }}>{p.bio}</p> : <p className="muted">Chưa có giới thiệu</p>}
          {p.location && <p>📍 Sống tại <strong>{p.location}</strong></p>}
          <p>★ Điểm uy tín <strong>{Number(p.ratingAvg).toFixed(1)}</strong>/5 từ {p.ratingCount} đánh giá</p>
        </aside>
        <section>
          {tab === 'posts' && (
            <>
              {isMe && <Composer />}
              <UserPosts userId={p.id} />
            </>
          )}
          {tab === 'ratings' && <Ratings userId={p.id} />}
          {tab === 'followers' && <UserList url={`/users/${p.id}/followers`} />}
          {tab === 'following' && <UserList url={`/users/${p.id}/following`} />}
        </section>
      </div>

      {rateOpen && <RateModal userId={p.id} onClose={() => { setRateOpen(false); profile.reload(); }} />}
    </>
  );
}

function ProfilePresence({ userId }) {
  const p = usePresence(userId);
  const text = presenceText(p);
  return text ? <div className={'presence-text' + (p?.online ? ' on' : '')} style={{ fontSize: 14 }}>{text}</div> : null;
}

/** Tab "Bài viết": mặc định là dòng thời gian (bài đăng + lượt chia sẻ, lướt vô hạn); lọc trạng thái → USER-04. */
function UserPosts({ userId }) {
  const [status, setStatus] = useState('');
  return (
    <>
      <div className="card row" style={{ marginBottom: 16 }}>
        <strong>{status ? 'Bài đăng bán' : 'Dòng thời gian'}</strong>
        <span className="spacer" />
        <select value={status} onChange={(e) => setStatus(e.target.value)} style={{ width: 'auto' }}>
          <option value="">Tất cả (kèm bài đã chia sẻ)</option>
          <option value="AVAILABLE">Đang bán</option>
          <option value="SOLD">Đã bán</option>
        </select>
      </div>
      {status ? <PostsByStatus userId={userId} status={status} /> : <Timeline userId={userId} />}
    </>
  );
}

function Timeline({ userId }) {
  const { user } = useAuth();
  const list = useCursorList((cursor) => api.get(`/users/${userId}/timeline`, { cursor, size: 10 }), [userId, user?.id],
    `timeline:${userId}:${user?.id ?? 'guest'}`);
  return (
    <>
      <ErrorBox error={list.error} />
      <PostFeed items={list.items} empty={list.loading ? 'Đang tải…' : 'Chưa có bài viết nào'} />
      <LoadMore list={list} />
    </>
  );
}

function PostsByStatus({ userId, status }) {
  const [page, setPage] = useState(0);
  const res = useLoad(() => api.get(`/users/${userId}/posts`, { status, page, size: 10 }), [userId, status, page]);
  return (
    <>
      <ErrorBox error={res.error} />
      <PostFeed items={res.data?.items} />
      <Pager page={res.data} onChange={setPage} />
    </>
  );
}

function Ratings({ userId }) {
  const [page, setPage] = useState(0);
  const res = useLoad(() => api.get(`/users/${userId}/ratings`, { page, size: 10 }), [userId, page]);
  if (!res.data) return <ErrorBox error={res.error} />;
  const { summary, items } = res.data;
  return (
    <div className="card">
      <h2>Đánh giá · {Number(summary.avg).toFixed(1)} ★ ({summary.count})</h2>
      {['5', '4', '3', '2', '1'].map((s) => (
        <div key={s} className="row small" style={{ marginBottom: 4 }}>
          <span style={{ width: 30 }}>{s} ★</span>
          <div style={{ flex: 1, background: 'var(--c-100)', borderRadius: 2 }}>
            <div className="bar" style={{ width: summary.count ? `${(summary.distribution[s] / summary.count) * 100}%` : 0 }} />
          </div>
          <span className="muted" style={{ width: 30 }}>{summary.distribution[s]}</span>
        </div>
      ))}
      <hr />
      {items.items.length === 0 && <div className="muted">Chưa có đánh giá</div>}
      {items.items.map((r) => (
        <div key={r.id} className="fb-comment">
          <Link to={`/users/${r.rater.id}`}><Avatar user={r.rater} /></Link>
          <div>
            <div className="bubble-c">
              <Link to={`/users/${r.rater.id}`} className="who">{r.rater.fullName}</Link>
              <div className="stars">{stars(r.stars)}</div>
              {r.comment && <div>{r.comment}</div>}
            </div>
            <div className="acts"><span>{timeAgo(r.updatedAt)}</span></div>
          </div>
        </div>
      ))}
      <Pager page={items} onChange={setPage} />
    </div>
  );
}

function UserList({ url }) {
  const [page, setPage] = useState(0);
  const res = useLoad(() => api.get(url, { page, size: 20 }), [url, page]);
  return (
    <div className="card">
      <ErrorBox error={res.error} />
      {res.data?.items.length === 0 && <div className="muted">Chưa có ai</div>}
      {res.data?.items.map((u) => (
        <Link key={u.id} to={`/users/${u.id}`} className="contact"><Avatar user={u} />{u.fullName}</Link>
      ))}
      <Pager page={res.data} onChange={setPage} />
    </div>
  );
}

function RateModal({ userId, onClose }) {
  const toast = useToast();
  const mine = useLoad(() => api.get(`/users/${userId}/rating/me`).catch(() => null), [userId]);
  const [starsVal, setStars] = useState(null);
  const [comment, setComment] = useState(null);
  const s = starsVal ?? mine.data?.stars ?? 5;
  const c = comment ?? mine.data?.comment ?? '';
  return (
    <Modal title="Đánh giá người dùng" onClose={onClose}>
      <Field label="Số sao">
        <div className="row">
          {[1, 2, 3, 4, 5].map((n) => (
            <button key={n} type="button" className={n <= s ? '' : 'secondary'} onClick={() => setStars(n)}>★</button>
          ))}
        </div>
      </Field>
      <Field label="Nhận xét">
        <textarea maxLength={1000} value={c} onChange={(e) => setComment(e.target.value)} />
      </Field>
      <div className="row">
        <button onClick={async () => {
          try {
            await api.put(`/users/${userId}/rating`, { stars: s, comment: c || null });
            toast.push('Đã lưu đánh giá');
            onClose();
          } catch (e) { toast.error(e); }
        }}>Lưu đánh giá</button>
        {mine.data && (
          <button className="danger" onClick={async () => {
            try {
              await api.del(`/users/${userId}/rating`);
              toast.push('Đã xóa đánh giá');
              onClose();
            } catch (e) { toast.error(e); }
          }}>Xóa đánh giá</button>
        )}
      </div>
    </Modal>
  );
}
