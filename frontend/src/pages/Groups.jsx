import { useState } from 'react';
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { api } from '../api/client.js';
import { Avatar, ErrorBox, Field, ImageUploader, LoadMore, Loading, Modal, Pager, ReportButton, useCursorList, useLoad } from '../components/common.jsx';
import { GroupAvatar, PostFeed } from '../components/FeedPost.jsx';
import { useAuth } from '../context/AuthContext.jsx';
import { useToast } from '../context/ToastContext.jsx';
import { Composer } from './Feed.jsx';
import { timeAgo } from '../utils.js';

const ROLE = { OWNER: 'Chủ nhóm', ADMIN: 'Quản trị viên', MEMBER: 'Thành viên' };

/**
 * Trang Nhóm kiểu Facebook Groups: cột trái có tìm kiếm, điều hướng và danh sách nhóm đã tham gia;
 * cột giữa là bài viết từ các nhóm đã tham gia (hoặc danh sách nhóm khi khám phá / tìm kiếm).
 */
export function Groups() {
  const { user } = useAuth();
  const [sp, setSp] = useSearchParams();
  const q = sp.get('q') || '';
  const view = q ? 'discover' : sp.get('view') || (user ? 'feed' : 'discover');
  const [search, setSearch] = useState(q);
  const [create, setCreate] = useState(false);
  const joined = useLoad(() => (user ? api.get('/groups', { joined: true, size: 50 }) : Promise.resolve(null)), [user?.id]);

  return (
    <div className="fb-home" style={{ gridTemplateColumns: '320px minmax(0, 640px)', justifyContent: 'center' }}>
      <aside className="fb-side groups-side">
        <h2 style={{ margin: '4px 8px 12px' }}>Nhóm</h2>
        <form onSubmit={(e) => { e.preventDefault(); setSp(search.trim() ? { q: search.trim() } : { view: 'discover' }); }}>
          <input className="fb-search" style={{ width: '100%' }} placeholder="🔍 Tìm kiếm nhóm" value={search}
            onChange={(e) => setSearch(e.target.value)} />
        </form>
        <div style={{ marginTop: 8 }}>
          {user && (
            <button className="item" style={sideBtn(view === 'feed')} onClick={() => { setSearch(''); setSp({ view: 'feed' }); }}>
              <span className="icon">▤</span>Bảng tin nhóm
            </button>
          )}
          <button className="item" style={sideBtn(view === 'discover')} onClick={() => { setSearch(''); setSp({ view: 'discover' }); }}>
            <span className="icon">🧭</span>Khám phá
          </button>
        </div>
        {user && <button className="full" style={{ margin: '8px 0' }} onClick={() => setCreate(true)}>＋ Tạo nhóm mới</button>}
        {user && (
          <>
            <hr />
            <h4>Nhóm bạn đã tham gia</h4>
            {joined.data?.items.length === 0 && <div className="muted" style={{ padding: '0 8px' }}>Bạn chưa tham gia nhóm nào.</div>}
            {joined.data?.items.map((g) => (
              <Link key={g.id} to={`/groups/${g.id}`} className="item">
                <GroupAvatar group={g} size={44} />
                <span style={{ minWidth: 0 }}>
                  <div style={{ fontWeight: 600, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{g.name}</div>
                  <div className="muted">{g.privacy === 'PRIVATE' ? '🔒 Riêng tư' : '🌐 Công khai'}{g.myRole !== 'MEMBER' && ` · ${ROLE[g.myRole]}`}</div>
                </span>
              </Link>
            ))}
          </>
        )}
      </aside>
      <section>
        {view === 'feed' ? <JoinedGroupsFeed hasGroups={!!joined.data?.items.length} /> : <DiscoverGroups q={q} />}
      </section>
      {create && <CreateGroup onClose={() => setCreate(false)} />}
    </div>
  );
}

/** Bài viết mới từ mọi nhóm đã tham gia — lướt vô hạn, ghi nhớ vị trí khi quay lại. */
function JoinedGroupsFeed({ hasGroups }) {
  const { user } = useAuth();
  const list = useCursorList((cursor) => api.get('/groups/feed', { cursor, size: 10 }), [user?.id], `groupsfeed:${user?.id}`);
  return (
    <>
      <div className="card" style={{ marginBottom: 16 }}>
        <strong>Hoạt động gần đây</strong>
        <div className="muted">Bài viết mới từ các nhóm bạn đã tham gia</div>
      </div>
      <ErrorBox error={list.error} />
      <PostFeed items={list.items} empty={list.loading ? 'Đang tải…'
        : hasGroups ? 'Các nhóm của bạn chưa có bài viết nào' : 'Tham gia nhóm để xem bài viết tại đây — chọn "Khám phá" bên trái.'} />
      <LoadMore list={list} />
    </>
  );
}

function DiscoverGroups({ q }) {
  const [page, setPage] = useState(0);
  const res = useLoad(() => api.get('/groups', { q, page, size: 20 }), [q, page]);
  return (
    <>
      <div className="card" style={{ marginBottom: 16 }}>
        <strong>{q ? `Kết quả cho "${q}"` : 'Khám phá nhóm'}</strong>
        {res.data && <div className="muted">{res.data.totalItems} nhóm</div>}
      </div>
      <ErrorBox error={res.error} />
      {res.data?.items.length === 0 && <div className="card empty">Không có nhóm nào</div>}
      {res.data?.items.map((g) => (
        <Link key={g.id} to={`/groups/${g.id}`} className="card row" style={{ marginBottom: 12, color: 'inherit', textDecoration: 'none' }}>
          <GroupAvatar group={g} size={72} />
          <div style={{ flex: 1 }}>
            <strong style={{ fontSize: 16 }}>{g.name}</strong>
            <div className="muted">{g.privacy === 'PRIVATE' ? '🔒 Nhóm riêng tư' : '🌐 Nhóm công khai'} · {g.memberCount} thành viên</div>
            {g.myRole && <span className="tag dark">{ROLE[g.myRole]}</span>}
          </div>
        </Link>
      ))}
      <Pager page={res.data} onChange={setPage} />
    </>
  );
}

const sideBtn = (active) => ({ width: '100%', border: 'none', justifyContent: 'flex-start', display: 'flex', gap: 10,
  background: active ? 'var(--c-200)' : 'transparent', color: 'var(--c-900)', padding: 8 });

function CreateGroup({ onClose }) {
  const toast = useToast();
  const navigate = useNavigate();
  const [form, setForm] = useState({ name: '', description: '', privacy: 'PUBLIC' });
  const [cover, setCover] = useState([]);
  return (
    <Modal title="Tạo nhóm" onClose={onClose}>
      <form onSubmit={async (e) => {
        e.preventDefault();
        try {
          const g = await api.post('/groups', { ...form, coverUrl: cover[0]?.url });
          navigate(`/groups/${g.id}`);
        } catch (err) { toast.error(err); }
      }}>
        <Field label="Tên nhóm"><input required maxLength={100} value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></Field>
        <Field label="Mô tả"><textarea maxLength={1000} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></Field>
        <Field label="Quyền riêng tư">
          <select value={form.privacy} onChange={(e) => setForm({ ...form, privacy: e.target.value })}>
            <option value="PUBLIC">🌐 Công khai — ai cũng xem bài, tự duyệt thành viên</option>
            <option value="PRIVATE">🔒 Riêng tư — chỉ thành viên xem bài, cần duyệt</option>
          </select>
        </Field>
        <Field label="Ảnh bìa"><ImageUploader purpose="GROUP" value={cover} onChange={setCover} max={1} /></Field>
        <button className="full">Tạo nhóm</button>
      </form>
    </Modal>
  );
}

/** GRP-17 + các thao tác trong nhóm. */
export function GroupDetail() {
  const { id } = useParams();
  const { user, isAdmin } = useAuth();
  const toast = useToast();
  const [tab, setTab] = useState('discussion');
  const g = useLoad(() => api.get(`/groups/${id}`), [id, user?.id]);

  if (g.loading && !g.data) return <Loading />;
  if (g.error) return <div className="fb-center"><ErrorBox error={g.error} /></div>;
  const group = g.data;
  const manager = group.myRole === 'OWNER' || group.myRole === 'ADMIN';
  const canSee = group.privacy === 'PUBLIC' || group.myRole || isAdmin;

  const act = async (fn, msg) => {
    try {
      const r = await fn();
      if (msg) toast.push(typeof msg === 'function' ? msg(r) : msg);
      g.reload();
    } catch (e) {
      toast.error(e);
    }
  };

  const tabs = [['discussion', 'Thảo luận'], ['members', 'Thành viên']];
  if (manager) tabs.push(['requests', 'Yêu cầu tham gia'], ['settings', 'Cài đặt']);

  return (
    <>
      <div className="cover-wrap">
        <div className="cover-inner">
          {group.coverUrl ? <img className="cover" src={group.coverUrl} alt="" /> : <div className="cover" />}
          <div className="cover-info group">
            <div className="text">
              <h1>{group.name}</h1>
              <div className="muted" style={{ fontSize: 15 }}>
                {group.privacy === 'PRIVATE' ? '🔒 Nhóm riêng tư' : '🌐 Nhóm công khai'} · {group.memberCount} thành viên
                {group.status === 'LOCKED' && ' · ⛔ Nhóm đang bị khóa'}
              </div>
            </div>
            <div className="row">
              {!user && <Link to="/login" className="btn">Đăng nhập để tham gia</Link>}
              {user && !group.myRole && !group.myRequestStatus && (
                <button onClick={() => act(() => api.post(`/groups/${id}/join`, {}),
                  (r) => (r.status === 'JOINED' ? 'Đã tham gia nhóm' : 'Đã gửi yêu cầu, chờ duyệt'))}>＋ Tham gia nhóm</button>
              )}
              {group.myRequestStatus === 'PENDING' && (
                <button className="secondary" onClick={() => act(() => api.del(`/groups/${id}/join-requests/me`), 'Đã hủy yêu cầu')}>
                  Hủy yêu cầu
                </button>
              )}
              {group.myRole && <span className="tag dark">{ROLE[group.myRole]}</span>}
              {group.myRole && group.myRole !== 'OWNER' && (
                <button className="secondary" onClick={() => confirm('Rời nhóm?') && act(() => api.del(`/groups/${id}/members/me`), 'Đã rời nhóm')}>
                  Rời nhóm
                </button>
              )}
              {user && !isAdmin && group.myRole !== 'OWNER' && <ReportButton targetType="GROUP" targetId={group.id} />}
            </div>
          </div>
          <div className="cover-tabs">
            {tabs.map(([k, v]) => <button key={k} className={tab === k ? 'active' : ''} onClick={() => setTab(k)}>{v}</button>)}
          </div>
        </div>
      </div>

      <div className="profile-body">
        <aside className="card">
          <h2>Giới thiệu</h2>
          {group.description ? <p style={{ whiteSpace: 'pre-wrap' }}>{group.description}</p> : <p className="muted">Chưa có mô tả</p>}
          <p>{group.privacy === 'PRIVATE' ? '🔒 Chỉ thành viên mới xem được bài viết' : '🌐 Ai cũng xem được bài viết'}</p>
          <p>{group.autoApprove ? '✓ Tự động duyệt thành viên mới' : '⏳ Quản trị viên duyệt thành viên mới'}</p>
          <p className="row">Chủ nhóm: <Link to={`/users/${group.owner.id}`} className="user-chip"><Avatar user={group.owner} />{group.owner.fullName}</Link></p>
          <p className="muted">Tạo {timeAgo(group.createdAt)}</p>
        </aside>
        <section>
          {tab === 'discussion' && (canSee ? (
            <>
              {group.myRole && group.status === 'ACTIVE' && <Composer groupId={group.id} />}
              <GroupPosts groupId={group.id} />
            </>
          ) : <div className="card empty">🔒 Đây là nhóm riêng tư. Tham gia để xem bài viết.</div>)}
          {tab === 'members' && (canSee ? <Members group={group} onChanged={g.reload} />
            : <div className="card empty">🔒 Chỉ thành viên xem được danh sách thành viên.</div>)}
          {tab === 'requests' && <Requests groupId={group.id} onChanged={g.reload} />}
          {tab === 'settings' && <Settings group={group} onChanged={g.reload} />}
        </section>
      </div>
    </>
  );
}

function GroupPosts({ groupId }) {
  const list = useCursorList((cursor) => api.get(`/groups/${groupId}/posts`, { cursor, size: 10 }), [groupId], `group:${groupId}`);
  return (
    <>
      <ErrorBox error={list.error} />
      <PostFeed items={list.items} empty={list.loading ? 'Đang tải…' : 'Nhóm chưa có bài viết'} />
      <LoadMore list={list} />
    </>
  );
}

function Members({ group, onChanged }) {
  const toast = useToast();
  const { user } = useAuth();
  const [q, setQ] = useState('');
  const [page, setPage] = useState(0);
  const res = useLoad(() => api.get(`/groups/${group.id}/members`, { q, page, size: 30 }), [group.id, q, page]);
  const manager = group.myRole === 'OWNER' || group.myRole === 'ADMIN';
  const act = async (fn, msg) => {
    try { await fn(); toast.push(msg); res.reload(); onChanged(); } catch (e) { toast.error(e); }
  };
  return (
    <div className="card">
      <h2>Thành viên · {group.memberCount}</h2>
      <input placeholder="Tìm thành viên…" value={q} onChange={(e) => { setQ(e.target.value); setPage(0); }} />
      {res.data?.items.map((m) => (
        <div key={m.user.id} className="row between" style={{ padding: '8px 0', borderBottom: '1px solid var(--c-100)' }}>
          <Link to={`/users/${m.user.id}`} className="user-chip">
            <Avatar user={m.user} />
            <span><strong>{m.user.fullName}</strong><div className="muted">{ROLE[m.role]} · tham gia {timeAgo(m.joinedAt)}</div></span>
          </Link>
          {manager && m.user.id !== user?.id && m.role !== 'OWNER' && (
            <div className="row">
              {m.role === 'MEMBER' && <button className="secondary small" onClick={() => act(() => api.patch(`/groups/${group.id}/members/${m.user.id}/role`, { role: 'ADMIN' }), 'Đã nâng làm quản trị viên')}>↑ Quản trị viên</button>}
              {m.role === 'ADMIN' && <button className="secondary small" onClick={() => act(() => api.patch(`/groups/${group.id}/members/${m.user.id}/role`, { role: 'MEMBER' }), 'Đã gỡ quản trị viên')}>↓ Thành viên</button>}
              <button className="secondary small" onClick={() => confirm('Xóa khỏi nhóm?') && act(() => api.del(`/groups/${group.id}/members/${m.user.id}`), 'Đã xóa thành viên')}>Xóa</button>
              <button className="danger small" onClick={() => {
                const reason = prompt('Lý do cấm (tùy chọn)');
                if (reason !== null) act(() => api.post(`/groups/${group.id}/bans`, { userId: m.user.id, reason: reason || null }), 'Đã cấm khỏi nhóm');
              }}>Cấm</button>
            </div>
          )}
        </div>
      ))}
      <Pager page={res.data} onChange={setPage} />
    </div>
  );
}

function Requests({ groupId, onChanged }) {
  const toast = useToast();
  const [status, setStatus] = useState('PENDING');
  const res = useLoad(() => api.get(`/groups/${groupId}/join-requests`, { status, size: 50 }), [groupId, status]);
  const review = async (rid, action) => {
    try { await api.post(`/groups/${groupId}/join-requests/${rid}/${action}`); toast.push(action === 'approve' ? 'Đã duyệt' : 'Đã từ chối'); res.reload(); onChanged(); } catch (e) { toast.error(e); }
  };
  return (
    <div className="card">
      <div className="row between">
        <h2 style={{ margin: 0 }}>Yêu cầu tham gia</h2>
        <select value={status} onChange={(e) => setStatus(e.target.value)} style={{ width: 'auto' }}>
          {['PENDING', 'APPROVED', 'REJECTED', 'CANCELLED'].map((s) => <option key={s}>{s}</option>)}
        </select>
      </div>
      {res.data?.items.length === 0 && <div className="empty">Không có yêu cầu</div>}
      {res.data?.items.map((r) => (
        <div key={r.id} className="row between" style={{ padding: '8px 0', borderBottom: '1px solid var(--c-100)' }}>
          <span className="user-chip"><Avatar user={r.user} /><span><strong>{r.user.fullName}</strong>
            <div className="muted">{r.message || '(không có lời nhắn)'} · {timeAgo(r.createdAt)}</div></span></span>
          {r.status === 'PENDING' && (
            <div className="row">
              <button className="small" onClick={() => review(r.id, 'approve')}>Duyệt</button>
              <button className="secondary small" onClick={() => review(r.id, 'reject')}>Từ chối</button>
            </div>
          )}
        </div>
      ))}
    </div>
  );
}

function Settings({ group, onChanged }) {
  const toast = useToast();
  const navigate = useNavigate();
  const [info, setInfo] = useState({ name: group.name, description: group.description || '' });
  const [cover, setCover] = useState([]);
  const [newOwner, setNewOwner] = useState('');
  const [unbanId, setUnbanId] = useState('');
  const isOwner = group.myRole === 'OWNER';
  const act = async (fn, msg) => {
    try { await fn(); toast.push(msg); onChanged(); } catch (e) { toast.error(e); }
  };
  return (
    <div className="stack">
      <form className="card" onSubmit={(e) => { e.preventDefault(); act(() => api.put(`/groups/${group.id}`, { ...info, coverUrl: cover[0]?.url || group.coverUrl }), 'Đã lưu thông tin nhóm'); }}>
        <h2>Thông tin nhóm</h2>
        <Field label="Tên nhóm"><input required maxLength={100} value={info.name} onChange={(e) => setInfo({ ...info, name: e.target.value })} /></Field>
        <Field label="Mô tả"><textarea maxLength={1000} value={info.description} onChange={(e) => setInfo({ ...info, description: e.target.value })} /></Field>
        <Field label="Đổi ảnh bìa"><ImageUploader purpose="GROUP" value={cover} onChange={setCover} max={1} /></Field>
        <button>Lưu</button>
      </form>
      <div className="card">
        <h2>Quyền riêng tư & duyệt thành viên</h2>
        <div className="row">
          <button className="secondary" onClick={() => {
            const toPublic = group.privacy === 'PRIVATE';
            if (toPublic && !confirm('Chuyển nhóm riêng tư thành công khai? Mọi người sẽ xem được bài viết.')) return;
            act(() => api.patch(`/groups/${group.id}/settings`, { privacy: toPublic ? 'PUBLIC' : 'PRIVATE', confirm: toPublic }), 'Đã đổi quyền riêng tư');
          }}>{group.privacy === 'PRIVATE' ? '→ Chuyển sang công khai' : '→ Chuyển sang riêng tư'}</button>
          <button className="secondary" onClick={() => act(() => api.patch(`/groups/${group.id}/settings`, { autoApprove: !group.autoApprove }), 'Đã đổi cách duyệt')}>
            {group.autoApprove ? 'Tắt tự động duyệt' : 'Bật tự động duyệt'}
          </button>
        </div>
      </div>
      <div className="card">
        <h2>Bỏ cấm thành viên</h2>
        <div className="row">
          <input placeholder="ID người dùng" value={unbanId} onChange={(e) => setUnbanId(e.target.value)} style={{ width: 160 }} />
          <button className="secondary" onClick={() => act(() => api.del(`/groups/${group.id}/bans/${unbanId}`), 'Đã bỏ cấm')}>Bỏ cấm</button>
        </div>
      </div>
      {isOwner && (
        <div className="card">
          <h2>Chủ nhóm</h2>
          <p className="muted">Chỉ chuyển được cho một quản trị viên của nhóm. Bạn sẽ trở thành quản trị viên.</p>
          <div className="row">
            <input placeholder="ID quản trị viên" value={newOwner} onChange={(e) => setNewOwner(e.target.value)} style={{ width: 160 }} />
            <button className="secondary" onClick={() => act(() => api.post(`/groups/${group.id}/transfer-ownership`, { newOwnerId: Number(newOwner) }), 'Đã chuyển quyền sở hữu')}>Chuyển quyền</button>
          </div>
          <hr />
          <button className="danger" onClick={() => confirm('Giải tán nhóm? Không thể hoàn tác.') && act(async () => {
            await api.del(`/groups/${group.id}`);
            navigate('/groups');
          }, 'Đã giải tán nhóm')}>Giải tán nhóm</button>
        </div>
      )}
    </div>
  );
}
