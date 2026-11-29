import { POST_STATUS, money } from '../../utils.js';
import Icon from '../ui/Icon.jsx';
import PopoverMenu from '../ui/PopoverMenu.jsx';
import StatusBadge from '../ui/StatusBadge.jsx';
import PhotoGrid from './PhotoGrid.jsx';
import PostActions from './PostActions.jsx';
import PostHeader from './PostHeader.jsx';
import PostLink from './PostLink.jsx';
import SpecChips from './SpecChips.jsx';
import './PostCard.css';

const STATUS_TONE = { AVAILABLE: 'success', SOLD: 'neutral', HIDDEN: 'neutral', REMOVED: 'danger' };

/** The "..." button of a card with its menu. */
export function CardMenu({ items, label = 'Tuỳ chọn bài viết' }) {
  return (
    <PopoverMenu
      label={label}
      items={items}
      trigger={(props) => (
        <button type="button" className="ui-post-card__menu" aria-label={label} title={label} {...props}>
          <Icon name="more-horizontal" size="md" />
        </button>
      )}
    />
  );
}

/**
 * A post in a list (PostSummary). Presentational: state and requests belong to the caller.
 * `nested` draws the bordered version used inside a share.
 */
export default function PostCard({
  post, isReacted, reactionCount, onToggleReaction, isSaved, commentCount, onToggleSave, onMessage, menuItems,
  onGuestComment, nested = false,
}) {
  // TODO(backend): PostSummary has no description, viewCount or saveCount; those parts stay hidden.
  return (
    <article className={`ui-post-card${nested ? ' ui-post-card--nested' : ''}`}>
      {/* TODO(design): the recommendation line is not in the design (inventory 6). */}
      {post.recommendation && (
        <p className="ui-post-card__recommendation">
          <Icon name="sparkles" size="sm" />
          <span>Gợi ý cho bạn · {post.recommendation.reason}</span>
        </p>
      )}
      <header className="ui-post-card__head">
        <PostHeader post={post} />
        <StatusBadge tone={STATUS_TONE[post.status]}>{POST_STATUS[post.status]}</StatusBadge>
        {menuItems && <CardMenu items={menuItems} />}
      </header>

      <div className="ui-post-card__body">
        <PostLink id={post.id} className="ui-post-card__title">{post.title}</PostLink>
        <div className="ui-post-card__price">{money(post.price)}</div>
        <SpecChips post={post} className="ui-post-card__chips" />
        {post.description && <p className="ui-post-card__description">{post.description}</p>}
      </div>

      <PhotoGrid post={post} />

      <div className="ui-post-card__stats">
        <PostLink id={post.id} extraState={{ focusComment: true }}>
          {commentCount} bình luận
          {post.viewCount != null && ` · ${post.viewCount} lượt xem`}
        </PostLink>
        {post.saveCount != null && <span>{post.saveCount} lượt lưu</span>}
      </div>

      <PostActions
        postId={post.id}
        isReacted={isReacted} reactionCount={reactionCount} onToggleReaction={onToggleReaction}
        isSaved={isSaved} onToggleSave={onToggleSave} onMessage={onMessage}
        onGuestComment={onGuestComment}
      />
    </article>
  );
}
