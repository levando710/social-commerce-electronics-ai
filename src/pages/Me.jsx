import { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { api, tokens } from '../api/client.js';
import { Avatar, ErrorBox, Field, ImageUploader, Pager, useLoad } from '../components/common.jsx';
import { PostFeed } from '../components/FeedPost.jsx';
import { useAuth } from '../context/AuthContext.jsx';
import { useToast } from '../context/ToastContext.jsx';
import { POST_STATUS, REPORT_REASONS, dateTime } from '../utils.js';

const TABS = [
  ['profile', 'Hồ sơ'],
  ['posts', 'Bài đăng của tôi'],
  ['saved', 'Đã lưu'],
  ['friends', 'Bạn bè'],
  ['blocks', 'Đã chặn'],
  ['reports', 'Báo cáo của tôi'],
  ['security', 'Bảo mật'],
];

export default function Me() {
  const [sp, setSp] = useSearchParams();
  const tab = sp.get('tab') || 'profile';
  return (
    <div className="fb-home" style={{ gridTemplateColumns: '280px minmax(0, 680px)', justifyContent: 'center' }}>
      <aside className="fb-side" style={{ display: 'block' }}>
        <h4>Cài đặt & quản lý</h4>
        {TABS.map(([k, v]) => (
          <button key={k} className="item" onClick={() => setSp({ tab: k })}
            style={{ width: '100%', border: 'none', justifyContent: 'flex-start',
              background: tab === k ? 'var(--c-200)' : 'transparent', color: 'var(--c-900)' }}>
            {v}
          </button>
        ))}
      </aside>
      <section>
        {tab === 'profile' && <ProfileTab />}
        {tab === 'posts' && <MyPosts />}
        {tab === 'saved' && <Saved />}
        {tab === 'friends' && <Friends />}
        {tab === 'blocks' && <Blocks />}
        {tab === 'reports' && <MyReports />}
        {tab === 'security' && <Security />}
      </section>
    </div>
  );
}

function ProfileTab() {
  const { user, reload } = useAuth();
  const toast = useToast();
  const [form, setForm] = useState({ fullName: user.fullName, bio: user.bio || '', phone: user.phone || '', location: user.location || '' });
  const [avatar, setAvatar] = useState([]);
  const [cover, setCover] = useState([]);

  const save = async (e) => {
    e.preventDefault();
    try {
      await api.put('/users/me', { ...form, bio: form.bio || null, phone: form.phone || null, location: form.location || null });
      toast.push('Đã lưu hồ sơ');
      reload();
    } catch (err) {
      toast.error(err);
    }
  };
  const saveImages = async () => {
    try {
      await api.patch('/users/me/images', { avatarUrl: avatar[0]?.url, coverUrl: cover[0]?.url });
      setAvatar([]);
      setCover([]);
      toast.push('Đã cập nhật ảnh');
      reload();
    } catch (err) {
      toast.error(err);
    }
  };

  return (
    <div className="stack">
      <div className="card">
        <div className="row" style={{ marginBottom: 12 }}>
          <Avatar user={user} size="lg" />
          <div>
            <h2 style={{ margin: 0 }}>{user.fullName}</h2>
            <div className="muted">{user.email} · {user.role} · ★ {Number(user.ratingAvg).toFixed(1)} ({user.ratingCount})</div>
            <Link to={`/users/${user.id}`}>Xem trang cá nhân →</Link>
          </div>
        </div>
        <form onSubmit={save}>
          <Field label="Họ tên"><input required maxLength={100} value={form.fullName} onChange={(e) => setForm({ ...form, fullName: e.target.value })} /></Field>
          <Field label="Giới thiệu"><textarea maxLength={500} value={form.bio} onChange={(e) => setForm({ ...form, bio: e.target.value })} /></Field>
          <div className="field-row">
            <Field label="Số điện thoại"><input maxLength={20} value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} /></Field>
            <Field label="Khu vực"><input maxLength={100} value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} /></Field>
          </div>
          <button>Lưu hồ sơ</button>
        </form>
      </div>
      <div className="card">
        <h2>Ảnh đại diện & ảnh bìa</h2>
        <div className="field-row">
          <Field label="Ảnh đại diện"><ImageUploader purpose="AVATAR" value={avatar} onChange={setAvatar} max={1} /></Field>
          <Field label="Ảnh bìa"><ImageUploader purpose="COVER" value={cover} onChange={setCover} max={1} /></Field>
        </div>
        <button disabled={!avatar.length && !cover.length} onClick={saveImages}>Cập nhật ảnh</button>
      </div>
    </div>
  );
}

