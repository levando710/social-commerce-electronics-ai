import './CountBadge.css';

/** Red unread counter; renders nothing for 0. variant: header (20x18) | nav (22x17). */
export default function CountBadge({ count, variant = 'header', className = '' }) {
  if (!count) return null;
  return (
    <span className={`ui-count ui-count--${variant} ${className}`.trim()}>{count > 99 ? '99+' : count}</span>
  );
}
