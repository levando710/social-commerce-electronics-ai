import { useState } from 'react';
import { api } from '../../api/client.js';
import { useAuth } from '../../context/AuthContext.jsx';
import { useToast } from '../../context/ToastContext.jsx';
import { invalidateLists } from '../../postStore.js';
import { fieldErrors } from '../auth/password.js';
import Alert from '../ui/Alert.jsx';
import Avatar from '../ui/Avatar.jsx';
import Button from '../ui/Button.jsx';
import FilePicker, { isAcceptedImage } from '../ui/FilePicker.jsx';
import Icon from '../ui/Icon.jsx';
import TextArea from '../ui/TextArea.jsx';
import TextField from '../ui/TextField.jsx';
import './ProfileForm.css';

const IMAGE_ERRORS = ['FILE_TOO_LARGE', 'UNSUPPORTED_FILE_TYPE'];
const IMAGE_ERROR_TEXT = 'Chỉ hỗ trợ JPG, PNG, WEBP, dung lượng tối đa 5 MB.';

/**
 * Edit my profile (USER-01, USER-02): cover, avatar and fields, saved together.
 * Used inside the edit modal and the settings page. `onSaved` runs after a successful save.
 */
export default function ProfileForm({ onCancel, onSaved }) {
  const { user, reload } = useAuth();
  const toast = useToast();
  const initial = () => ({
    fullName: user.fullName, bio: user.bio || '', phone: user.phone || '', location: user.location || '',
  });
  const [form, setForm] = useState(initial);
  const [images, setImages] = useState({}); // { avatarUrl, coverUrl } picked but not saved yet
  const [errors, setErrors] = useState({});
  const [imageError, setImageError] = useState('');
  const [uploading, setUploading] = useState('');
  const [busy, setBusy] = useState(false);

  const set = (key) => (e) => {
    setForm((f) => ({ ...f, [key]: e.target.value }));
    setErrors((old) => ({ ...old, [key]: undefined }));
  };

  const upload = (key, purpose) => async ([file]) => {
    if (!isAcceptedImage(file)) return setImageError(IMAGE_ERROR_TEXT);
    setImageError('');
    setUploading(key);
    try {
      const [uploaded] = await api.upload(purpose, [file]);
      setImages((old) => ({ ...old, [key]: uploaded.url }));
    } catch (e) {
      if (IMAGE_ERRORS.includes(e.code)) setImageError(IMAGE_ERROR_TEXT);
      else toast.error(e);
    } finally {
      setUploading('');
    }
  };

  const nameMissing = !form.fullName.trim();

  const save = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      await api.put('/users/me', {
        ...form, bio: form.bio || null, phone: form.phone || null, location: form.location || null,
      });
      if (images.avatarUrl || images.coverUrl) await api.patch('/users/me/images', images);
      invalidateLists();
      await reload();
      setImages({});
      toast.push('Đã lưu hồ sơ');
      onSaved?.();
    } catch (err) {
      if (err.code === 'VALIDATION_ERROR' && err.details.length) setErrors(fieldErrors(err));
      else toast.error(err);
    } finally {
      setBusy(false);
    }
  };

  const cancel = () => {
    setForm(initial());
    setImages({});
    setErrors({});
    setImageError('');
    onCancel?.();
  };

  const cover = images.coverUrl || user.coverUrl;
  return (
    <form className="ui-profile-form" onSubmit={save} noValidate>
      <div className="ui-profile-form__cover">
        {cover ? <img src={cover} alt="Ảnh bìa" /> : <Icon name="image" size="lg" />}
        <FilePicker onFiles={upload('coverUrl', 'COVER')}>
          {(open) => (
            <Button variant="secondary" size="sm" icon="camera" disabled={!!uploading} onClick={open}>
              {uploading === 'coverUrl' ? 'Đang tải…' : 'Đổi ảnh bìa'}
            </Button>
          )}
        </FilePicker>
      </div>
      <div className="ui-profile-form__avatar">
        <Avatar user={{ ...user, avatarUrl: images.avatarUrl || user.avatarUrl }} size={128} />
        <div>
          <div className="ui-profile-form__avatar-title">Ảnh đại diện</div>
          <div className="ui-profile-form__avatar-hint">JPG, PNG, WEBP · tối đa 5 MB</div>
          <FilePicker onFiles={upload('avatarUrl', 'AVATAR')}>
            {(open) => (
              <Button variant="soft" size="sm" icon="upload" disabled={!!uploading} onClick={open}>
                {uploading === 'avatarUrl' ? 'Đang tải…' : 'Tải ảnh lên'}
              </Button>
            )}
          </FilePicker>
        </div>
      </div>
      {imageError && (
        <Alert tone="danger" icon="image" title="Không thể tải ảnh lên" className="ui-profile-form__alert">
          {imageError}
        </Alert>
      )}
      <TextField
        label="Họ và tên" maxLength={100} value={form.fullName} onChange={set('fullName')}
        error={nameMissing ? 'Vui lòng nhập họ tên.' : errors.fullName}
      />
      <TextArea label="Giới thiệu" size="lg" maxLength={500} value={form.bio} onChange={set('bio')} error={errors.bio} />
      <div className="ui-profile-form__pair">
        <TextField
          label="Số điện thoại" type="tel" maxLength={20} value={form.phone} onChange={set('phone')} error={errors.phone}
        />
        <TextField
          label="Khu vực" icon="map-pin" maxLength={100} value={form.location} onChange={set('location')}
          error={errors.location}
        />
      </div>
      <TextField label="Email" value={user.email} readOnly />
      <div className="ui-modal__footer">
        <Button variant="secondary" onClick={cancel}>Hủy</Button>
        <Button type="submit" disabled={busy || !!uploading || nameMissing}>{busy ? 'Đang lưu…' : 'Lưu thay đổi'}</Button>
      </div>
    </form>
  );
}
