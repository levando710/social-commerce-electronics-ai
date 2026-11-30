import { useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../../api/client.js';
import { useToast } from '../../context/ToastContext.jsx';
import { ErrorBox, Pager, useLoad } from '../common.jsx';
import { PRIVACY } from '../group/groupText.js';
import Button from '../ui/Button.jsx';
import ConfirmDialog from '../ui/ConfirmDialog.jsx';
import DataTable from '../ui/DataTable.jsx';
import GroupAvatar from '../ui/GroupAvatar.jsx';
import SearchInput from '../ui/SearchInput.jsx';
import StatusBadge from '../ui/StatusBadge.jsx';
import TextArea from '../ui/TextArea.jsx';
import AdminHeading from './AdminHeading.jsx';
import { useDebounced } from '../../hooks/useDebounced.js';

/** TODO(design): locking groups is not in the design (Q5). Administrators also see the locked groups. */
export default function AdminGroups() {
  const toast = useToast();
  const [q, setQ] = useState('');
  const [page, setPage] = useState(0);
  const [locking, setLocking] = useState(null);
  const [note, setNote] = useState('');
  const [busy, setBusy] = useState(false);
  const term = useDebounced(q);
  const res = useLoad(() => api.get('/groups', { q: term, page, size: 30 }), [term, page]);
  const close = () => { setLocking(null); setNote(''); };

  const setLock = async (g, locked) => {
    setBusy(true);
    try {
      await api.patch(`/admin/groups/${g.id}/lock`, { locked, note: locked ? note.trim() || null : null });
      toast.push(locked ? 'Đã khóa nhóm' : 'Đã mở khóa nhóm');
      res.reload();
    } catch (e) {
      toast.error(e);
    } finally {
      setBusy(false);
      close();
    }
  };

  const columns = [
    {
      id: 'group', header: 'Nhóm',
      cell: (g) => (
        <span className="ui-admin-cell">
          <GroupAvatar group={g} size={36} />
          <Link to={`/groups/${g.id}`}><strong>{g.name}</strong></Link>
        </span>
      ),
    },
    { id: 'privacy', header: 'Quyền riêng tư', cell: (g) => PRIVACY[g.privacy] },
    { id: 'members', header: 'Thành viên', cell: (g) => g.memberCount.toLocaleString('vi-VN') },
    {
      id: 'status', header: 'Trạng thái',
      cell: (g) => (g.status === 'LOCKED'
        ? <StatusBadge tone="danger">Đã khóa</StatusBadge>
        : <StatusBadge tone="success">Đang hoạt động</StatusBadge>),
    },
    {
      id: 'actions', header: <span className="ui-sr-only">Thao tác</span>, className: 'ui-table__actions',
      cell: (g) => (g.status === 'LOCKED'
        ? <Button variant="soft" size="sm" disabled={busy} onClick={() => setLock(g, false)}>Mở khóa</Button>
        : <Button variant="secondary" size="sm" icon="lock" disabled={busy} onClick={() => setLocking(g)}>Khóa</Button>),
    },
  ];

  return (
    <>
      <AdminHeading title="Khóa / mở khóa nhóm">
        <SearchInput placeholder="Tìm nhóm" value={q} onChange={(e) => { setQ(e.target.value); setPage(0); }} />
      </AdminHeading>
      <ErrorBox error={res.error} />
      <DataTable label="Nhóm" columns={columns} rows={res.data?.items} />
      {res.data?.items.length === 0 && <p className="ui-list-note">Không có nhóm nào</p>}
      <Pager page={res.data} onChange={setPage} />
      {locking && (
        <ConfirmDialog
          icon="lock" title={`Khóa nhóm “${locking.name}”?`} text="Thành viên sẽ không đăng bài hay thay đổi nhóm được."
          confirmLabel="Khóa nhóm" busy={busy} onCancel={close} onConfirm={() => setLock(locking, true)}
        >
          <TextArea label="Ghi chú (tùy chọn)" maxLength={500} value={note} onChange={(e) => setNote(e.target.value)} />
        </ConfirmDialog>
      )}
    </>
  );
}
