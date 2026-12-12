import { compressed } from '../../images.js';
import './Avatar.css';

/**
 * size: 24 | 32 | 40 | 56 | 128. `presence` (boolean) wraps the avatar and shows the online dot when true.
 * `ring` adds the white ring used over profile covers.
 */
export default function Avatar({
  user, size = 40, presence, ring = false, className = '', wrapperClassName = '',
}) {
  const cls = ['ui-avatar', `ui-avatar--${size}`, ring && 'ui-avatar--ring', className].filter(Boolean).join(' ');
  const face = user?.avatarUrl
    ? <img className={cls} src={compressed(user.avatarUrl)} alt="" />
    : <span className={cls}>{(user?.fullName || '?').trim().charAt(0).toUpperCase()}</span>;
  if (presence === undefined) return face;
  return (
    <span className={`ui-avatar-wrap ${wrapperClassName}`.trim()}>
      {face}
      {presence && <span className="ui-avatar__presence" title="Đang hoạt động" />}
    </span>
  );
}
