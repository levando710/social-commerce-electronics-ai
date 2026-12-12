import { useEffect, useState } from 'react';
import { dateTime, money } from '../../utils.js';
import { compressed } from '../../images.js';
import PostLink from '../post/PostLink.jsx';
import Avatar from '../ui/Avatar.jsx';
import Icon from '../ui/Icon.jsx';
import PopoverMenu from '../ui/PopoverMenu.jsx';
import MessageBubble from './MessageBubble.jsx';
import './ChatMessage.css';

/** Đếm ngược mm:ss / hh:mm:ss tới expiresAt; gọi onExpire một lần khi hết giờ. */
function Countdown({ expiresAt, onExpire }) {
  const [left, setLeft] = useState(() => new Date(expiresAt).getTime() - Date.now());
  useEffect(() => {
    const t = setInterval(() => {
      const ms = new Date(expiresAt).getTime() - Date.now();
      setLeft(ms);
      if (ms <= 0) {
        clearInterval(t);
        onExpire();
      }
    }, 1000);
    return () => clearInterval(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [expiresAt]);
  const s = Math.max(0, Math.ceil(left / 1000));
  const h = Math.floor(s / 3600);
  const mm = String(Math.floor((s % 3600) / 60)).padStart(2, '0');
  const ss = String(s % 60).padStart(2, '0');
  return (
    <span className="ui-msg__countdown" title="Tin nhắn tự hủy">
      <Icon name="clock" size="xs" />{h > 0 ? `${h}:${mm}:${ss}` : `${mm}:${ss}`}
    </span>
  );
}

/**
 * One message of a conversation. `other` is the person on the left; `onReport` adds the "..." menu to
 * their messages; `onExpire` is called when a self-destructing message runs out.
 */
export default function ChatMessage({ message: m, mine, other, onExpire, onReport }) {
  const hidden = m.isRemoved || m.isExpired;
  return (
    <div className={`ui-msg${mine ? ' ui-msg--mine' : ''}`} data-message={m.id}>
      {!mine && <Avatar user={other} size={24} />}
      <div className="ui-msg__body" title={dateTime(m.createdAt)}>
        {hidden ? (
          <MessageBubble muted tail mine={mine}>{m.isRemoved ? 'Tin nhắn đã bị gỡ do vi phạm' : 'Tin nhắn đã tự hủy'}</MessageBubble>
        ) : (
          <>
            {m.content && <MessageBubble tail mine={mine} className="ui-msg__text">{m.content}</MessageBubble>}
            {m.imageUrl && (
              <a className="ui-msg__image" href={m.imageUrl} target="_blank" rel="noreferrer">
                <img src={compressed(m.imageUrl)} alt="Ảnh đã gửi" />
              </a>
            )}
            {m.type === 'POST_LINK' && (
              <MessageBubble tail mine={mine}>
                {m.post ? (
                  <PostLink id={m.post.id} className="ui-msg__post">
                    {m.post.thumbnailUrl && <img src={compressed(m.post.thumbnailUrl)} alt="" />}
                    <span><strong>{m.post.title}</strong><br />{money(m.post.price)}</span>
                  </PostLink>
                ) : <em>Bài đăng không còn khả dụng</em>}
              </MessageBubble>
            )}
          </>
        )}
        {m.expiresAt && !hidden && <Countdown expiresAt={m.expiresAt} onExpire={() => onExpire(m.id)} />}
      </div>
      {!mine && !hidden && onReport && (
        <PopoverMenu
          label="Tuỳ chọn tin nhắn"
          items={[{ id: 'report', label: 'Báo cáo tin nhắn', icon: 'flag', onSelect: () => onReport(m) }]}
          trigger={(props) => (
            <button type="button" className="ui-msg__more" aria-label="Tuỳ chọn tin nhắn" title="Tuỳ chọn" {...props}>
              <Icon name="more-horizontal" size="sm" />
            </button>
          )}
          className="ui-popover--up ui-popover--start"
        />
      )}
    </div>
  );
}
