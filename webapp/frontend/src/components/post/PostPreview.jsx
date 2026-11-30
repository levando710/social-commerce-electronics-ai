import { CONDITIONS, POST_STATUS, money } from '../../utils.js';
import Avatar from '../ui/Avatar.jsx';
import Icon from '../ui/Icon.jsx';
import KeyValueList from '../ui/KeyValueList.jsx';
import StatusBadge from '../ui/StatusBadge.jsx';
import './PostPreview.css';

const join = (parts) => parts.filter(Boolean).join(' · ');

/** How the post being written will look. Presentational and inert: the "Nhắn tin" pill is only a picture. */
export default function PostPreview({ form, image, status = 'AVAILABLE', audience, specs, user }) {
  const condition = join([CONDITIONS[form.condition], form.conditionPercent !== '' && `${form.conditionPercent}%`]);
  const setup = join([specs.cpu, specs.ramGb && `${specs.ramGb}GB`, specs.storageGb && `${specs.storageGb}GB`]);
  const screen = join([
    specs.screenInch && `${specs.screenInch} inch`,
    specs.batteryHealth != null && `Pin ${specs.batteryHealth}%`,
  ]);
  return (
    <section className="ui-post-preview" aria-label="Xem trước bài đăng">
      <div className="ui-post-preview__image">
        <Icon name="image" size="lg" />
        {image && <img src={image} alt="" />}
      </div>
      <div className="ui-post-preview__body">
        <p className="ui-post-preview__label">Xem trước</p>
        <h2 className={`ui-post-preview__title${form.title ? '' : ' ui-post-preview__title--empty'}`}>
          {form.title || 'Tiêu đề bài đăng'}
        </h2>
        <p className={`ui-post-preview__price${form.price === '' ? ' ui-post-preview__price--empty' : ''}`}>
          {form.price === '' ? 'Giá bán' : money(form.price)}
        </p>
        <div className="ui-post-preview__badges">
          <StatusBadge tone={status === 'AVAILABLE' ? 'success' : 'neutral'}>{POST_STATUS[status]}</StatusBadge>
          <StatusBadge>{audience}</StatusBadge>
        </div>
        <p className="ui-note">{join(['Đăng vài giây trước', form.location])}</p>
        <div className="ui-post-preview__specs">
          <h3 className="ui-post-preview__heading">Thông số</h3>
          <KeyValueList
            items={[
              { label: 'Tình trạng', value: condition },
              setup && { label: 'Cấu hình', value: setup },
              screen && { label: 'Màn hình', value: screen },
            ].filter(Boolean)}
          />
        </div>
        <div className="ui-post-preview__seller">
          <Avatar user={user} />
          <div className="ui-post-preview__who">
            <strong>{user.fullName}</strong>
            <span>{join([user.ratingAvg > 0 && `★ ${Number(user.ratingAvg).toFixed(1)}`, user.location])}</span>
          </div>
          <span className="ui-btn ui-btn--primary ui-btn--sm" aria-hidden="true">
            <Icon name="message-square" size="sm" />Nhắn tin
          </span>
        </div>
      </div>
    </section>
  );
}
