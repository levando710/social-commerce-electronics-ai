import { useState } from 'react';
import { api } from '../../api/client.js';
import { dateTime } from '../../utils.js';
import { ErrorBox, Pager, useLoad } from '../common.jsx';
import DataTable from '../ui/DataTable.jsx';
import Select from '../ui/Select.jsx';
import TextField from '../ui/TextField.jsx';
import AdminHeading from './AdminHeading.jsx';

const TARGET_TYPES = ['USER', 'POST', 'COMMENT', 'GROUP', 'REPORT', 'MESSAGE', 'CATEGORY', 'BRAND', 'MODEL', 'KNOWLEDGE'];
const json = (data) => (data ? <pre className="ui-admin-json">{JSON.stringify(data, null, 1)}</pre> : '—');

const COLUMNS = [
  { id: 'at', header: 'Lúc', cell: (l) => dateTime(l.createdAt), className: 'ui-table__muted' },
  { id: 'admin', header: 'Admin', cell: (l) => l.admin.fullName },
  { id: 'action', header: 'Hành động', cell: (l) => <strong>{l.action}</strong> },
  { id: 'target', header: 'Đối tượng', cell: (l) => `${l.targetType} #${l.targetId}` },
  { id: 'before', header: 'Trước', cell: (l) => json(l.beforeData) },
  { id: 'after', header: 'Sau', cell: (l) => json(l.afterData) },
  { id: 'note', header: 'Ghi chú', cell: (l) => l.note || '—' },
];

/** ADM-13 — TODO(design): the audit log is not in the design (Q5). */
export default function AdminAudit() {
  const [f, setF] = useState({ action: '', targetType: '', from: '', to: '' });
  const [page, setPage] = useState(0);
  const res = useLoad(() => api.get('/admin/audit-logs', { ...f, page, size: 20 }), [f.action, f.targetType, f.from, f.to, page]);
  const change = (patch) => { setF({ ...f, ...patch }); setPage(0); };
  return (
    <>
      <AdminHeading title="Nhật ký thao tác" />
      <div className="ui-admin-filters ui-admin-filters--fields">
        <TextField label="Hành động" placeholder="vd USER_LOCKED" value={f.action} onChange={(e) => change({ action: e.target.value.toUpperCase() })} />
        <Select label="Đối tượng" value={f.targetType} onChange={(e) => change({ targetType: e.target.value })}>
          <option value="">Mọi đối tượng</option>
          {TARGET_TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
        </Select>
        <TextField label="Từ ngày" type="date" value={f.from} onChange={(e) => change({ from: e.target.value })} />
        <TextField label="Đến ngày" type="date" value={f.to} onChange={(e) => change({ to: e.target.value })} />
      </div>
      <ErrorBox error={res.error} />
      <DataTable label="Nhật ký thao tác" columns={COLUMNS} rows={res.data?.items} />
      {res.data?.items.length === 0 && <p className="ui-list-note">Không có bản ghi nào</p>}
      <Pager page={res.data} onChange={setPage} />
    </>
  );
}
