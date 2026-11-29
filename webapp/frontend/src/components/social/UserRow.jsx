import { Link } from 'react-router-dom';
import Avatar from '../ui/Avatar.jsx';
import './UserRow.css';

/** Avatar, name, sub line and one action (suggestions, requests, members, blocked users). */
export default function UserRow({ user, sub, action, to = `/users/${user.id}` }) {
  return (
    <div className="ui-user-row">
      <Link to={to} className="ui-user-row__link">
        <Avatar user={user} />
        <span className="ui-user-row__text">
          <span className="ui-user-row__name">{user.fullName}</span>
          {sub && <span className="ui-user-row__sub">{sub}</span>}
        </span>
      </Link>
      {action}
    </div>
  );
}
