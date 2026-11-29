import { Link } from 'react-router-dom';
import Avatar from '../ui/Avatar.jsx';
import Button from '../ui/Button.jsx';
import IconButton from '../ui/IconButton.jsx';
import PopoverMenu from '../ui/PopoverMenu.jsx';
import StatusBadge from '../ui/StatusBadge.jsx';
import { ROLE, ROLE_TONE } from './groupText.js';
import './MemberRow.css';

const joinedMonth = (iso) => {
  const d = new Date(iso);
  return `${String(d.getMonth() + 1).padStart(2, '0')}/${d.getFullYear()}`;
};

/**
 * One member and the actions the viewer may take (flow 07, screen 5 and its state).
 * viewer: 'OWNER' | 'ADMIN' | null (not a manager).
 */
export default function MemberRow({ member, isSelf, viewer, onPromote, onDemote, onTransfer, onRemove, onBan }) {
  const { user, role } = member;
  let actions = null;
  if (isSelf) {
    actions = <span className="ui-member__self">Bạn</span>;
  } else if (viewer && role === 'MEMBER') {
    actions = (
      <>
        <Button variant="soft" size="sm" onClick={onPromote}>↑ Quản trị viên</Button>
        <Button variant="secondary" size="sm" onClick={onRemove}>Xóa</Button>
        <Button variant="danger" size="sm" onClick={onBan}>Cấm</Button>
      </>
    );
  } else if (viewer === 'OWNER' && role === 'ADMIN') {
    actions = (
      <>
        <Button variant="secondary" size="sm" onClick={onDemote}>↓ Thành viên</Button>
        <Button variant="secondary" size="sm" onClick={onTransfer}>Chuyển quyền chủ nhóm</Button>
        {/* TODO(design): the design has no remove / ban for an administrator; the owner may still do both. */}
        <PopoverMenu
          label="Thao tác khác"
          items={[
            { id: 'remove', label: 'Xóa khỏi nhóm', icon: 'user-x', onSelect: onRemove },
            { id: 'ban', label: 'Cấm khỏi nhóm', icon: 'ban', danger: true, onSelect: onBan },
          ]}
          trigger={(props) => <IconButton icon="more-horizontal" label="Thao tác khác" size="sm" {...props} />}
        />
      </>
    );
  } else if (viewer === 'ADMIN') {
    actions = (
      <>
        <Button variant="secondary" size="sm" disabled>Xóa</Button>
        <Button variant="danger" size="sm" disabled>Cấm</Button>
      </>
    );
  }
  return (
    <li className="ui-member">
      <Link to={`/users/${user.id}`} aria-hidden="true" tabIndex={-1}><Avatar user={user} /></Link>
      <div className="ui-member__text">
        <div className="ui-member__line">
          <Link to={`/users/${user.id}`} className="ui-member__name">{user.fullName}</Link>
          <StatusBadge tone={ROLE_TONE[role]}>{ROLE[role]}</StatusBadge>
        </div>
        <div className="ui-member__sub">Tham gia {joinedMonth(member.joinedAt)}</div>
      </div>
      {actions && <div className="ui-member__actions">{actions}</div>}
    </li>
  );
}
