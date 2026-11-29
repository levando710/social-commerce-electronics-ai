import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext.jsx';
import SideNav, { NavItem } from './SideNav.jsx';
import './SettingsNav.css';

const ITEMS = [
  { tab: 'profile', icon: 'user', label: 'Hồ sơ cá nhân' },
  { tab: 'security', icon: 'lock', label: 'Mật khẩu & bảo mật' },
  { tab: 'blocks', icon: 'ban', label: 'Quyền riêng tư & chặn' },
  // TODO(backend): "Thông báo" has no preferences API, so it is hidden.
];

/** The "Cài đặt" panel of /me; `tab` is the current ?tab=. */
export default function SettingsNav({ tab }) {
  const { logout } = useAuth();
  const navigate = useNavigate();
  return (
    <SideNav className="ui-settings-nav" aria-label="Cài đặt">
      <h2 className="ui-settings-nav__title">Cài đặt</h2>
      {ITEMS.map((item) => (
        <NavItem
          key={item.tab} density="compact" to={`/me?tab=${item.tab}`} active={tab === item.tab}
          icon={item.icon} label={item.label}
        />
      ))}
      <hr className="ui-settings-nav__divider" />
      <NavItem
        density="compact" icon="log-out" label="Đăng xuất"
        onClick={async () => { await logout(); navigate('/'); }}
      />
    </SideNav>
  );
}
