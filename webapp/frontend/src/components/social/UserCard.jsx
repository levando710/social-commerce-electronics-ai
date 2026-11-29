import { Link } from 'react-router-dom';
import Avatar from '../ui/Avatar.jsx';
import './UserCard.css';

/** Centred card of a person with its actions (friends screen). */
export default function UserCard({ user, sub, actions }) {
  return (
    <article className="ui-user-card">
      <Link to={`/users/${user.id}`}><Avatar user={user} size={56} /></Link>
      <Link to={`/users/${user.id}`} className="ui-user-card__name">{user.fullName}</Link>
      {sub && <div className="ui-user-card__sub">{sub}</div>}
      {actions && <div className="ui-user-card__actions">{actions}</div>}
    </article>
  );
}
