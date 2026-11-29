import { Link } from 'react-router-dom';
import { dateTime, timeShort } from '../../utils.js';
import Avatar from '../ui/Avatar.jsx';
import Icon from '../ui/Icon.jsx';
import './PostHeader.css';

/**
 * Avatar + name + meta line of a post. Group posts show the group as the author and the poster in the meta line.
 * `time` replaces the plain relative time (e.g. a link to the post); `extra` is appended to the meta line.
 */
export default function PostHeader({ post, time, extra }) {
  const { author, group } = post;
  const when = time ?? <span title={dateTime(post.createdAt)}>{timeShort(post.createdAt)}</span>;
  const rating = author.ratingAvg > 0 ? <> · ★ {Number(author.ratingAvg).toFixed(1)}</> : null;
  const friendsOnly = !group && post.visibility === 'FRIENDS';
  return (
    <>
      <Link to={group ? `/groups/${group.id}` : `/users/${author.id}`} className="ui-post-header__avatar">
        <Avatar user={group ? { fullName: group.name, avatarUrl: group.coverUrl } : author} />
      </Link>
      <div className="ui-post-header__text">
        <Link to={group ? `/groups/${group.id}` : `/users/${author.id}`} className="ui-post-header__name">
          {group ? group.name : author.fullName}
        </Link>
        <div className="ui-post-header__meta">
          <span>
            {group && <><Link to={`/users/${author.id}`}>{author.fullName}</Link> · </>}
            {when}
            {!group && <> · {friendsOnly ? 'Bạn bè' : 'Công khai'}</>}
            {rating}
            {extra}
          </span>
          <Icon name={friendsOnly ? 'users' : 'globe'} size="xs" />
        </div>
      </div>
    </>
  );
}
