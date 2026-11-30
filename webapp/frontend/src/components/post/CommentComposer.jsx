import Avatar from '../ui/Avatar.jsx';
import Icon from '../ui/Icon.jsx';
import './CommentComposer.css';

/** Pill input with a send button. */
export default function CommentComposer({
  user, value, onChange, onSubmit, placeholder = 'Viết bình luận…', autoFocus = false,
}) {
  // TODO(backend): the design has an image button; comments cannot carry images, so it is hidden.
  return (
    <form className="ui-comment-composer" onSubmit={onSubmit}>
      <Avatar user={user} size={32} />
      <input
        className="ui-comment-composer__input" autoFocus={autoFocus} placeholder={placeholder} aria-label={placeholder}
        maxLength={1000} value={value} onChange={(e) => onChange(e.target.value)}
      />
      <button type="submit" className="ui-comment-composer__send" aria-label="Gửi" title="Gửi" disabled={!value.trim()}>
        <Icon name="send" size="md" />
      </button>
    </form>
  );
}
