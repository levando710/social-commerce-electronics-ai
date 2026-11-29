import { NavLink } from 'react-router-dom';
import CountBadge from '../ui/CountBadge.jsx';
import Icon from '../ui/Icon.jsx';
import './SideNav.css';

/**
 * Sidebar row. `icon` is drawn in a round holder, `lead` replaces that holder (avatar, group picture).
 * tone: 'default' | 'ai'. density: 'default' (52) | 'compact' (48, settings). `strong` = the profile row.
 */
export function NavItem({ to, end, icon, lead, label, badge, tone = 'default', density = 'default', strong = false }) {
  return (
    <NavLink
      to={to}
      end={end}
      className={({ isActive }) => ['ui-nav-item', `ui-nav-item--${tone}`, `ui-nav-item--${density}`,
        strong && 'ui-nav-item--strong', isActive && 'ui-nav-item--active'].filter(Boolean).join(' ')}
    >
      {lead ?? <span className="ui-nav-item__icon"><Icon name={icon} size="md" /></span>}
      <span className="ui-nav-item__label">{label}</span>
      <CountBadge count={badge} variant="nav" />
    </NavLink>
  );
}

export default function SideNav({ className = '', children, ...rest }) {
  return <nav className={`ui-side-nav ${className}`.trim()} {...rest}>{children}</nav>;
}

export function SideNavSection({ title, children }) {
  return (
    <div className="ui-side-nav__section">
      <h2 className="ui-side-nav__title">{title}</h2>
      {children}
    </div>
  );
}
