import { compressed } from '../../images.js';
import Icon from './Icon.jsx';
import './GroupAvatar.css';

/** Square group picture (cover thumbnail); falls back to the "users" icon. */
export default function GroupAvatar({ group, size = 36, className = '' }) {
  const style = { '--ui-group-avatar-size': `${size}px` };
  const cls = `ui-group-avatar ${className}`.trim();
  if (group?.coverUrl) return <img className={cls} style={style} src={compressed(group.coverUrl)} alt="" />;
  return (
    <span className={cls} style={style}>
      <Icon name="users" size={size >= 56 ? 'lg' : 'md'} />
    </span>
  );
}
