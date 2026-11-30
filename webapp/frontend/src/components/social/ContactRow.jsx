import { Link } from 'react-router-dom';
import Avatar from '../ui/Avatar.jsx';
import './ContactRow.css';

/** Contact of the right rail. `online` shows the presence dot. */
export default function ContactRow({ user, online = false }) {
  return (
    <Link to={`/users/${user.id}`} className="ui-contact">
      <Avatar user={user} size={32} presence={online} />
      <span className="ui-contact__name">{user.fullName}</span>
    </Link>
  );
}
