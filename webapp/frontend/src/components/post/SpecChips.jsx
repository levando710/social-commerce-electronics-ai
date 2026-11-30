import { CONDITIONS } from '../../utils.js';
import SpecChip from '../ui/SpecChip.jsx';

/** Product facts of a post; a chip appears only when the response carries its data. */
export default function SpecChips({ post, className = '' }) {
  // TODO(backend): list responses (PostSummary) have no specs/conditionPercent, so CPU and RAM chips are hidden there.
  const specs = post.specs || {};
  const memory = [specs.ramGb && `${specs.ramGb}GB`, specs.storageGb && `${specs.storageGb}GB`].filter(Boolean);
  const condition = CONDITIONS[post.condition];
  const chips = [
    specs.cpu && { icon: 'cpu', text: specs.cpu },
    memory.length && { icon: 'database', text: memory.join(' · ') },
    condition && {
      icon: 'shield',
      text: post.conditionPercent != null ? `${condition} ${post.conditionPercent}%` : condition,
    },
    post.location && { icon: 'map-pin', text: post.location },
  ].filter(Boolean);
  if (!chips.length) return null;
  return (
    <div className={className}>
      {chips.map((c) => <SpecChip key={c.icon} icon={c.icon}>{c.text}</SpecChip>)}
    </div>
  );
}
