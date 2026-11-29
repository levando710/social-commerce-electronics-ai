import { Link } from 'react-router-dom';
import { dateTime, timeShort } from '../../utils.js';
import Icon from '../ui/Icon.jsx';
import { CardMenu } from './PostCard.jsx';
import './SharedPostCard.css';

/**
 * "X shared a post": the sharer's header and caption around the original card (`children`).
 * TODO(design): shares are not in the design; built from the post card (Q5).
 */
export default function SharedPostCard({ share, avatar, menuItems, children }) {
  const audience = share.group ? 'Nhóm' : share.visibility === 'FRIENDS' ? 'Bạn bè' : 'Công khai';
  return (
    <article className="ui-share">
      <header className="ui-share__head">
        <Link to={`/users/${share.user.id}`} className="ui-post-header__avatar">{avatar}</Link>
        <div className="ui-post-header__text">
          <div className="ui-share__line">
            <Link to={`/users/${share.user.id}`}><strong>{share.user.fullName}</strong></Link> đã chia sẻ một bài viết
            {share.group && <> vào <Link to={`/groups/${share.group.id}`}><strong>{share.group.name}</strong></Link></>}
          </div>
          <div className="ui-post-header__meta">
            <span title={dateTime(share.createdAt)}>{timeShort(share.createdAt)} · {audience}</span>
            <Icon name={audience === 'Công khai' ? 'globe' : 'users'} size="xs" />
          </div>
        </div>
        {menuItems && <CardMenu items={menuItems} label="Tuỳ chọn lượt chia sẻ" />}
      </header>
      {share.caption && <p className="ui-share__caption">{share.caption}</p>}
      {children}
    </article>
  );
}
