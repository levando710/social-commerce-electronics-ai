import { useState } from 'react';
import { Link, NavLink, Route, Routes } from 'react-router-dom';
import { api } from '../api/client.js';
import { Avatar, ErrorBox, Field, ImageUploader, Modal, Pager, useLoad } from '../components/common.jsx';
import { PostLink } from '../components/FeedPost.jsx';
import { useToast } from '../context/ToastContext.jsx';
import { REPORT_REASONS, dateTime, money } from '../utils.js';

const ACTIONS = {
  POST: ['NONE', 'HIDE_POST', 'LOCK_USER'],
  COMMENT: ['NONE', 'DELETE_COMMENT', 'LOCK_USER'],
  USER: ['NONE', 'LOCK_USER'],
  GROUP: ['NONE', 'LOCK_GROUP'],
  MESSAGE: ['NONE', 'DELETE_MESSAGE', 'LOCK_USER'],
};

/** Trang quản trị (ADM-01..07, 12, 13, khóa nhóm). */
export default function Admin() {
  return (
    <div className="fb-home" style={{ gridTemplateColumns: '240px minmax(0, 1fr)', maxWidth: 1240, margin: '0 auto' }}>
      <aside className="fb-side" style={{ display: 'block' }}>
        <h4>Quản trị</h4>
        {[['', 'Thống kê', '📊'], ['reports', 'Báo cáo vi phạm', '⚑'], ['users', 'Người dùng', '👤'], ['groups', 'Khóa nhóm', '👥'],
          ['catalog', 'Danh mục', '🗂'], ['audit', 'Nhật ký thao tác', '📜']].map(([p, label, ico]) => (
          <NavLink key={p} to={`/admin/${p}`} end className="item"
            style={({ isActive }) => ({ background: isActive ? 'var(--c-200)' : undefined })}>
            <span className="icon">{ico}</span>{label}
          </NavLink>
        ))}
      </aside>
      <section>
        <Routes>
          <Route index element={<Stats />} />
          <Route path="reports" element={<Reports />} />
          <Route path="users" element={<Users />} />
          <Route path="groups" element={<GroupLock />} />
          <Route path="catalog" element={<Catalog />} />
          <Route path="audit" element={<Audit />} />
        </Routes>
      </section>
    </div>
  );
}

