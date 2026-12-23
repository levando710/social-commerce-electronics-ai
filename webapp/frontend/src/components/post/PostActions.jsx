import Icon from '../ui/Icon.jsx';
import PostLink from './PostLink.jsx';
import ReactionButton from './ReactionButton.jsx';
import './PostActions.css';

/**
 * Action row of a post card, the heart first. "Nhắn tin" is left out when `onMessage` is not given.
 * `onGuestComment` replaces the link to the comments (guests are asked to log in).
 */
export default function PostActions({
  postId, isReacted, reactionCount, onToggleReaction, isSaved, onToggleSave, onMessage, onGuestComment,
}) {
  return (
    <div className="ui-post-actions">
      <ReactionButton
        isReacted={isReacted} reactionCount={reactionCount} onToggleReaction={onToggleReaction}
        className="ui-post-actions__item"
      />
      {onGuestComment ? (
        <button type="button" className="ui-post-actions__item" onClick={onGuestComment}>
          <Icon name="message-circle" size="md" />Bình luận
        </button>
      ) : (
        <PostLink id={postId} extraState={{ focusComment: true }} className="ui-post-actions__item">
          <Icon name="message-circle" size="md" />Bình luận
        </PostLink>
      )}
      {/* TODO(design): the design has no "saved" state; the icon is filled in yellow (ui-saved). */}
      <button
        type="button" aria-pressed={isSaved} onClick={onToggleSave}
        className={`ui-post-actions__item${isSaved ? ' ui-post-actions__item--saved ui-saved' : ''}`}
      >
        <Icon name="bookmark" size="md" />{isSaved ? 'Đã lưu' : 'Lưu'}
      </button>
      {onMessage && (
        <button type="button" className="ui-post-actions__item" onClick={onMessage}>
          <Icon name="message-square" size="md" />Nhắn tin
        </button>
      )}
    </div>
  );
}
