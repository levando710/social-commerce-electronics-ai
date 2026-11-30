import ConfirmDialog from '../ui/ConfirmDialog.jsx';

const CONSEQUENCES = [
  'Hai bên sẽ không thấy bài đăng, bình luận và trang cá nhân của nhau.',
  'Không thể nhắn tin hay đánh giá nhau.',
  'Theo dõi giữa hai người sẽ bị hủy.',
];

/** The question before BLK-01. */
export default function BlockConfirmDialog({ name, busy, onConfirm, onCancel }) {
  return (
    <ConfirmDialog
      icon="ban" title={`Chặn ${name}?`} bullets={CONSEQUENCES} confirmLabel="Chặn" confirmIcon="ban"
      busy={busy} onConfirm={onConfirm} onCancel={onCancel}
    />
  );
}
