import { useState } from 'react';
import { Link, Navigate, useNavigate, useSearchParams } from 'react-router-dom';
import { api, tokens } from '../api/client.js';
import { MISMATCH_ERROR, fieldErrors, isStrongPassword, passwordRules } from '../components/auth/password.js';
import { Avatar, ErrorBox, Pager, useLoad } from '../components/common.jsx';
import { NavPageLayout } from '../components/layout/PageLayouts.jsx';
import SettingsNav from '../components/layout/SettingsNav.jsx';
import BlockedList from '../components/profile/BlockedList.jsx';
import ProfileForm from '../components/profile/ProfileForm.jsx';
import Button from '../components/ui/Button.jsx';
import Card from '../components/ui/Card.jsx';
import KeyValueList from '../components/ui/KeyValueList.jsx';
import PasswordRules from '../components/ui/PasswordRules.jsx';
import StatusBadge from '../components/ui/StatusBadge.jsx';
import TextField from '../components/ui/TextField.jsx';
import { PostFeed } from '../components/FeedPost.jsx';
import { useAuth } from '../context/AuthContext.jsx';
import { useToast } from '../context/ToastContext.jsx';
import { POST_STATUS, REPORT_REASONS, dateOnly, dateTime } from '../utils.js';
import './Settings.css';

/** Link cũ /me?tab=... → trang riêng dùng thanh điều hướng chung. */
const MOVED = { posts: '/my-posts', saved: '/saved', friends: '/friends', reports: '/my-reports' };
const TABS = ['profile', 'security', 'blocks'];

export default function Me() {
  const [sp] = useSearchParams();
  const requested = sp.get('tab');
  if (MOVED[requested]) return <Navigate to={MOVED[requested]} replace />;
  const tab = TABS.includes(requested) ? requested : 'profile';
  return (
    <NavPageLayout className="ui-settings" nav={<SettingsNav tab={tab} />}>
      {tab === 'profile' && <ProfileTab />}
      {tab === 'security' && <Security />}
      {tab === 'blocks' && <BlockedList title />}
    </NavPageLayout>
  );
}

function ProfileTab() {
  const { user } = useAuth();
  return (
    <Card variant="panel">
      <div className="ui-settings__head ui-settings__lead">
        <h2 className="ui-panel-title">Chỉnh sửa hồ sơ</h2>
        <Link to={`/users/${user.id}`} className="ui-settings__link">Xem trang cá nhân</Link>
      </div>
      <p className="ui-note ui-settings__lead">
        ★ {Number(user.ratingAvg).toFixed(1)} · {user.ratingCount} đánh giá
      </p>
      <ProfileForm />
    </Card>
  );
}

export function MyPosts() {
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

export function Saved() {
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

export function Friends() {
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

export function MyReports() {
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

const EMPTY_PASSWORDS = { currentPassword: '', newPassword: '', confirm: '' };

function Security() {
  const toast = useToast();
  const navigate = useNavigate();
  const { user, logout } = useAuth();
  const [form, setForm] = useState(EMPTY_PASSWORDS);
  const [errors, setErrors] = useState({});
  const [busy, setBusy] = useState(false);
  const set = (key) => (e) => {
    setForm((f) => ({ ...f, [key]: e.target.value }));
    setErrors((old) => ({ ...old, [key]: undefined }));
  };
  const weak = !isStrongPassword(form.newPassword);
  const mismatch = form.confirm !== form.newPassword;
  const valid = form.currentPassword && !weak && !mismatch;

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      const { currentPassword, newPassword } = form;
      const r = await api.put('/auth/change-password', { currentPassword, newPassword, refreshToken: tokens.refresh });
      toast.push(r.message + ' — các phiên khác đã bị đăng xuất');
      setForm(EMPTY_PASSWORDS);
      setErrors({});
    } catch (err) {
      if (err.code === 'WRONG_CURRENT_PASSWORD') setErrors({ currentPassword: 'Mật khẩu hiện tại không đúng.' });
      else if (err.code === 'SAME_AS_OLD_PASSWORD') setErrors({ newPassword: 'Mật khẩu mới phải khác mật khẩu hiện tại.' });
      else if (err.code === 'VALIDATION_ERROR' && err.details.length) setErrors(fieldErrors(err));
      else toast.error(err);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="ui-stack">
      <Card variant="panel">
        <div className="ui-settings__head">
          <h2 className="ui-panel-title">Thông tin tài khoản</h2>
          <StatusBadge tone={user.status === 'ACTIVE' ? 'success' : 'warning'}>{user.status}</StatusBadge>
        </div>
        <KeyValueList
          className="ui-settings__info"
          items={[
            { label: 'Email', value: user.email },
            { label: 'Vai trò', value: <StatusBadge>{user.role}</StatusBadge> },
            { label: 'Ngày tham gia', value: dateOnly(user.createdAt) },
          ]}
        />
      </Card>

      <Card variant="panel" as="form" onSubmit={submit}>
        <h2 className="ui-panel-title">Đổi mật khẩu</h2>
        <p className="ui-note ui-settings__lead">
          Mật khẩu mới phải khác mật khẩu cũ. Sau khi đổi, các phiên đăng nhập khác sẽ bị đăng xuất.
        </p>
        <TextField
          label="Mật khẩu hiện tại" icon="lock" type="password" required autoComplete="current-password"
          value={form.currentPassword} onChange={set('currentPassword')} error={errors.currentPassword}
        />
        <div className="ui-settings__pair">
          <TextField
            label="Mật khẩu mới" icon="lock" type="password" required maxLength={72} autoComplete="new-password"
            value={form.newPassword} onChange={set('newPassword')} error={errors.newPassword}
          />
          <TextField
            label="Nhập lại mật khẩu mới" icon="lock" type="password" required maxLength={72} autoComplete="new-password"
            value={form.confirm} onChange={set('confirm')}
            error={form.confirm && mismatch && form.confirm.length >= form.newPassword.length ? MISMATCH_ERROR : undefined}
          />
        </div>
        {form.newPassword && weak && (
          <PasswordRules rules={passwordRules(form.newPassword)} className="ui-settings__info ui-settings__lead" />
        )}
        <div className="ui-settings__actions">
          <Button type="submit" disabled={busy || !valid}>Cập nhật mật khẩu</Button>
          <Button variant="secondary" onClick={() => { setForm(EMPTY_PASSWORDS); setErrors({}); }}>Hủy</Button>
        </div>
      </Card>

      <Card variant="panel">
        <div className="ui-settings__head">
          <h2 className="ui-panel-title">Phiên đăng nhập</h2>
          <Button
            variant="danger" size="sm" icon="log-out"
            onClick={async () => { await logout(true); navigate('/login'); }}
          >
            Đăng xuất mọi thiết bị
          </Button>
        </div>
        {/* TODO(backend): no API lists the sessions of each device (FEATURES.sessions). */}
        <p className="ui-note ui-settings__info">Thu hồi mọi phiên — mọi thiết bị phải đăng nhập lại.</p>
      </Card>
    </div>
  );
}
