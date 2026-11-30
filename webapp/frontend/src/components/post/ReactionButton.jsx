import { useId, useState } from 'react';
import Icon from '../ui/Icon.jsx';
import './ReactionButton.css';

/**
 * Single heart with its count. Presentational: see useToggleReaction.
 * `compact` is the round version of the post detail. TODO(design): the design has no reaction (Q9);
 * the count is left out while it is 0.
 */
export default function ReactionButton({ isReacted, reactionCount, onToggleReaction, compact = false, className = '' }) {
  // Only a click by this viewer plays the effect, not a heart that was already there.
  const [pop, setPop] = useState(false);
  const countId = useId();
  const cls = ['ui-reaction', compact && 'ui-reaction--compact', isReacted && 'ui-reaction--active', className]
    .filter(Boolean).join(' ');
  return (
    <button
      type="button" className={cls} aria-pressed={isReacted}
      aria-label={isReacted ? 'Bỏ thích' : 'Thích bài viết'}
      title={isReacted ? 'Bỏ thích' : 'Thích bài viết'}
      aria-describedby={reactionCount > 0 ? countId : undefined}
      onClick={() => { setPop(!isReacted); onToggleReaction(); }}
    >
      <span
        className={`ui-reaction__icon${pop && isReacted ? ' ui-reaction__icon--pop' : ''}`}
        onAnimationEnd={() => setPop(false)}
      >
        <Icon name={isReacted ? 'heart-filled' : 'heart'} size="md" />
      </span>
      {reactionCount > 0 && <span id={countId}>{reactionCount.toLocaleString('vi-VN')}</span>}
    </button>
  );
}
