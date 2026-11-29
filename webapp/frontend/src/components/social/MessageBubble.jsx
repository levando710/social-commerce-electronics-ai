import './MessageBubble.css';

/**
 * Speech bubble of the chat and of the assistant. `mine` is the primary one on the right;
 * `tail` squares off the corner next to the avatar (chat); `muted` is for removed or expired messages.
 */
export default function MessageBubble({
  mine = false, tail = false, muted = false, as: Tag = 'div', className = '', children, ...rest
}) {
  const cls = ['ui-bubble', mine ? 'ui-bubble--mine' : 'ui-bubble--theirs', tail && 'ui-bubble--tail',
    muted && 'ui-bubble--muted', className].filter(Boolean).join(' ');
  return <Tag className={cls} {...rest}>{children}</Tag>;
}
