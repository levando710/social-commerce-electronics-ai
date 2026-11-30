import Icon from './Icon.jsx';
import './SpecChip.css';

/** Small product fact (CPU, condition, area…) with a 12px icon. */
export default function SpecChip({ icon, className = '', children, ...rest }) {
  return (
    <span className={`ui-spec-chip ${className}`.trim()} {...rest}>
      {icon && <Icon name={icon} size="xs" />}
      {children}
    </span>
  );
}
