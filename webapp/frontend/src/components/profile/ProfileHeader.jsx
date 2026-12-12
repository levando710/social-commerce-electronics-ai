import { usePresence } from '../../context/RealtimeContext.jsx';
import { compressed } from '../../images.js';
import Avatar from '../ui/Avatar.jsx';
import Icon from '../ui/Icon.jsx';
import StatusBadge from '../ui/StatusBadge.jsx';
import Tabs from '../ui/Tabs.jsx';
import RatingStars from './RatingStars.jsx';
import './ProfileHeader.css';

/** Cover, avatar, name, numbers, the button row (`actions`) and the tabs of a profile page. */
export default function ProfileHeader({ profile, actions, tabs, tab, onTabChange }) {
  const presence = usePresence(profile.id);
  const rel = profile.relationship;
  return (
    <header className="ui-profile-head">
      <div className="ui-profile-head__cover">
        <Icon name="image" size="lg" />
        {profile.coverUrl && <img src={compressed(profile.coverUrl)} alt="" />}
      </div>
      <div className="ui-profile-head__inner">
        <div className="ui-profile-head__row">
          <Avatar user={profile} size={128} ring presence={!!presence?.online} wrapperClassName="ui-profile-head__avatar" />
          <div className="ui-profile-head__text">
            <h1 className="ui-profile-head__name">{profile.fullName}</h1>
            <div className="ui-profile-head__stats">
              <RatingStars value={profile.ratingAvg} />
              <strong>{Number(profile.ratingAvg).toFixed(1)} · {profile.ratingCount} đánh giá</strong>
              <span>· {profile.followerCount} người theo dõi</span>
              <span>· {profile.postCount} bài đăng</span>
            </div>
            {/* TODO(backend): PublicProfile has no join date, so "Tham gia …" is hidden. */}
            <div className="ui-profile-head__line">
              {rel?.isFriend && <StatusBadge tone="success">Bạn bè</StatusBadge>}
              {rel && !rel.isFriend && rel.isFollowedBy && <StatusBadge>Đang theo dõi bạn</StatusBadge>}
              {profile.location && <span>{profile.location}</span>}
            </div>
          </div>
          <div className="ui-profile-head__actions">{actions}</div>
        </div>
      </div>
      <div className="ui-profile-head__tabs">
        <div className="ui-profile-head__inner">
          <Tabs items={tabs} value={tab} onChange={onTabChange} label="Nội dung trang cá nhân" />
        </div>
      </div>
    </header>
  );
}
