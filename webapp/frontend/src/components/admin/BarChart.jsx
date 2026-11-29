/**
 * Grouped columns drawn with plain boxes. series: [{ key, label, tone: 'ai' | 'primary' }];
 * data: [{ date: 'YYYY-MM-DD', [key]: number }]. Every group has a tooltip, and the numbers are repeated
 * in a table for assistive technology.
 */
export default function BarChart({ title, series, data, actions }) {
  const max = Math.max(1, ...data.flatMap((d) => series.map((s) => d[s.key])));
  // With many periods only some of them are labelled.
  const every = Math.ceil(data.length / 8);
  const weekdays = data.length <= 7;
  const label = (iso) => {
    const d = new Date(`${iso}T00:00:00`);
    if (weekdays) return d.getDay() === 0 ? 'CN' : `T${d.getDay() + 1}`;
    return `${String(d.getDate()).padStart(2, '0')}/${String(d.getMonth() + 1).padStart(2, '0')}`;
  };
  const full = (iso) => new Date(`${iso}T00:00:00`).toLocaleDateString('vi-VN');

  return (
    <figure className="ui-chart">
      <figcaption className="ui-chart__head">
        <h2>{title}</h2>
        <ul className="ui-chart__legend">
          {series.map((s) => <li key={s.key}><span className={`ui-chart__dot ui-chart--${s.tone}`} />{s.label}</li>)}
        </ul>
        {actions}
      </figcaption>
      <div className="ui-chart__plot" aria-hidden="true">
        {data.map((d, i) => (
          <div
            key={d.date} className="ui-chart__group"
            title={`${full(d.date)}\n${series.map((s) => `${s.label}: ${d[s.key]}`).join('\n')}`}
          >
            <div className="ui-chart__bars">
              {series.map((s) => (
                <span key={s.key} className={`ui-chart__bar ui-chart--${s.tone}`} style={{ height: `${(d[s.key] / max) * 100}%` }} />
              ))}
            </div>
            <span className="ui-chart__label">{i % every === 0 ? label(d.date) : ''}</span>
          </div>
        ))}
      </div>
      <table className="ui-sr-only">
        <caption>{title}</caption>
        <thead><tr><th>Ngày</th>{series.map((s) => <th key={s.key}>{s.label}</th>)}</tr></thead>
        <tbody>
          {data.map((d) => <tr key={d.date}><td>{full(d.date)}</td>{series.map((s) => <td key={s.key}>{d[s.key]}</td>)}</tr>)}
        </tbody>
      </table>
    </figure>
  );
}
