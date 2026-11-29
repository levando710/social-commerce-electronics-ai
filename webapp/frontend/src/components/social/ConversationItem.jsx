import { presenceText } from '../common.jsx';
import { usePresence } from '../../context/RealtimeContext.jsx';
import { timeShort } from '../../utils.js';
import Avatar from '../ui/Avatar.jsx';
import './ConversationItem.css';

function preview(message, mine) {
  let text = message.content;
  if (message.isRemoved) text = 'Tin nhắn đã bị gỡ';
  else if (message.isExpired) text = 'Tin nhắn đã tự hủy';
  else if (message.type === 'IMAGE') text = 'Đã gửi một ảnh';
  else if (message.type === 'POST_LINK') text = 'Đã chia sẻ một bài đăng';
  return mine ? `Bạn: ${text}` : text;
}

/** One row of the conversation list. */
export default function ConversationItem({ conversation, meId, active, typing, onClick }) {
  const { otherUser, lastMessage, unreadCount } = conversation;
  const presence = usePresence(otherUser.id);
  const unread = unreadCount > 0;
  const classes = ['ui-conv', active && 'ui-conv--active', unread && 'ui-conv--unread'].filter(Boolean).join(' ');
  return (
    // TODO(design): the design has no "last active" line; it stays as the tooltip.
    <button
      type="button" className={classes} onClick={onClick} aria-current={active ? 'true' : undefined}
      title={presenceText(presence) || undefined}
    >
      <Avatar user={otherUser} size={56} presence={!!presence?.online} />
      <span className="ui-conv__text">
        <span className="ui-conv__name">{otherUser.fullName}</span>
        <span className="ui-conv__preview">
          {typing ? <em>đang soạn tin…</em> : (
            <>
              <span>{lastMessage ? preview(lastMessage, lastMessage.senderId === meId) : 'Chưa có tin nhắn'}</span>
              {lastMessage && <span className="ui-conv__time">· {timeShort(lastMessage.createdAt)}</span>}
            </>
          )}
        </span>
      </span>
      {unread && <span className="ui-conv__dot" role="img" aria-label={`${unreadCount} tin chưa đọc`} />}
    </button>
  );
}
