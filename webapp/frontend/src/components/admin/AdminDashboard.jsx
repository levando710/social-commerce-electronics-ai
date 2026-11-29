import { useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../../api/client.js';
import { useToast } from '../../context/ToastContext.jsx';
import { REPORT_REASONS, REPORT_STATUS, timeShort } from '../../utils.js';
import { ErrorBox, useLoad } from '../common.jsx';
import Button from '../ui/Button.jsx';
import Card from '../ui/Card.jsx';
import Icon from '../ui/Icon.jsx';
import PopoverMenu from '../ui/PopoverMenu.jsx';
import Select from '../ui/Select.jsx';
import StatusBadge from '../ui/StatusBadge.jsx';
import TextField from '../ui/TextField.jsx';
import AdminHeading from './AdminHeading.jsx';
import BarChart from './BarChart.jsx';
import StatCard from './StatCard.jsx';
import { TARGETS } from './adminText.js';

const RANGES = { 7: '7 ngày qua', 30: '30 ngày qua', 90: '90 ngày qua', custom: 'Tùy chọn' };

/** YYYY-MM-DD of the local day `back` days ago. */
const daysAgo = (back) => {
  const d = new Date();
  d.setDate(d.getDate() - back);
  return d.toLocaleDateString('sv-SE');
};

/** ADM-12 — the overview (flow 09, screen 1). */
export default function AdminDashboard() {
  const [range, setRange] = useState('7');
  const [custom, setCustom] = useState({ from: '', to: '' });
  const [groupBy, setGroupBy] = useState('day');
  const params = range === 'custom' ? custom : { from: daysAgo(Number(range) - 1), to: daysAgo(0) };
  const res = useLoad(() => api.get('/admin/stats', { ...params, groupBy }), [params.from, params.to, groupBy]);
  const recent = useLoad(() => api.get('/admin/reports', { size: 3 }), []);
  const s = res.data;
  const sum = (key) => (s ? s.series.reduce((total, p) => total + p[key], 0) : 0);
  const added = (key) => (s ? `+${sum(key).toLocaleString('vi-VN')} trong khoảng đã chọn` : null);
  // TODO(backend): the server reports 0 AI requests for every period, so the AI chart shows only with data.
  const hasAiData = sum('chatbotQueries') + sum('priceSuggestions') > 0;

  return (
    <>
      <AdminHeading title="Tổng quan">
        {range === 'custom' && (
          <>
            <TextField type="date" aria-label="Từ ngày" value={custom.from} onChange={(e) => setCustom({ ...custom, from: e.target.value })} />
            <TextField type="date" aria-label="Đến ngày" value={custom.to} onChange={(e) => setCustom({ ...custom, to: e.target.value })} />
          </>
        )}
        <PopoverMenu
          label="Khoảng thời gian"
          items={Object.entries(RANGES).map(([id, label]) => ({ id, label, onSelect: () => setRange(id) }))}
          trigger={(props) => <Button variant="secondary" size="sm" icon="chevron-down" {...props}>{RANGES[range]}</Button>}
        />
      </AdminHeading>
      <ErrorBox error={res.error} />

      {s && (
        <div className="ui-admin-stats">
          <StatCard icon="users" label="Người dùng" value={s.totals.users} delta={added('newUsers')} />
          <StatCard icon="tag" label="Bài đăng" value={s.totals.posts} delta={added('newPosts')} />
          <StatCard icon="flag" label="Báo cáo chờ xử lý" value={s.totals.pendingReports} />
          <StatCard icon="users" label="Nhóm" value={s.totals.groups} />
        </div>
      )}

      <div className="ui-admin-split">
        <div className="ui-admin-split__main">
          {s && hasAiData && (
            <Card variant="raised">
              <BarChart
                title="Sử dụng AI" data={s.series}
                series={[
                  { key: 'chatbotQueries', label: 'Lượt hỏi chatbot', tone: 'ai' },
                  { key: 'priceSuggestions', label: 'Lượt gợi ý giá', tone: 'primary' },
                ]}
              />
            </Card>
          )}
          {s && (
            <Card variant="raised">
              {/* TODO(design): not in the design; the chart the previous page already had. */}
              <BarChart
                title="Người dùng & bài đăng mới" data={s.series}
                series={[
                  { key: 'newUsers', label: 'Người dùng mới', tone: 'ai' },
                  { key: 'newPosts', label: 'Bài đăng mới', tone: 'primary' },
                ]}
                actions={(
                  <Select aria-label="Gộp theo" value={groupBy} onChange={(e) => setGroupBy(e.target.value)}>
                    <option value="day">Theo ngày</option>
                    <option value="week">Theo tuần</option>
                    <option value="month">Theo tháng</option>
                  </Select>
                )}
              />
            </Card>
          )}
        </div>

        <div className="ui-admin-split__side">
          <Card variant="raised" className="ui-admin-recent">
            <div className="ui-admin-recent__head">
              <h2>Báo cáo mới</h2>
              <Button as={Link} to="/admin/reports" variant="ghost" size="sm">Xem tất cả</Button>
            </div>
            <ErrorBox error={recent.error} />
            {recent.data?.items.length === 0 && <p className="ui-note">Không có báo cáo chờ xử lý</p>}
            {recent.data?.items.map((r) => (
              <Link key={r.id} to="/admin/reports" state={{ open: r.id }} className="ui-admin-recent__row">
                <span>
                  <strong>{TARGETS[r.targetType]?.label} #{r.targetId}</strong>
                  <span>{REPORT_REASONS[r.reason]} · {timeShort(r.createdAt)}</span>
                </span>
                <StatusBadge tone={REPORT_STATUS[r.status]?.tone}>{REPORT_STATUS[r.status]?.label}</StatusBadge>
              </Link>
            ))}
          </Card>
          <ReindexCard />
        </div>
      </div>
    </>
  );
}

/**
 * POST /admin/ai/reindex.
 * TODO(design): this card belongs to the Knowledge Base screen, which has no backend yet (Q2).
 * TODO(backend): no API tells how many posts are indexed or when.
 */
function ReindexCard() {
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const reindex = async () => {
    setBusy(true);
    try {
      const r = await api.post('/admin/ai/reindex');
      toast.push(`Đã đồng bộ ${r.indexed} bài đăng`);
    } catch (e) {
      toast.error(e);
    } finally {
      setBusy(false);
    }
  };
  return (
    <Card variant="raised" className="ui-admin-reindex">
      <span className="ui-admin-reindex__icon"><Icon name="database" size="md" /></span>
      <span>
        <strong>Vector bài đăng</strong>
        <span>Đồng bộ lại dữ liệu tìm kiếm của chatbot</span>
      </span>
      <Button variant="ai" size="sm" icon="refresh" disabled={busy} onClick={reindex}>
        {busy ? 'Đang đồng bộ…' : 'Đồng bộ lại'}
      </Button>
    </Card>
  );
}
