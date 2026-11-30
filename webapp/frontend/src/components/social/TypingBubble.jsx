import Avatar from '../ui/Avatar.jsx';
import Icon from '../ui/Icon.jsx';
import MessageBubble from './MessageBubble.jsx';
import './ChatMessage.css';

/** TODO(design): "đang gõ" is a still bubble with the three-dot icon (Q10). */
export default function TypingBubble({ user }) {
  const label = `${user?.fullName || 'Người kia'} đang soạn tin…`;
  return (
    <div className="ui-msg" role="status" aria-label={label} title={label}>
      <Avatar user={user} size={24} />
      <MessageBubble tail className="ui-msg__typing"><Icon name="more-horizontal" size="lg" /></MessageBubble>
    </div>
  );
}
