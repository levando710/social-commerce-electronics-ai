import './KeyValueList.css';

/** items: [{ label, value }] rendered as a two-column definition list. */
export default function KeyValueList({ items, className = '' }) {
  return (
    <dl className={`ui-kv ${className}`.trim()}>
      {items.map((item) => (
        <div key={item.label} className="ui-kv__row">
          <dt>{item.label}</dt>
          <dd>{item.value}</dd>
        </div>
      ))}
    </dl>
  );
}
