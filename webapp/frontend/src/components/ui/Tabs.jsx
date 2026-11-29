import { useRef } from 'react';
import './Tabs.css';

/** Underline tabs. items: [{ id, label, count }]; arrow keys, Home and End move between tabs. */
export default function Tabs({ items, value, onChange, label, className = '' }) {
  const refs = useRef({});
  const onKeyDown = (index) => (e) => {
    const last = items.length - 1;
    const to = {
      ArrowRight: index === last ? 0 : index + 1,
      ArrowLeft: index === 0 ? last : index - 1,
      Home: 0,
      End: last,
    }[e.key];
    if (to === undefined) return;
    e.preventDefault();
    refs.current[items[to].id]?.focus();
    onChange(items[to].id);
  };
  return (
    <div className={`ui-tabs ${className}`.trim()} role="tablist" aria-label={label}>
      {items.map((item, i) => {
        const active = item.id === value;
        return (
          <button
            key={item.id}
            ref={(el) => { refs.current[item.id] = el; }}
            type="button"
            role="tab"
            aria-selected={active}
            tabIndex={active || (!items.some((x) => x.id === value) && i === 0) ? 0 : -1}
            className={`ui-tabs__tab ${active ? 'ui-tabs__tab--active' : ''}`.trim()}
            onClick={() => onChange(item.id)}
            onKeyDown={onKeyDown(i)}
          >
            {item.label}
            {item.count !== undefined && item.count !== null && ` (${item.count})`}
          </button>
        );
      })}
    </div>
  );
}
