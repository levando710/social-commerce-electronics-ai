import Icon from './Icon.jsx';
import CountBadge from './CountBadge.jsx';
import './IconButton.css';

/**
 * Round icon button. variant: neutral | ai | ghost; size: md (40) | sm (36).
 * `label` is required: it is the accessible name and the default tooltip.
 */
export default function IconButton({
  icon, label, variant = 'neutral', size = 'md', badge, active = false, as: Tag = 'button',
  className = '', type, title, ...rest
}) {
  const cls = ['ui-icon-btn', `ui-icon-btn--${variant}`, `ui-icon-btn--${size}`,
    active && 'ui-icon-btn--active', className].filter(Boolean).join(' ');
  return (
    <Tag
      className={cls}
      type={Tag === 'button' ? type || 'button' : type}
      aria-label={badge ? `${label} (${badge})` : label}
      title={title ?? label}
      {...rest}
    >
      <Icon name={icon} size="md" />
      <CountBadge count={badge} className="ui-icon-btn__badge" />
    </Tag>
  );
}
