import { Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext.jsx';
import { FEATURES } from '../../features.js';
import Avatar from '../ui/Avatar.jsx';
import Icon from '../ui/Icon.jsx';
import './Composer.css';

/** The "what are you selling?" box. Every entry opens the post form (Q11). `compact`: the one-row group variant. */
export default function Composer({ groupId, compact = false }) {
  const { user } = useAuth();
  if (!user) {
    return (
      <div className="ui-composer ui-composer--guest">
        <Link to="/login">Đăng nhập</Link> để đăng bán, bình luận và nhắn tin với người bán.
      </div>
    );
  }
  const to = groupId ? `/posts/new?groupId=${groupId}` : '/posts/new';
  const actions = [
    // TODO(backend): the design says "Ảnh/video"; only images can be uploaded.
    { icon: 'image', tone: 'primary', label: 'Ảnh sản phẩm' },
    // TODO(backend): no OCR API, so "Quét thông số" is hidden.
    FEATURES.ocr && { icon: 'scan', tone: 'warning', label: 'Quét thông số' },
    { icon: 'sparkles', tone: 'ai', label: 'AI gợi ý giá', hash: '#price' },
  ].filter(Boolean);
  return (
    <div className={`ui-composer${compact ? ' ui-composer--compact' : ''}`}>
      <div className="ui-composer__top">
        <Avatar user={user} />
        <Link to={to} className="ui-composer__input">
          {compact ? 'Đăng bán trong nhóm…' : `Bạn muốn bán gì hôm nay, ${user.fullName.split(' ').pop()}?`}
        </Link>
      </div>
      {!compact && (
        <div className="ui-composer__actions">
          {actions.map((a) => (
            <Link key={a.icon} to={to + (a.hash || '')} className={`ui-composer__action ui-composer__action--${a.tone}`}>
              <Icon name={a.icon} size="md" />{a.label}
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
