import { Link } from 'react-router-dom';
import { compressed } from '../../images.js';
import Icon from '../ui/Icon.jsx';
import './GroupCard.css';

/** Group in a discovery grid: cover, name, sub line and a full-width action (`action`). */
export default function GroupCard({ group, sub, action }) {
  return (
    <article className="ui-group-card">
      <Link to={`/groups/${group.id}`} className="ui-group-card__cover" aria-label={group.name}>
        {group.coverUrl ? <img src={compressed(group.coverUrl)} alt="" /> : <Icon name="users" size="lg" />}
      </Link>
      <div className="ui-group-card__body">
        <Link to={`/groups/${group.id}`} className="ui-group-card__name">{group.name}</Link>
        {sub && <div className="ui-group-card__sub">{sub}</div>}
        {action}
      </div>
    </article>
  );
}
