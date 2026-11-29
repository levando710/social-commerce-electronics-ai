import Card from '../ui/Card.jsx';
import Icon from '../ui/Icon.jsx';

/** One headline number of the overview. `delta` is hidden when nothing can compute it. */
export default function StatCard({ icon, label, value, delta }) {
  return (
    <Card variant="panel" className="ui-stat">
      <div className="ui-stat__head">
        <span className="ui-stat__icon"><Icon name={icon} size="md" /></span>
        <span>{label}</span>
      </div>
      <div className="ui-stat__value">{Number(value).toLocaleString('vi-VN')}</div>
      {delta && <div className="ui-stat__delta">{delta}</div>}
    </Card>
  );
}