function MyPosts() {
  const [status, setStatus] = useState('');
  const [page, setPage] = useState(0);
  const res = useLoad(() => api.get('/users/me/posts', { status, page, size: 10 }), [status, page]);
  return (
    <>
      <div className="card row" style={{ marginBottom: 16 }}>
        <strong>Bài đăng của tôi</strong>
        <span className="spacer" />
        <select value={status} onChange={(e) => { setStatus(e.target.value); setPage(0); }} style={{ width: 'auto' }}>
          <option value="">Tất cả</option>
          {Object.entries(POST_STATUS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </select>
        <Link to="/posts/new" className="btn small">＋ Tạo bài</Link>
      </div>
      <ErrorBox error={res.error} />
      <PostFeed items={res.data?.items} empty="Bạn chưa có bài đăng nào" />
      <Pager page={res.data} onChange={setPage} />
    </>
  );
}

function Saved() {
  const [page, setPage] = useState(0);
  const res = useLoad(() => api.get('/users/me/saved-posts', { page, size: 10 }), [page]);
  return (
    <>
      <div className="card" style={{ marginBottom: 16 }}><strong>Bài đã lưu</strong></div>
      <PostFeed items={res.data?.items} empty="Chưa lưu bài nào" onChanged={res.reload} />
      <Pager page={res.data} onChange={setPage} />
    </>
  );
}

function Friends() {
  const [q, setQ] = useState('');
  const [page, setPage] = useState(0);
  const res = useLoad(() => api.get('/users/me/friends', { q, page, size: 20 }), [q, page]);
  return (
    <div className="card">
      <h2>Bạn bè</h2>
      <p className="muted">Bạn bè là những người bạn theo dõi và họ cũng theo dõi lại bạn.</p>
      <input placeholder="Tìm theo tên…" value={q} onChange={(e) => { setQ(e.target.value); setPage(0); }} />
      <div style={{ marginTop: 8 }}>
        {res.data?.items.length === 0 && <div className="muted">Chưa có bạn bè</div>}
        {res.data?.items.map((u) => <Link key={u.id} to={`/users/${u.id}`} className="contact"><Avatar user={u} />{u.fullName}</Link>)}
      </div>
      <Pager page={res.data} onChange={setPage} />
    </div>
  );
}

function Blocks() {
  const toast = useToast();
  const [page, setPage] = useState(0);
  const res = useLoad(() => api.get('/users/me/blocks', { page, size: 20 }), [page]);
  return (
    <div className="card">
      <h2>Đã chặn</h2>
      {res.data?.items.length === 0 && <div className="muted">Bạn chưa chặn ai</div>}
      {res.data?.items.map((b) => (
        <div key={b.user.id} className="row between" style={{ padding: '6px 0' }}>
          <span className="user-chip"><Avatar user={b.user} />{b.user.fullName}<span className="muted"> · {dateTime(b.blockedAt)}</span></span>
          <button className="secondary small" onClick={async () => {
            try { await api.del(`/users/${b.user.id}/block`); toast.push('Đã bỏ chặn'); res.reload(); } catch (e) { toast.error(e); }
          }}>Bỏ chặn</button>
        </div>
      ))}
      <Pager page={res.data} onChange={setPage} />
    </div>
  );
}

function MyReports() {
  const [page, setPage] = useState(0);
  const res = useLoad(() => api.get('/reports/me', { page, size: 20 }), [page]);
  return (
    <div className="card">
      <h2>Báo cáo của tôi</h2>
      <div className="table-wrap">
        <table>
          <thead><tr><th>#</th><th>Đối tượng</th><th>Lý do</th><th>Trạng thái</th><th>Gửi lúc</th><th>Xử lý lúc</th></tr></thead>
          <tbody>
            {res.data?.items.map((r) => (
              <tr key={r.id}>
                <td>{r.id}</td>
                <td>{r.targetType} #{r.targetId}</td>
                <td>{REPORT_REASONS[r.reason]}</td>
                <td><span className={'tag' + (r.status !== 'PENDING' ? ' dark' : '')}>{r.status}</span></td>
                <td>{dateTime(r.createdAt)}</td>
                <td>{dateTime(r.handledAt)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {res.data?.items.length === 0 && <div className="empty">Chưa gửi báo cáo nào</div>}
      <Pager page={res.data} onChange={setPage} />
    </div>
  );
}

function Security() {
  const toast = useToast();
  const navigate = useNavigate();
  const { logout } = useAuth();
  const [form, setForm] = useState({ currentPassword: '', newPassword: '' });
  return (
    <div className="stack">
      <form className="card" onSubmit={async (e) => {
        e.preventDefault();
        try {
          const r = await api.put('/auth/change-password', { ...form, refreshToken: tokens.refresh });
          toast.push(r.message + ' — các phiên khác đã bị đăng xuất');
          setForm({ currentPassword: '', newPassword: '' });
        } catch (err) {
          toast.error(err);
        }
      }}>
        <h2>Đổi mật khẩu</h2>
        <Field label="Mật khẩu hiện tại"><input type="password" required value={form.currentPassword} onChange={(e) => setForm({ ...form, currentPassword: e.target.value })} /></Field>
        <Field label="Mật khẩu mới"><input type="password" required value={form.newPassword} onChange={(e) => setForm({ ...form, newPassword: e.target.value })} /></Field>
        <button>Đổi mật khẩu</button>
      </form>
      <div className="card">
        <h2>Phiên đăng nhập</h2>
        <p className="muted">Thu hồi mọi refresh token — mọi thiết bị phải đăng nhập lại.</p>
        <button className="danger" onClick={async () => { await logout(true); navigate('/login'); }}>Đăng xuất khỏi mọi thiết bị</button>
      </div>
    </div>
  );
}
