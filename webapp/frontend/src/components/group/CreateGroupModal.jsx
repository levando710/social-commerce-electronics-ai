import { useId, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../../api/client.js';
import { useToast } from '../../context/ToastContext.jsx';
import Button from '../ui/Button.jsx';
import Icon from '../ui/Icon.jsx';
import Modal from '../ui/Modal.jsx';
import RadioCard from '../ui/RadioCard.jsx';
import TextArea from '../ui/TextArea.jsx';
import TextField from '../ui/TextField.jsx';
import Toggle from '../ui/Toggle.jsx';
import CoverPicker from './CoverPicker.jsx';
import './CreateGroupModal.css';

/** GRP-01 (flow 07, screen 2). */
export default function CreateGroupModal({ onClose }) {
  const toast = useToast();
  const navigate = useNavigate();
  const radioName = useId();
  const [form, setForm] = useState({ name: '', description: '', privacy: 'PUBLIC' });
  // null = follow the privacy, as the server does when nothing is sent.
  const [autoApprove, setAutoApprove] = useState(null);
  const [cover, setCover] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [touched, setTouched] = useState(false);
  const [busy, setBusy] = useState(false);
  const auto = autoApprove ?? form.privacy === 'PUBLIC';
  const missing = !form.name.trim();

  const submit = async (e) => {
    e.preventDefault();
    if (missing) {
      setTouched(true);
      return;
    }
    setBusy(true);
    try {
      const g = await api.post('/groups', { ...form, coverUrl: cover?.url, autoApprove: auto });
      navigate(`/groups/${g.id}`);
    } catch (err) {
      toast.error(err);
      setBusy(false);
    }
  };

  return (
    <Modal title="Tạo nhóm" width={560} onClose={onClose}>
      <form className="ui-create-group" onSubmit={submit} noValidate>
        <TextField
          label="Tên nhóm" required maxLength={100} value={form.name}
          error={touched && missing ? 'Vui lòng nhập tên nhóm.' : undefined}
          onChange={(e) => { setTouched(true); setForm({ ...form, name: e.target.value }); }}
        />
        <TextArea
          label="Mô tả" size="lg" maxLength={1000} value={form.description}
          onChange={(e) => setForm({ ...form, description: e.target.value })}
        />
        <CoverPicker onChange={setCover} onBusyChange={setUploading}>
          {(open, loading) => (
            <button type="button" className="ui-create-group__cover" onClick={open} disabled={loading}>
              {cover && <img src={cover.thumbnailUrl || cover.url} alt="" />}
              <span>
                <Icon name="image" size="md" />
                {loading ? 'Đang tải ảnh…' : cover ? 'Đổi ảnh bìa nhóm' : 'Tải ảnh bìa nhóm'}
              </span>
            </button>
          )}
        </CoverPicker>
        <fieldset className="ui-create-group__privacy">
          <legend>Quyền riêng tư</legend>
          <RadioCard
            name={radioName} icon="globe" title="Công khai" description="Ai cũng xem được thành viên và bài đăng"
            checked={form.privacy === 'PUBLIC'} onChange={() => setForm({ ...form, privacy: 'PUBLIC' })}
          />
          <RadioCard
            name={radioName} icon="lock" title="Riêng tư"
            description="Chỉ thành viên xem được bài; người ngoài thấy tên và mô tả"
            checked={form.privacy === 'PRIVATE'} onChange={() => setForm({ ...form, privacy: 'PRIVATE' })}
          />
        </fieldset>
        <div className="ui-create-group__approve">
          <div>
            <strong>Tự động duyệt thành viên</strong>
            <span>Tắt để quản trị viên duyệt từng yêu cầu</span>
          </div>
          <Toggle aria-label="Tự động duyệt thành viên" checked={auto} onChange={(e) => setAutoApprove(e.target.checked)} />
        </div>
        <div className="ui-modal__footer">
          <Button variant="secondary" onClick={onClose}>Hủy</Button>
          <Button type="submit" disabled={busy || uploading || (touched && missing)}>Tạo nhóm</Button>
        </div>
      </form>
    </Modal>
  );
}
