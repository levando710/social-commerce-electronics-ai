import Icon from './Icon.jsx';
import './PasswordRules.css';

/** rules: [{ label, ok }] — the caller decides what is checked. */
export default function PasswordRules({ rules, className = '' }) {
  return (
    <ul className={`ui-password-rules ${className}`.trim()}>
      {rules.map((r) => (
        <li key={r.label} className={r.ok ? 'ui-password-rules__ok' : 'ui-password-rules__bad'}>
          <Icon name={r.ok ? 'check' : 'x'} size="sm" title={r.ok ? 'Đạt' : 'Chưa đạt'} />
          {r.label}
        </li>
      ))}
    </ul>
  );
}