function Stats() {
  const [groupBy, setGroupBy] = useState('day');
  const [range, setRange] = useState({ from: '', to: '' });
  const res = useLoad(() => api.get('/admin/stats', { ...range, groupBy }), [groupBy, range.from, range.to]);
  const s = res.data;
  const max = Math.max(1, ...(s?.series || []).map((p) => Math.max(p.newUsers, p.newPosts)));
  return (
    <div className="stack">
      <ErrorBox error={res.error} />
      {s && (
        <div className="field-row">
          {[['Người dùng', s.totals.users], ['Bài đăng', s.totals.posts], ['Nhóm', s.totals.groups], ['Báo cáo chờ xử lý', s.totals.pendingReports]].map(([k, v]) => (
            <div key={k} className="card"><div className="muted">{k}</div><div style={{ fontSize: 28, fontWeight: 800 }}>{v.toLocaleString('vi-VN')}</div></div>
          ))}
        </div>
      )}
      <div className="card">
        <div className="row">
          <h2 style={{ margin: 0 }}>Người dùng & bài đăng mới</h2>
          <span className="spacer" />
          <input type="date" value={range.from} onChange={(e) => setRange({ ...range, from: e.target.value })} style={{ width: 'auto' }} />
          <input type="date" value={range.to} onChange={(e) => setRange({ ...range, to: e.target.value })} style={{ width: 'auto' }} />
          <select value={groupBy} onChange={(e) => setGroupBy(e.target.value)} style={{ width: 'auto' }}>
            <option value="day">Theo ngày</option><option value="week">Theo tuần</option><option value="month">Theo tháng</option>
          </select>
        </div>
        <div className="muted" style={{ margin: '8px 0' }}>■ đậm: người dùng mới · ■ nhạt: bài đăng mới</div>
        <div style={{ display: 'flex', alignItems: 'flex-end', gap: 3, height: 180, overflowX: 'auto' }}>
          {s?.series.map((p) => (
            <div key={p.date} title={`${p.date}: ${p.newUsers} user, ${p.newPosts} bài`} style={{ display: 'flex', alignItems: 'flex-end', gap: 1, minWidth: 14 }}>
              <div style={{ width: 6, height: `${(p.newUsers / max) * 170}px`, background: 'var(--c-900)' }} />
              <div style={{ width: 6, height: `${(p.newPosts / max) * 170}px`, background: 'var(--c-400)' }} />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function Reports() {
  const [filter, setFilter] = useState({ status: 'PENDING', targetType: '', reason: '' });
  const [page, setPage] = useState(0);
  const [openId, setOpenId] = useState(null);
  const res = useLoad(() => api.get('/admin/reports', { ...filter, page, size: 20 }), [filter.status, filter.targetType, filter.reason, page]);
  return (
    <div className="card">
      <div className="row">
        <h2 style={{ margin: 0 }}>Báo cáo vi phạm</h2>
        <span className="spacer" />
        <select style={{ width: 'auto' }} value={filter.status} onChange={(e) => { setFilter({ ...filter, status: e.target.value }); setPage(0); }}>
          {['PENDING', 'RESOLVED', 'REJECTED'].map((s) => <option key={s}>{s}</option>)}
        </select>
        <select style={{ width: 'auto' }} value={filter.targetType} onChange={(e) => { setFilter({ ...filter, targetType: e.target.value }); setPage(0); }}>
          <option value="">Mọi đối tượng</option>
          {Object.keys(ACTIONS).map((s) => <option key={s}>{s}</option>)}
        </select>
        <select style={{ width: 'auto' }} value={filter.reason} onChange={(e) => { setFilter({ ...filter, reason: e.target.value }); setPage(0); }}>
          <option value="">Mọi lý do</option>
          {Object.entries(REPORT_REASONS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </select>
      </div>
      <div className="table-wrap" style={{ marginTop: 12 }}>
        <table>
          <thead><tr><th>#</th><th>Người báo cáo</th><th>Đối tượng</th><th>Lý do</th><th>Ảnh</th><th>Lúc</th><th /></tr></thead>
          <tbody>
            {res.data?.items.map((r) => (
              <tr key={r.id}>
                <td>{r.id}</td>
                <td>{r.reporter.fullName}</td>
                <td>{r.targetType} #{r.targetId}</td>
                <td>{REPORT_REASONS[r.reason]}</td>
                <td>{r.imageCount}</td>
                <td>{dateTime(r.createdAt)}</td>
                <td><button className="small" onClick={() => setOpenId(r.id)}>Xem</button></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {res.data?.items.length === 0 && <div className="empty">Không có báo cáo</div>}
      <Pager page={res.data} onChange={setPage} />
      {openId && <ReportDetail id={openId} onClose={() => { setOpenId(null); res.reload(); }} />}
    </div>
  );
}

function ReportDetail({ id, onClose }) {
  const toast = useToast();
  const res = useLoad(() => api.get(`/admin/reports/${id}`), [id]);
  const [action, setAction] = useState('NONE');
  const [note, setNote] = useState('');
  const [lockedUntil, setLockedUntil] = useState('');
  const r = res.data;
  const handle = async (kind) => {
    try {
      if (kind === 'reject') await api.post(`/admin/reports/${id}/reject`, { note: note || null });
      else await api.post(`/admin/reports/${id}/resolve`, { action, note: note || null, lockedUntil: lockedUntil ? new Date(lockedUntil).toISOString() : null });
      toast.push('Đã xử lý báo cáo (các báo cáo trùng cũng được đóng)');
      onClose();
    } catch (e) {
      toast.error(e);
    }
  };
  return (
    <Modal title={`Báo cáo #${id}`} onClose={onClose}>
      <ErrorBox error={res.error} />
      {r && (
        <div className="stack">
          <dl className="kv">
            <dt>Người báo cáo</dt><dd>{r.reporter.fullName}</dd>
            <dt>Lý do</dt><dd>{REPORT_REASONS[r.reason]}</dd>
            <dt>Mô tả</dt><dd>{r.description || '—'}</dd>
            <dt>Trạng thái</dt><dd>{r.status}{r.actionTaken && ` · ${r.actionTaken}`}</dd>
            <dt>Báo cáo khác</dt><dd>{r.otherReportsOnTarget}</dd>
            {r.handledBy && <><dt>Xử lý bởi</dt><dd>{r.handledBy.fullName} · {r.handledNote}</dd></>}
          </dl>
          {r.imageUrls.length > 0 && <div className="row">{r.imageUrls.map((u) => <a key={u} href={u} target="_blank" rel="noreferrer"><img src={u} alt="" style={{ width: 100, borderRadius: 4 }} /></a>)}</div>}
          <div className="card flat">
            <strong>Đối tượng: {r.targetType}</strong>
            <TargetSummary type={r.targetType} t={r.target} />
          </div>
          {r.status === 'PENDING' && (
            <>
              <Field label="Hành động">
                <select value={action} onChange={(e) => setAction(e.target.value)}>
                  {ACTIONS[r.targetType].map((a) => <option key={a}>{a}</option>)}
                </select>
              </Field>
              {action === 'LOCK_USER' && (
                <Field label="Khóa đến (để trống = vô thời hạn)">
                  <input type="datetime-local" value={lockedUntil} onChange={(e) => setLockedUntil(e.target.value)} />
                </Field>
              )}
              <Field label="Ghi chú nội bộ"><textarea maxLength={500} value={note} onChange={(e) => setNote(e.target.value)} /></Field>
              <div className="row">
                <button onClick={() => handle('resolve')}>Xử lý</button>
                <button className="secondary" onClick={() => handle('reject')}>Bác bỏ</button>
              </div>
            </>
          )}
        </div>
      )}
    </Modal>
  );
}

function TargetSummary({ type, t }) {
  if (!t) return null;
  switch (type) {
    case 'POST':
      return <div><PostLink id={t.id}>{t.title}</PostLink> · {money(t.price)} · {t.status}{t.deleted && ' · đã xóa'}<div className="muted">Tác giả: {t.author?.fullName}</div></div>;
    case 'COMMENT':
      return <div>"{t.content}"{t.deleted && ' · đã xóa'}<div className="muted">Tác giả: {t.author?.fullName} · <PostLink id={t.postId}>bài #{t.postId}</PostLink></div></div>;
    case 'USER':
      return <div><Link to={`/users/${t.id}`}>{t.fullName}</Link> · {t.email} · {t.status}</div>;
    case 'GROUP':
      return <div><Link to={`/groups/${t.id}`}>{t.name}</Link> · {t.privacy} · {t.status}{t.deleted && ' · đã giải tán'}<div className="muted">Chủ nhóm: {t.owner?.fullName}</div></div>;
    case 'MESSAGE':
      return (
        <div>
          <div className="muted">Người gửi: {t.sender?.fullName}{t.removed && ' · đã gỡ'} — chỉ hiển thị ±5 tin quanh tin bị báo cáo</div>
          {(t.context || []).slice(0, 5).map((m) => <div key={m.id} className="small muted">#{m.senderId}: {m.content || m.type}</div>)}
          <div className="small" style={{ fontWeight: 700, borderLeft: '3px solid #111', paddingLeft: 6 }}>#{t.sender?.id}: {t.content || t.type}</div>
          {(t.context || []).slice(5).map((m) => <div key={m.id} className="small muted">#{m.senderId}: {m.content || m.type}</div>)}
        </div>
      );
    default:
      return null;
  }
}

function Users() {
  const toast = useToast();
  const [f, setF] = useState({ q: '', status: '', role: '' });
  const [page, setPage] = useState(0);
  const [detail, setDetail] = useState(null);
  const res = useLoad(() => api.get('/admin/users', { ...f, page, size: 20 }), [f.q, f.status, f.role, page]);
  const lock = async (u, locked) => {
    let body = { locked };
    if (locked) {
      const reason = prompt(`Lý do khóa ${u.fullName}?`);
      if (!reason) return;
      const days = prompt('Khóa bao nhiêu ngày? (để trống = vô thời hạn)');
      body = { locked, reason, lockedUntil: days ? new Date(Date.now() + Number(days) * 86400000).toISOString() : null };
    }
    try { await api.patch(`/admin/users/${u.id}/lock`, body); toast.push(locked ? 'Đã khóa tài khoản' : 'Đã mở khóa'); res.reload(); } catch (e) { toast.error(e); }
  };
  return (
    <div className="card">
      <div className="row">
        <h2 style={{ margin: 0 }}>Người dùng</h2>
        <span className="spacer" />
        <input placeholder="Email hoặc tên" value={f.q} onChange={(e) => { setF({ ...f, q: e.target.value }); setPage(0); }} style={{ width: 200 }} />
        <select style={{ width: 'auto' }} value={f.status} onChange={(e) => { setF({ ...f, status: e.target.value }); setPage(0); }}>
          <option value="">Mọi trạng thái</option>{['ACTIVE', 'PENDING_VERIFY', 'LOCKED'].map((s) => <option key={s}>{s}</option>)}
        </select>
        <select style={{ width: 'auto' }} value={f.role} onChange={(e) => { setF({ ...f, role: e.target.value }); setPage(0); }}>
          <option value="">Mọi vai trò</option><option>MEMBER</option><option>ADMIN</option>
        </select>
      </div>
      <div className="table-wrap" style={{ marginTop: 12 }}>
        <table>
          <thead><tr><th>#</th><th>Họ tên</th><th>Email</th><th>Vai trò</th><th>Trạng thái</th><th>Bài</th><th>Bị báo cáo</th><th /></tr></thead>
          <tbody>
            {res.data?.items.map((u) => (
              <tr key={u.id}>
                <td>{u.id}</td>
                <td><button className="ghost small" onClick={() => setDetail(u.id)}>{u.fullName}</button></td>
                <td>{u.email}</td><td>{u.role}</td>
                <td><span className={'tag' + (u.status === 'LOCKED' ? ' dark' : '')}>{u.status}</span></td>
                <td>{u.postCount}</td><td>{u.reportCount}</td>
                <td>{u.role !== 'ADMIN' && (u.status === 'LOCKED'
                  ? <button className="secondary small" onClick={() => lock(u, false)}>Mở khóa</button>
                  : <button className="danger small" onClick={() => lock(u, true)}>Khóa</button>)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <Pager page={res.data} onChange={setPage} />
      {detail && <UserDetail id={detail} onClose={() => setDetail(null)} />}
    </div>
  );
}

function UserDetail({ id, onClose }) {
  const res = useLoad(() => api.get(`/admin/users/${id}`), [id]);
  const u = res.data;
  return (
    <Modal title="Chi tiết người dùng" onClose={onClose}>
      <ErrorBox error={res.error} />
      {u && (
        <div className="stack">
          <div className="row"><Avatar user={u} /><strong>{u.fullName}</strong><span className="muted">{u.email}</span></div>
          <dl className="kv">
            <dt>Trạng thái</dt><dd>{u.status}{u.lockedReason && ` · ${u.lockedReason}`}{u.lockedUntil && ` · đến ${dateTime(u.lockedUntil)}`}</dd>
            <dt>Bài đăng</dt><dd>{u.stats.postCount}</dd>
            <dt>Báo cáo nhận</dt><dd>{u.stats.reportsReceived}</dd>
            <dt>Báo cáo gửi</dt><dd>{u.stats.reportsSent}</dd>
            <dt>Đánh giá</dt><dd>{Number(u.ratingAvg).toFixed(1)} ({u.ratingCount})</dd>
            <dt>Tạo lúc</dt><dd>{dateTime(u.createdAt)}</dd>
          </dl>
          <strong>Lịch sử khóa</strong>
          {u.lockHistory.length === 0 && <div className="muted">Chưa từng bị khóa</div>}
          {u.lockHistory.map((h, i) => (
            <div key={i} className="small">{dateTime(h.createdAt)} · <strong>{h.action}</strong> · {h.source}{h.reason && ` · ${h.reason}`}{h.performedBy && ` · bởi ${h.performedBy.fullName}`}</div>
          ))}
        </div>
      )}
    </Modal>
  );
}

function GroupLock() {
  const toast = useToast();
  const [q, setQ] = useState('');
  const res = useLoad(() => api.get('/groups', { q, size: 30 }), [q]);
  const lock = async (g, locked) => {
    const note = locked ? prompt('Ghi chú (tùy chọn)') : null;
    try { await api.patch(`/admin/groups/${g.id}/lock`, { locked, note }); toast.push(locked ? 'Đã khóa nhóm' : 'Đã mở khóa nhóm'); res.reload(); } catch (e) { toast.error(e); }
  };
  return (
    <div className="card">
      <div className="row"><h2 style={{ margin: 0 }}>Khóa / mở khóa nhóm</h2><span className="spacer" />
        <input placeholder="Tìm nhóm" value={q} onChange={(e) => setQ(e.target.value)} style={{ width: 220 }} /></div>
      <p className="muted">Admin thấy cả nhóm đang bị khóa trong danh sách.</p>
      {res.data?.items.map((g) => (
        <div key={g.id} className="row between" style={{ padding: '6px 0', borderBottom: '1px solid var(--c-100)' }}>
          <Link to={`/groups/${g.id}`}>{g.name}</Link>
          <div className="row">
            <button className="danger small" onClick={() => lock(g, true)}>Khóa</button>
            <button className="secondary small" onClick={() => lock(g, false)}>Mở khóa</button>
          </div>
        </div>
      ))}
    </div>
  );
}

function Catalog() {
  const toast = useToast();
  const [kind, setKind] = useState('categories');
  const [page, setPage] = useState(0);
  const [form, setForm] = useState({});
  const [logo, setLogo] = useState([]);
  const res = useLoad(() => (kind === 'categories' ? api.get('/admin/categories') : api.get(`/admin/${kind}`, { page, size: 50 })), [kind, page]);
  const cats = useLoad(() => api.get('/admin/categories'), []);
  const brands = useLoad(() => api.get('/admin/brands', { size: 50 }), []);
  const rows = kind === 'categories' ? res.data : res.data?.items;
  const act = async (fn, msg) => {
    try { await fn(); toast.push(msg); res.reload(); cats.reload(); brands.reload(); } catch (e) { toast.error(e); }
  };
  const create = (e) => {
    e.preventDefault();
    const body = kind === 'categories' ? { name: form.name, slug: form.slug || null, parentId: form.parentId ? Number(form.parentId) : null }
      : kind === 'brands' ? { name: form.name, logoUrl: logo[0]?.url || null }
        : { name: form.name, brandId: Number(form.brandId), categoryId: Number(form.categoryId), releaseYear: form.releaseYear ? Number(form.releaseYear) : null };
    act(async () => { await api.post(`/admin/${kind}`, body); setForm({}); setLogo([]); }, 'Đã tạo');
  };
  return (
    <div className="stack">
      <div className="tabs">
        {[['categories', 'Danh mục'], ['brands', 'Thương hiệu'], ['models', 'Model']].map(([k, v]) => (
          <button key={k} className={kind === k ? 'active' : ''} onClick={() => { setKind(k); setPage(0); setForm({}); }}>{v}</button>
        ))}
      </div>
      <form className="card" onSubmit={create}>
        <h2>Thêm mới</h2>
        <div className="field-row">
          <Field label="Tên"><input required value={form.name || ''} onChange={(e) => setForm({ ...form, name: e.target.value })} /></Field>
          {kind === 'categories' && (
            <>
              <Field label="Slug (tự sinh nếu trống)"><input value={form.slug || ''} onChange={(e) => setForm({ ...form, slug: e.target.value })} /></Field>
              <Field label="Danh mục cha">
                <select value={form.parentId || ''} onChange={(e) => setForm({ ...form, parentId: e.target.value })}>
                  <option value="">— Gốc —</option>
                  {(cats.data || []).filter((c) => !c.parentId).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                </select>
              </Field>
            </>
          )}
          {kind === 'models' && (
            <>
              <Field label="Thương hiệu">
                <select required value={form.brandId || ''} onChange={(e) => setForm({ ...form, brandId: e.target.value })}>
                  <option value="">—</option>{(brands.data?.items || []).map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}
                </select>
              </Field>
              <Field label="Danh mục">
                <select required value={form.categoryId || ''} onChange={(e) => setForm({ ...form, categoryId: e.target.value })}>
                  <option value="">—</option>{(cats.data || []).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                </select>
              </Field>
              <Field label="Năm ra mắt"><input type="number" value={form.releaseYear || ''} onChange={(e) => setForm({ ...form, releaseYear: e.target.value })} /></Field>
            </>
          )}
        </div>
        {kind === 'brands' && <Field label="Logo (upload purpose BRAND)"><ImageUploader purpose="BRAND" value={logo} onChange={setLogo} max={1} /></Field>}
        <button>Thêm</button>
      </form>
      <div className="card">
        <ErrorBox error={res.error} />
        <div className="table-wrap">
          <table>
            <thead><tr><th>#</th><th>Tên</th><th>Chi tiết</th><th>Hiển thị</th><th /></tr></thead>
            <tbody>
              {(rows || []).map((r) => (
                <tr key={r.id}>
                  <td>{r.id}</td>
                  <td>{r.logoUrl && <img src={r.logoUrl} alt="" style={{ width: 24, display: 'inline', marginRight: 6 }} />}{r.name}</td>
                  <td className="muted">{kind === 'categories' ? `${r.slug}${r.parentId ? ` · cha #${r.parentId}` : ''}`
                    : kind === 'models' ? `brand #${r.brandId} · danh mục #${r.categoryId}${r.releaseYear ? ` · ${r.releaseYear}` : ''}` : ''}</td>
                  <td><span className={'tag' + (r.isActive ? '' : ' dark')}>{r.isActive ? 'Hiện' : 'Ẩn'}</span></td>
                  <td className="row">
                    <button className="secondary small" onClick={() => act(() => api.patch(`/admin/${kind}/${r.id}`, { isActive: !r.isActive }), 'Đã cập nhật')}>
                      {r.isActive ? 'Ẩn' : 'Hiện'}
                    </button>
                    <button className="danger small" onClick={() => confirm('Xóa?') && act(() => api.del(`/admin/${kind}/${r.id}`), 'Đã xóa')}>Xóa</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {kind !== 'categories' && <Pager page={res.data} onChange={setPage} />}
      </div>
    </div>
  );
}

function Audit() {
  const [f, setF] = useState({ action: '', targetType: '', from: '', to: '' });
  const [page, setPage] = useState(0);
  const res = useLoad(() => api.get('/admin/audit-logs', { ...f, page, size: 20 }), [f.action, f.targetType, f.from, f.to, page]);
  return (
    <div className="card">
      <div className="row">
        <h2 style={{ margin: 0 }}>Nhật ký thao tác Admin</h2>
        <span className="spacer" />
        <input placeholder="action, vd USER_LOCKED" value={f.action} onChange={(e) => { setF({ ...f, action: e.target.value.toUpperCase() }); setPage(0); }} style={{ width: 200 }} />
        <select style={{ width: 'auto' }} value={f.targetType} onChange={(e) => { setF({ ...f, targetType: e.target.value }); setPage(0); }}>
          <option value="">Mọi đối tượng</option>
          {['USER', 'POST', 'COMMENT', 'GROUP', 'REPORT', 'MESSAGE', 'CATEGORY', 'BRAND', 'MODEL'].map((t) => <option key={t}>{t}</option>)}
        </select>
        <input type="date" value={f.from} onChange={(e) => setF({ ...f, from: e.target.value })} style={{ width: 'auto' }} />
        <input type="date" value={f.to} onChange={(e) => setF({ ...f, to: e.target.value })} style={{ width: 'auto' }} />
      </div>
      <div className="table-wrap" style={{ marginTop: 12 }}>
        <table>
          <thead><tr><th>Lúc</th><th>Admin</th><th>Hành động</th><th>Đối tượng</th><th>Trước</th><th>Sau</th><th>Ghi chú</th></tr></thead>
          <tbody>
            {res.data?.items.map((l) => (
              <tr key={l.id}>
                <td className="small">{dateTime(l.createdAt)}</td>
                <td>{l.admin.fullName}</td>
                <td className="mono">{l.action}</td>
                <td>{l.targetType} #{l.targetId}</td>
                <td><pre className="json">{l.beforeData ? JSON.stringify(l.beforeData, null, 1) : ''}</pre></td>
                <td><pre className="json">{l.afterData ? JSON.stringify(l.afterData, null, 1) : ''}</pre></td>
                <td className="small">{l.note}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <Pager page={res.data} onChange={setPage} />
    </div>
  );
}
