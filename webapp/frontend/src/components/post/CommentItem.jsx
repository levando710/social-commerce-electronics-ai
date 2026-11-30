import { Link } from 'react-router-dom';
import Avatar from '../ui/Avatar.jsx';
import './CommentItem.css';

/**
 * Bubble comment. `actions`: [{ label, onClick }] shown after the time. `editor` replaces the bubble;
 * `children` (replies) are indented under the comment.
 */
export default function CommentItem({ user, content, time, actions = [], editor, footer, children }) {
  return (
    <div className="ui-comment">
      <div className="ui-comment__row">
        <Link to={`/users/${user.id}`} className="ui-comment__avatar"><Avatar user={user} size={32} /></Link>
        <div className="ui-comment__main">
          {editor ?? (
            <div className="ui-comment__bubble">
              <Link to={`/users/${user.id}`} className="ui-comment__name">{user.fullName}</Link>
              <div className="ui-comment__content">{content}</div>
            </div>
          )}
          <div className="ui-comment__meta">
            <span>{time}</span>
            {actions.filter(Boolean).map((a) => (
              <button key={a.label} type="button" className="ui-comment__action" onClick={a.onClick}>{a.label}</button>
            ))}
          </div>
          {footer && <div className="ui-comment__meta">{footer}</div>}
        </div>
      </div>
      {children && <div className="ui-comment__replies">{children}</div>}
    </div>
  );
}
