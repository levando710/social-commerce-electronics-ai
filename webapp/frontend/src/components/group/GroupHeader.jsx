import { compressed } from '../../images.js';
import Avatar from '../ui/Avatar.jsx';
import Icon from '../ui/Icon.jsx';
import Tabs from '../ui/Tabs.jsx';
import { PRIVACY, compactCount } from './groupText.js';
import './GroupHeader.css';

/**
 * Cover, name, privacy line, member strip, actions and tabs of a group page (flow 07, screens 3–6).
 * `tall` is the discussion cover.
 */
export default function GroupHeader({ group, faces, actions, tall, tabs, tab, onTab }) {
  return (
    <header className="ui-group-header">
      <div className={`ui-group-header__cover${tall ? ' ui-group-header__cover--tall' : ''}`}>
        {group.coverUrl ? <img src={compressed(group.coverUrl)} alt="" /> : <Icon name="users" size="lg" />}
      </div>
      <div className="ui-group-header__info">
        <div className="ui-group-header__text">
          <h1>{group.name}</h1>
          <p>
            <Icon name={group.privacy === 'PRIVATE' ? 'lock' : 'globe'} size="sm" />
            Nhóm {PRIVACY[group.privacy]} · {compactCount(group.memberCount)} thành viên
          </p>
          {faces?.length > 0 && (
            <div className="ui-group-header__faces" aria-hidden="true">
              {faces.map((m) => <Avatar key={m.user.id} user={m.user} size={32} />)}
            </div>
          )}
        </div>
        <div className="ui-group-header__actions">{actions}</div>
      </div>
      <Tabs className="ui-group-header__tabs" label="Mục của nhóm" items={tabs} value={tab} onChange={onTab} />
    </header>
  );
}
