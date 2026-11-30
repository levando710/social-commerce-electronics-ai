import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../../api/client.js';
import { useToast } from '../../context/ToastContext.jsx';
import { invalidateLists } from '../../postStore.js';
import { useLoad } from '../common.jsx';
import Button from '../ui/Button.jsx';
import Card from '../ui/Card.jsx';
import ConfirmDialog from '../ui/ConfirmDialog.jsx';
import Modal from '../ui/Modal.jsx';
import Radio from '../ui/Radio.jsx';
import TextArea from '../ui/TextArea.jsx';
import TextField from '../ui/TextField.jsx';
import Toggle from '../ui/Toggle.jsx';
import CoverPicker from './CoverPicker.jsx';
import { PRIVACY } from './groupText.js';
import './GroupSettingsPanels.css';

function SettingRow({ title, sub, children }) {
  return (
    <div className="ui-setting">
      <div className="ui-setting__text">
        <strong>{title}</strong>
        <span>{sub}</span>
      </div>
      {children}
    </div>
  );
}

/** GRP-02/03/04/12/14 — the settings tab (flow 07, screen 6). */
export default function GroupSettingsPanels({ group, onChanged }) {
  const toast = useToast();
  const navigate = useNavigate();
  const [info, setInfo] = useState({ name: group.name, description: group.description || '' });
  const [cover, setCover] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [dialog, setDialog] = useState(null); // 'public' | 'bans' | 'transfer' | 'dissolve'
  const [busy, setBusy] = useState(false);
  const isOwner = group.myRole === 'OWNER';
  const isPrivate = group.privacy === 'PRIVATE';
  const close = () => setDialog(null);

  const act = async (fn, msg) => {
    setBusy(true);
    try {
      await fn();
      toast.push(msg);
      onChanged();
      return true;
    } catch (e) {
      toast.error(e);
      return false;
    } finally {
      setBusy(false);
    }
  };

  const settings = (body, msg) => act(() => api.patch(`/groups/${group.id}/settings`, body), msg);

  const save = (e) => {
    e.preventDefault();
    act(() => api.put(`/groups/${group.id}`, { ...info, coverUrl: cover?.url || group.coverUrl }), 'Đã lưu thông tin nhóm');
  };

  const dissolve = async () => {
    setBusy(true);
    try {
      await api.del(`/groups/${group.id}`);
      invalidateLists();
      toast.push('Đã giải tán nhóm');
      navigate('/groups');
    } catch (e) {
      toast.error(e);
      setBusy(false);
      close();
    }
  };

  return (
    <div className="ui-group-panels">
      <Card variant="raised" as="form" className="ui-group-panel" onSubmit={save}>
        <h2>Thông tin nhóm</h2>
        <TextField label="Tên nhóm" required maxLength={100} value={info.name}
          onChange={(e) => setInfo({ ...info, name: e.target.value })} />
        <TextArea label="Mô tả" maxLength={1000} value={info.description}
          onChange={(e) => setInfo({ ...info, description: e.target.value })} />
        <div className="ui-group-panel__actions">
          {cover && <img className="ui-group-panel__cover" src={cover.thumbnailUrl || cover.url} alt="Ảnh bìa mới" />}
          <CoverPicker onChange={setCover} onBusyChange={setUploading}>
            {(open, loading) => (
              <Button variant="secondary" size="sm" icon="camera" onClick={open} disabled={loading}>
                {loading ? 'Đang tải ảnh…' : 'Đổi ảnh bìa'}
              </Button>
            )}
          </CoverPicker>
          <Button type="submit" size="sm" disabled={busy || uploading}>Lưu</Button>
        </div>
      </Card>

      <Card variant="raised" className="ui-group-panel">
        <h2>Quyền riêng tư & duyệt thành viên</h2>
        <SettingRow
          title={`Quyền riêng tư: ${PRIVACY[group.privacy]}`}
          sub={isPrivate ? 'Chuyển sang Công khai để ai cũng xem được bài' : 'Chuyển sang Riêng tư để chỉ thành viên xem được bài'}
        >
          <Button
            variant="secondary" size="sm" icon={isPrivate ? 'globe' : 'lock'} disabled={busy}
            onClick={() => (isPrivate ? setDialog('public') : settings({ privacy: 'PRIVATE', confirm: false }, 'Đã đổi quyền riêng tư'))}
          >
            {isPrivate ? 'Chuyển sang công khai' : 'Chuyển sang riêng tư'}
          </Button>
        </SettingRow>
        <SettingRow
          title="Tự động duyệt thành viên"
          sub={group.autoApprove ? 'Yêu cầu tham gia được chấp nhận ngay' : 'Quản trị viên duyệt từng yêu cầu'}
        >
          <Toggle
            aria-label="Tự động duyệt thành viên" checked={group.autoApprove} disabled={busy}
            onChange={() => settings({ autoApprove: !group.autoApprove }, 'Đã đổi cách duyệt')}
          />
        </SettingRow>
        {/* TODO(backend): no API lists the banned members, so the count of the design is hidden. */}
        <SettingRow title="Thành viên bị cấm" sub="Người bị cấm không thể gửi yêu cầu tham gia">
          <Button variant="secondary" size="sm" onClick={() => setDialog('bans')}>Quản lý</Button>
        </SettingRow>
      </Card>

      {isOwner && (
        <Card variant="raised" className="ui-group-panel ui-group-panel--danger">
          <h2>Chủ nhóm</h2>
          <SettingRow title="Chuyển quyền sở hữu" sub="Chọn một quản trị viên làm chủ nhóm mới">
            <Button variant="secondary" size="sm" onClick={() => setDialog('transfer')}>Chuyển quyền</Button>
          </SettingRow>
          <SettingRow title="Giải tán nhóm" sub="Xóa nhóm và toàn bộ bài đăng trong nhóm">
            <Button variant="danger" size="sm" icon="trash" onClick={() => setDialog('dissolve')}>Giải tán nhóm</Button>
          </SettingRow>
        </Card>
      )}

      {dialog === 'public' && (
        <ConfirmDialog
          tone="warning" icon="globe" title="Chuyển nhóm sang Công khai?"
          text="Toàn bộ bài cũ trong nhóm sẽ hiển thị với mọi người, kể cả khách."
          confirmLabel="Chuyển sang công khai" busy={busy} onCancel={close}
          onConfirm={async () => { await settings({ privacy: 'PUBLIC', confirm: true }, 'Đã đổi quyền riêng tư'); close(); }}
        />
      )}
      {dialog === 'dissolve' && (
        <ConfirmDialog
          icon="trash" title={`Giải tán nhóm “${group.name}”?`}
          text="Nhóm và toàn bộ bài đăng trong nhóm sẽ bị xóa. Không thể hoàn tác."
          confirmLabel="Giải tán nhóm" busy={busy} onCancel={close} onConfirm={dissolve}
        />
      )}
      {dialog === 'bans' && <BansModal groupId={group.id} act={act} busy={busy} onClose={close} />}
      {dialog === 'transfer' && <TransferModal groupId={group.id} act={act} busy={busy} onClose={close} />}
    </div>
  );
}

