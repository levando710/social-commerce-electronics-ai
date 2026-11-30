import { Link } from 'react-router-dom';
import Avatar from '../ui/Avatar.jsx';
import Icon from '../ui/Icon.jsx';
import './ChatInfoPanel.css';

function Row({ icon, label, danger, as: Tag = 'button', ...rest }) {
  return (
    <Tag {...(Tag === 'button' ? { type: 'button' } : {})} className={`ui-chatinfo__row${danger ? ' ui-chatinfo__row--danger' : ''}`} {...rest}>
      <span className="ui-chatinfo__icon"><Icon name={icon} size="md" /></span>
      <span>{label}</span>
    </Tag>
  );
}

/**
 * The right column of a conversation. `profile` (PublicProfile) may be missing (blocked, removed).
 * `ttlMenu(trigger)` wraps the self-destruct row in its menu. `onBlock` / `onReport` are optional.
 */
export default function ChatInfoPanel({ user, profile, ttlLabel, ttlMenu, onBlock, onReport }) {
  const rating = Number(profile?.ratingAvg ?? user.ratingAvg ?? 0);
  return (
    <aside className="ui-chatinfo" aria-label="Thông tin cuộc trò chuyện">
      <Avatar user={user} size={128} />
      <h2 className="ui-chatinfo__name">{user.fullName}</h2>
      <p className="ui-note">
        {rating > 0 ? `★ ${rating.toFixed(1)}` : 'Chưa có đánh giá'}
        {rating > 0 && profile && ` · ${profile.ratingCount} đánh giá`}
      </p>
      <div className="ui-chatinfo__group">
        <Row as={Link} to={`/users/${user.id}`} icon="user" label="Xem trang cá nhân" />
        {ttlMenu((props) => <Row icon="clock" label={`Tin nhắn tự hủy: ${ttlLabel}`} {...props} />)}
        {/* TODO(backend): no API lists the files of a conversation, so "File phương tiện" is hidden. */}
      </div>
      {(onBlock || onReport) && (
        <div className="ui-chatinfo__group">
          {onBlock && <Row icon="ban" label="Chặn" danger onClick={onBlock} />}
          {onReport && <Row icon="flag" label="Báo cáo" danger onClick={onReport} />}
        </div>
      )}
    </aside>
  );
}
