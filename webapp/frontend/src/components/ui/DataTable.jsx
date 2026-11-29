import './DataTable.css';

/**
 * Plain table in a card. columns: [{ id, header, cell(row), className }].
 * `onRowClick` makes rows selectable (also with Enter or Space); `selected` is the key of the highlighted row.
 */
export default function DataTable({ columns, rows, rowKey = (r) => r.id, onRowClick, selected, label, className = '' }) {
  const onKeyDown = (row) => (e) => {
    // Only the row itself: keys pressed on a button inside a cell belong to that button.
    if (e.target !== e.currentTarget || (e.key !== 'Enter' && e.key !== ' ')) return;
    e.preventDefault();
    onRowClick(row);
  };
  return (
    <div className={`ui-table-wrap ${className}`.trim()}>
      <table className="ui-table" aria-label={label}>
        <thead>
          <tr>{columns.map((c) => <th key={c.id} scope="col" className={c.className}>{c.header}</th>)}</tr>
        </thead>
        <tbody>
          {(rows || []).map((row) => {
            const key = rowKey(row);
            return (
              <tr
                key={key}
                className={[onRowClick && 'ui-table__row--click', selected === key && 'ui-table__row--selected'].filter(Boolean).join(' ') || undefined}
                {...(onRowClick ? { tabIndex: 0, onClick: () => onRowClick(row), onKeyDown: onKeyDown(row), 'aria-selected': selected === key } : {})}
              >
                {columns.map((c) => <td key={c.id} className={c.className}>{c.cell(row)}</td>)}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