/** TODO(backend): without a list of banned members, unbanning still takes the user id. */
function BansModal({ groupId, act, busy, onClose }) {
  const [userId, setUserId] = useState('');
  const submit = async (e) => {
    e.preventDefault();
    if (await act(() => api.del(`/groups/${groupId}/bans/${userId}`), 'Đã bỏ cấm')) onClose();
  };
  return (
    <Modal title="Thành viên bị cấm" onClose={onClose}>
      <form onSubmit={submit}>
        <TextField
          label="ID người dùng" type="number" min="1" required value={userId}
          hint="Nhập ID của người cần bỏ cấm (số trên đường dẫn trang cá nhân)."
          onChange={(e) => setUserId(e.target.value)}
        />
        <div className="ui-modal__footer">
          <Button variant="secondary" onClick={onClose}>Hủy</Button>
          <Button type="submit" disabled={busy || !userId}>Bỏ cấm</Button>
        </div>
      </form>
    </Modal>
  );
}

function TransferModal({ groupId, act, busy, onClose }) {
  const admins = useLoad(() => api.get(`/groups/${groupId}/members`, { role: 'ADMIN', size: 50 }), [groupId]);
  const [picked, setPicked] = useState(null);
  const submit = async (e) => {
    e.preventDefault();
    if (await act(() => api.post(`/groups/${groupId}/transfer-ownership`, { newOwnerId: picked }), 'Đã chuyển quyền sở hữu')) onClose();
  };
  const items = admins.data?.items;
  return (
    <Modal title="Chuyển quyền sở hữu" onClose={onClose}>
      <form onSubmit={submit}>
        <p className="ui-note">Chỉ chuyển được cho một quản trị viên của nhóm. Bạn sẽ trở thành quản trị viên.</p>
        <div className="ui-group-transfer">
          {admins.loading && <p className="ui-note">Đang tải…</p>}
          {items?.length === 0 && <p className="ui-note">Nhóm chưa có quản trị viên. Hãy nâng một thành viên trước.</p>}
          {items?.map((m) => (
            <Radio key={m.user.id} name="new-owner" checked={picked === m.user.id} onChange={() => setPicked(m.user.id)}>
              {m.user.fullName}
            </Radio>
          ))}
        </div>
        <div className="ui-modal__footer">
          <Button variant="secondary" onClick={onClose}>Hủy</Button>
          <Button type="submit" disabled={busy || !picked}>Chuyển quyền</Button>
        </div>
      </form>
    </Modal>
  );
}
