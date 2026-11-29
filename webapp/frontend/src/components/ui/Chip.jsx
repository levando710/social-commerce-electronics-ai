import './Chip.css';

/** Filter chip; `selected` is exposed to assistive tech as a pressed toggle. */
export default function Chip({ selected = false, className = '', children, type = 'button', ...rest }) {
  return (
    <button
      type={type}
      className={`ui-chip ${selected ? 'ui-chip--selected' : ''} ${className}`.trim()}
      aria-pressed={selected}
      {...rest}
    >
      {children}
    </button>
  );
}
