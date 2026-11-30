import { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { api } from '../../api/client.js';
import { useToast } from '../../context/ToastContext.jsx';
import { dateOnly, dateTime } from '../../utils.js';
import { ErrorBox, Loading, Pager, useLoad } from '../common.jsx';
import Avatar from '../ui/Avatar.jsx';
import Button from '../ui/Button.jsx';
import Chip from '../ui/Chip.jsx';
import DataTable from '../ui/DataTable.jsx';
import KeyValueList from '../ui/KeyValueList.jsx';
import Modal from '../ui/Modal.jsx';
import SearchInput from '../ui/SearchInput.jsx';
import Select from '../ui/Select.jsx';
import StatusBadge from '../ui/StatusBadge.jsx';
import AdminHeading from './AdminHeading.jsx';
import LockUserModal from './LockUserModal.jsx';
import { USER_STATUS_TONE } from './adminText.js';
import { useDebounced } from '../../hooks/useDebounced.js';

const STATUSES = [['', 'Tất cả'], ['ACTIVE', 'ACTIVE'], ['LOCKED', 'LOCKED'], ['PENDING_VERIFY', 'PENDING_VERIFY']];

/** ADM-01..03 — users (flow 09, screen 3). */
export default function AdminUsers() {
  const toast = useToast();
  // The header search opens this page with ?q=.
  const [sp] = useSearchParams();
  const query = sp.get('q') || '';
  const [f, setF] = useState({ q: query, status: '', role: '' });
  const [page, setPage] = useState(0);
  const [detail, setDetail] = useState(null);
  const [locking, setLocking] = useState(null);
  useEffect(() => { setF((old) => ({ ...old, q: query })); setPage(0); }, [query]);
  const term = useDebounced(f.q);
  const res = useLoad(() => api.get('/admin/users', { ...f, q: term, page, size: 20 }), [term, f.status, f.role, page]);
  const change = (patch) => { setF({ ...f, ...patch }); setPage(0); };

  const unlock = async (u) => {
    try {
      await api.patch(`/admin/users/${u.id}/lock`, { locked: false });
      toast.push('Đã mở khóa');
      res.reload();
    } catch (e) {
      toast.error(e);
    }
  };
  // The row opens the details; its buttons must not.
  const stop = (fn) => (e) => { e.stopPropagation(); fn(); };

  const columns = [
    {
      id: 'user', header: 'Người dùng',
      cell: (u) => (
        <span className="ui-admin-cell">
          <Avatar user={u} size={32} />
          <span><strong>{u.fullName}</strong><span className="ui-admin-sub">{u.email}</span></span>
        </span>
      ),
    },
    { id: 'role', header: 'Vai trò', cell: (u) => <StatusBadge tone={u.role === 'ADMIN' ? 'ai' : 'neutral'}>{u.role}</StatusBadge> },
    { id: 'status', header: 'Trạng thái', cell: (u) => <StatusBadge tone={USER_STATUS_TONE[u.status]}>{u.status}</StatusBadge> },
    { id: 'posts', header: 'Bài', cell: (u) => u.postCount },
    { id: 'reports', header: 'Bị báo cáo', cell: (u) => u.reportCount },
    { id: 'created', header: 'Ngày tham gia', cell: (u) => dateOnly(u.createdAt), className: 'ui-table__muted' },
    {
      id: 'actions', header: <span className="ui-sr-only">Thao tác</span>, className: 'ui-table__actions',
      cell: (u) => {
        if (u.role === 'ADMIN') return <span title="Không thể khóa tài khoản quản trị viên">—</span>;
        return u.status === 'LOCKED'
          ? <Button variant="soft" size="sm" onClick={stop(() => unlock(u))}>Mở khóa</Button>
          : <Button variant="secondary" size="sm" icon="lock" onClick={stop(() => setLocking(u))}>Khóa</Button>;
      },
    },
  ];

  return (
    <>
      <AdminHeading title="Người dùng">
        {res.data && <span className="ui-note">{res.data.totalItems.toLocaleString('vi-VN')} tài khoản</span>}
      </AdminHeading>
      <div className="ui-admin-filters">
        <SearchInput placeholder="Email hoặc tên" value={f.q} onChange={(e) => change({ q: e.target.value })} />
        {STATUSES.map(([value, label]) => (
          <Chip key={value} selected={f.status === value} onClick={() => change({ status: value })}>{label}</Chip>
        ))}
        <Select aria-label="Vai trò" value={f.role} onChange={(e) => change({ role: e.target.value })}>
          <option value="">Mọi vai trò</option>
          <option value="MEMBER">MEMBER</option>
          <option value="ADMIN">ADMIN</option>
        </Select>
      </div>
      <ErrorBox error={res.error} />
      <DataTable label="Người dùng" columns={columns} rows={res.data?.items} onRowClick={(u) => setDetail(u.id)} />
      {res.data?.items.length === 0 && <p className="ui-list-note">Không có người dùng nào</p>}
      <Pager page={res.data} onChange={setPage} />
      {detail && <UserDetail id={detail} onClose={() => setDetail(null)} />}
      {locking && (
        <LockUserModal user={locking} onClose={() => setLocking(null)} onLocked={() => { setLocking(null); res.reload(); }} />
      )}
    </>
  );
}

/** TODO(design): the user details have no screen; kept as a dialog. */
function UserDetail({ id, onClose }) {
  const res = useLoad(() => api.get(`/admin/users/${id}`), [id]);
  const u = res.data;
  return (
    <Modal title="Chi tiết người dùng" width={640} onClose={onClose}>
      <ErrorBox error={res.error} />
      {!u && res.loading && <Loading />}
      {u && (
        <>
          <div className="ui-admin-cell ui-admin-user">
            <Avatar user={u} />
            <span><strong>{u.fullName}</strong><span className="ui-admin-sub">{u.email}</span></span>
          </div>
          <KeyValueList items={[
            {
              label: 'Trạng thái',
              value: [u.status, u.lockedReason, u.lockedUntil && `đến ${dateTime(u.lockedUntil)}`].filter(Boolean).join(' · '),
            },
            { label: 'Bài đăng', value: u.stats.postCount },
            { label: 'Báo cáo nhận', value: u.stats.reportsReceived },
            { label: 'Báo cáo gửi', value: u.stats.reportsSent },
            { label: 'Đánh giá', value: `${Number(u.ratingAvg).toFixed(1)} (${u.ratingCount})` },
            { label: 'Tạo lúc', value: dateTime(u.createdAt) },
          ]} />
          <h3 className="ui-admin-subtitle">Lịch sử khóa</h3>
          {u.lockHistory.length === 0 && <p className="ui-note">Chưa từng bị khóa</p>}
          {u.lockHistory.map((h, i) => (
            <p key={i} className="ui-note">
              {dateTime(h.createdAt)} · <strong>{h.action}</strong> · {h.source}{h.reason && ` · ${h.reason}`}
              {h.performedBy && ` · bởi ${h.performedBy.fullName}`}
            </p>
          ))}
        </>
      )}
    </Modal>
  );
}
