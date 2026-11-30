import './StatusBadge.css';

/** tone: success | warning | danger | neutral | ai. */
export default function StatusBadge({ tone = 'neutral', className = '', children, ...rest }) {
  return (
    <span className={`ui-status ui-status--${tone} ${className}`.trim()} {...rest}>{children}</span>
  );
}
