import { createContext, useContext, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { api } from '../../api/client.js';
import { BRAND } from '../../brand.js';
import { FEATURES } from '../../features.js';
import { useLoad } from '../common.jsx';
import Icon from '../ui/Icon.jsx';
import SearchInput from '../ui/SearchInput.jsx';
import AccountMenu from './AccountMenu.jsx';
import SideNav, { NavItem } from './SideNav.jsx';
import './AppHeader.css';
import './AdminShell.css';

const AdminCounts = createContext(() => {});
/** Refreshes the pending-report badge of the sidebar after a report was handled. */
export const useRefreshCounts = () => useContext(AdminCounts);

/** Admin frame: its own header and a plain-icon sidebar. */
export default function AdminShell({ children }) {
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const [q, setQ] = useState('');
  // Refreshed when moving between admin pages, e.g. after handling reports.
  const stats = useLoad(() => api.get('/admin/stats', { groupBy: 'day' }).catch(() => null), [pathname]);

  const items = [
    { to: '/admin', end: true, icon: 'bar-chart', label: 'Tổng quan' },
    { to: '/admin/reports', icon: 'flag', label: 'Báo cáo vi phạm', badge: stats.data?.totals?.pendingReports },
    { to: '/admin/users', icon: 'users', label: 'Người dùng' },
    { to: '/admin/catalog', icon: 'layout-grid', label: 'Danh mục & model' },
    // TODO(backend): no API for pricing data or the knowledge base; their screens do not exist yet.
    FEATURES.pricingAdmin && { to: '/admin/pricing', icon: 'database', label: 'Dữ liệu định giá' },
    FEATURES.knowledgeBase && { to: '/admin/knowledge', icon: 'book', label: 'Knowledge Base' },
    // TODO(design): the two pages below exist in the app but not in the design (Q5).
    { to: '/admin/groups', icon: 'lock', label: 'Khóa nhóm' },
    { to: '/admin/audit', icon: 'clock', label: 'Nhật ký thao tác' },
  ].filter(Boolean);

  return (
    <div className="ui-admin">
      <header className="ui-admin__header">
        <Link to="/" className="ui-admin__brand">
          <span className="ui-header__logo">{BRAND.short}</span>
          <span>{BRAND.name} Admin</span>
        </Link>
        {/* TODO(backend): the design also searches posts; only the user search exists. */}
        <form
          className="ui-admin__search" role="search"
          onSubmit={(e) => { e.preventDefault(); navigate(`/admin/users?q=${encodeURIComponent(q.trim())}`); }}
        >
          <SearchInput placeholder="Tìm người dùng…" value={q} onChange={(e) => setQ(e.target.value)} />
        </form>
        <AccountMenu />
      </header>
      <div className="ui-admin__body">
        <SideNav className="ui-admin__nav" aria-label="Quản trị">
          {items.map((it) => (
            <NavItem
              key={it.to} to={it.to} end={it.end} lead={<Icon name={it.icon} size="md" />}
              label={it.label} badge={it.badge}
            />
          ))}
        </SideNav>
        <section className="ui-admin__content">
          <AdminCounts.Provider value={stats.reload}>{children}</AdminCounts.Provider>
        </section>
      </div>
    </div>
  );
}
