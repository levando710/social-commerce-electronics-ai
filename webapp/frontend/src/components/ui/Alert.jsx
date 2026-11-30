import Icon from './Icon.jsx';
import './Alert.css';

const DEFAULT_ICONS = { danger: 'alert-triangle', warning: 'alert-triangle', info: 'shield', ai: 'sparkles' };

/** In-page message box. tone: danger | warning | info | ai. `icon={null}` hides the icon. */
export default function Alert({ tone = 'info', icon, title, action, className = '', children, ...rest }) {
  const name = icon === undefined ? DEFAULT_ICONS[tone] : icon;
  return (
    <div
      className={`ui-alert ui-alert--${tone} ${className}`.trim()}
      role={tone === 'danger' ? 'alert' : 'status'}
      {...rest}
    >
      {name && <Icon name={name} size="md" className="ui-alert__icon" />}
      <div className="ui-alert__body">
        {title && <div className="ui-alert__title">{title}</div>}
        {children && <div className="ui-alert__text">{children}</div>}
        {action && <div className="ui-alert__action">{action}</div>}
      </div>
    </div>
  );
}
