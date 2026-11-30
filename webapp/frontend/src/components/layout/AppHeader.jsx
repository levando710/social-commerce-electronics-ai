import { useState } from 'react';
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom';
import { BRAND } from '../../brand.js';
import Logo from './Logo.jsx';
import { useAuth } from '../../context/AuthContext.jsx';
import { useRealtime } from '../../context/RealtimeContext.jsx';
import Button from '../ui/Button.jsx';
import Icon from '../ui/Icon.jsx';
import IconButton from '../ui/IconButton.jsx';
import SearchInput from '../ui/SearchInput.jsx';
import AccountMenu from './AccountMenu.jsx';
import './AppHeader.css';

const TABS = [
  { to: '/', icon: 'home', label: 'Bảng tin', end: true },
  { to: '/search', icon: 'shopping-bag', label: 'Chợ' },
  { to: '/groups', icon: 'users', label: 'Nhóm' },
  { to: '/friends', icon: 'user-check', label: 'Bạn bè', signedIn: true },
];

export default function AppHeader() {
  const { user } = useAuth();
  const { unreadMessages, unreadNotifications } = useRealtime();
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const [q, setQ] = useState('');
  const at = (p) => pathname.startsWith(p);

  return (
    <header className="ui-header">
      <div className="ui-header__inner">
        <div className="ui-header__start">
          <Link to="/" className="ui-header__logo" title={BRAND.name} aria-label={BRAND.name}><Logo /></Link>
          <form
            className="ui-header__search" role="search"
            onSubmit={(e) => { e.preventDefault(); navigate(`/search?q=${encodeURIComponent(q)}`); }}
          >
            <SearchInput placeholder={`Tìm trên ${BRAND.name}`} value={q} onChange={(e) => setQ(e.target.value)} />
          </form>
        </div>

        <nav className="ui-header__tabs" aria-label="Điều hướng chính">
          {TABS.filter((t) => user || !t.signedIn).map((t) => (
            <NavLink
              key={t.to} to={t.to} end={t.end} title={t.label} aria-label={t.label}
              className={({ isActive }) => `ui-header__tab${isActive ? ' ui-header__tab--active' : ''}`}
            >
              <Icon name={t.icon} size="lg" />
            </NavLink>
          ))}
        </nav>

        <div className="ui-header__end">
          {user ? (
            <>
              <IconButton as={Link} to="/posts/new" icon="plus" label="Tạo bài đăng" />
              <IconButton as={Link} to="/assistant" icon="sparkles" label="Trợ lý mua sắm" variant="ai" />
              <IconButton
                as={Link} to="/messages" icon="message-square" label="Tin nhắn"
                badge={unreadMessages} active={at('/messages')}
              />
              <IconButton
                as={Link} to="/notifications" icon="bell" label="Thông báo"
                badge={unreadNotifications} active={at('/notifications')}
              />
              <AccountMenu />
            </>
          ) : (
            <>
              <IconButton as={Link} to="/assistant" icon="sparkles" label="Trợ lý mua sắm" variant="ai" />
              <Button as={Link} to="/login" variant="secondary" size="sm">Đăng nhập</Button>
              <Button as={Link} to="/register" size="sm">Đăng ký</Button>
            </>
          )}
        </div>
      </div>
    </header>
  );
}
