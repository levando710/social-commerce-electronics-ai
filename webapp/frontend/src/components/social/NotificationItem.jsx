import { notificationText, timeAgo } from '../../utils.js';
import Avatar from '../ui/Avatar.jsx';
import './NotificationItem.css';

/** One notification (flow 08). Without an actor the circle shows the first letter of the sentence. */
export default function NotificationItem({ notification: n, onOpen }) {
  const text = notificationText(n);
  return (
    <li>
      <button type="button" className={`ui-notification${n.isRead ? '' : ' ui-notification--unread'}`} onClick={() => onOpen(n)}>
        <Avatar user={n.actor || { fullName: text }} size={56} />
        <span className="ui-notification__text">
          <span>{text}</span>
          <span className="ui-notification__time">{timeAgo(n.createdAt)}</span>
        </span>
        {!n.isRead && <span className="ui-notification__dot"><span className="ui-sr-only">Chưa đọc</span></span>}
      </button>
    </li>
  );
}
