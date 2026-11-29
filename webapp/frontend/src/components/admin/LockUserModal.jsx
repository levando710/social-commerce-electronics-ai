import { useState } from 'react';
import { api } from '../../api/client.js';
import { useToast } from '../../context/ToastContext.jsx';
import Alert from '../ui/Alert.jsx';
import Button from '../ui/Button.jsx';
import Modal from '../ui/Modal.jsx';
import Select from '../ui/Select.jsx';
import TextArea from '../ui/TextArea.jsx';
import TextField from '../ui/TextField.jsx';

const DURATIONS = [['', 'Vô thời hạn'], ['1', '1 ngày'], ['7', '7 ngày'], ['30', '30 ngày']];

/** ADM-02 — locking one account (flow 09, screen 3). */
export default function LockUserModal({ user, onClose, onLocked }) {
  const toast = useToast();
  const [reason, setReason] = useState('');
  const [until, setUntil] = useState(''); // YYYY-MM-DD; wins over the duration
  const [days, setDays] = useState('');
  const [busy, setBusy] = useState(false);
  const today = new Date().toLocaleDateString('sv-SE');

  const lockedUntil = () => {
    if (until) return new Date(`${until}T23:59:59`).toISOString();
    return days ? new Date(Date.now() + Number(days) * 86400_000).toISOString() : null;
  };

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      await api.patch(`/admin/users/${user.id}/lock`, { locked: true, reason: reason.trim(), lockedUntil: lockedUntil() });
      toast.push('Đã khóa tài khoản');
      onLocked();
    } catch (err) {
      toast.error(err);
      setBusy(false);
    }
  };

  return (
    <Modal title={`Khóa tài khoản ${user.fullName}`} icon="lock" iconTone="danger" onClose={onClose}>
      <form onSubmit={submit}>
        <TextArea label="Lý do" size="lg" required maxLength={500} value={reason} onChange={(e) => setReason(e.target.value)} />
        <div className="ui-admin-pair">
          <TextField
            type="date" label="Khóa đến" min={today} value={until}
            onChange={(e) => { setUntil(e.target.value); setDays(''); }}
          />
          <Select label="Hoặc" value={until ? 'date' : days} onChange={(e) => { setDays(e.target.value); setUntil(''); }}>
            {until && <option value="date">Đến ngày đã chọn</option>}
            {DURATIONS.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </Select>
        </div>
        <Alert tone="warning">Tài khoản sẽ bị đăng xuất mọi thiết bị và các bài đang bán bị ẩn.</Alert>
        <div className="ui-modal__footer">
          <Button variant="secondary" onClick={onClose}>Hủy</Button>
          <Button type="submit" variant="danger" icon="lock" disabled={busy || !reason.trim()}>Khóa tài khoản</Button>
        </div>
      </form>
    </Modal>
  );
}
