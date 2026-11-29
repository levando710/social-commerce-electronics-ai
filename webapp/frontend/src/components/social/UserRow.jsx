import { Link } from 'react-router-dom';
import Avatar from '../ui/Avatar.jsx';
import './UserRow.css';

/** Avatar, name, sub line and one action (suggestions, requests, members, blocked users). `to={null}`: no link. */
export default function UserRow({ user, sub, action, to = `/users/${user.id}` }) {
  const Who = to ? Link : 'div';
  return (
    <div className="ui-user-row">
      <Who {...(to ? { to } : {})} className="ui-user-row__link">
        <Avatar user={user} />
        <span className="ui-user-row__text">
          <span className="ui-user-row__name">{user.fullName}</span>
          {sub && <span className="ui-user-row__sub">{sub}</span>}
        </span>
      </Who>
      {action}
    </div>
  );
}
