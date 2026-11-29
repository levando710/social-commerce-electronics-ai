import { useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { api } from '../../api/client.js';
import { REPORT_REASONS, REPORT_STATUS, dateTime, timeShort } from '../../utils.js';
import { ErrorBox, Pager, useLoad } from '../common.jsx';
import { useRefreshCounts } from '../layout/AdminShell.jsx';
import Button from '../ui/Button.jsx';
import Card from '../ui/Card.jsx';
import DataTable from '../ui/DataTable.jsx';
import Icon from '../ui/Icon.jsx';
import PopoverMenu from '../ui/PopoverMenu.jsx';
import StatusBadge from '../ui/StatusBadge.jsx';
import Tabs from '../ui/Tabs.jsx';
import AdminHeading from './AdminHeading.jsx';
import ReportDetailPanel from './ReportDetailPanel.jsx';
import { TARGETS } from './adminText.js';

const COLUMNS = [
  {
    id: 'target', header: 'Đối tượng', className: 'ui-table__nowrap',
    cell: (r) => (
      <span className="ui-admin-cell">
        <Icon name={TARGETS[r.targetType]?.icon} size="sm" /><strong>{TARGETS[r.targetType]?.label}</strong>
      </span>
    ),
  },
  {
    id: 'reason', header: 'Nội dung · Lý do',
    // TODO(backend): the list has no title of the reported thing, only its number.
    cell: (r) => (
      <>
        #{r.targetId} · {REPORT_REASONS[r.reason]}
        <span className="ui-admin-sub">
          {r.reporter.fullName}{r.imageCount > 0 && ` · ${r.imageCount} ảnh`}
        </span>
      </>
    ),
  },
  {
    id: 'time', header: 'Thời gian', className: 'ui-table__muted ui-table__nowrap',
    cell: (r) => <span title={dateTime(r.createdAt)}>{timeShort(r.createdAt)}</span>,
  },
  {
    id: 'status', header: 'Trạng thái', className: 'ui-table__nowrap',
    cell: (r) => <StatusBadge tone={REPORT_STATUS[r.status]?.tone}>{REPORT_STATUS[r.status]?.label}</StatusBadge>,
  },
];

/** ADM-04 — reports (flow 09, screen 2). */
export default function AdminReports() {
  const location = useLocation();
  const navigate = useNavigate();
  const refreshCounts = useRefreshCounts();
  const [filter, setFilter] = useState({ status: 'PENDING', targetType: '', reason: '' });
  const [page, setPage] = useState(0);
  // The overview links here with the report to open.
  const [openId, setOpenId] = useState(location.state?.open ?? null);
  const res = useLoad(
    () => api.get('/admin/reports', { ...filter, page, size: 20 }),
    [filter.status, filter.targetType, filter.reason, page],
  );
  const change = (patch) => { setFilter({ ...filter, ...patch }); setPage(0); setOpenId(null); };

  const close = () => {
    setOpenId(null);
    if (location.state?.open) navigate(location.pathname, { replace: true });
  };
  const done = () => { close(); res.reload(); refreshCounts(); };

  const filterMenu = (label, key, options, all) => (
    <PopoverMenu
      label={label}
      items={[['', all], ...options].map(([value, text]) => ({ id: value || 'all', label: text, onSelect: () => change({ [key]: value }) }))}
      trigger={(props) => (
        <Button variant="secondary" size="sm" icon="filter" {...props}>
          {filter[key] ? options.find(([value]) => value === filter[key])[1] : label}
        </Button>
      )}
    />
  );

  const tabs = Object.entries(REPORT_STATUS).map(([id, s]) => ({
    id, label: s.label,
    count: id === 'PENDING' && filter.status === 'PENDING' ? res.data?.totalItems : undefined,
  }));

  return (
    <>
      <AdminHeading title="Báo cáo vi phạm">
        {filterMenu('Lọc theo loại', 'targetType', Object.entries(TARGETS).map(([k, t]) => [k, t.label]), 'Mọi đối tượng')}
        {/* TODO(design): the design filters by type only; the reason filter of the previous page stays. */}
        {filterMenu('Lọc theo lý do', 'reason', Object.entries(REPORT_REASONS), 'Mọi lý do')}
      </AdminHeading>
      <Tabs className="ui-admin-tabs" label="Trạng thái báo cáo" items={tabs} value={filter.status} onChange={(status) => change({ status })} />
      <ErrorBox error={res.error} />
      <div className={`ui-admin-reports${openId ? ' ui-admin-reports--open' : ''}`}>
        <div>
          {res.data?.items.length === 0
            ? <Card variant="raised"><p className="ui-list-note">Không có báo cáo</p></Card>
            : <DataTable label="Báo cáo vi phạm" columns={COLUMNS} rows={res.data?.items} selected={openId} onRowClick={(r) => setOpenId(r.id)} />}
          <Pager page={res.data} onChange={setPage} />
        </div>
        {openId && <ReportDetailPanel key={openId} id={openId} onClose={close} onDone={done} />}
      </div>
    </>
  );
}
