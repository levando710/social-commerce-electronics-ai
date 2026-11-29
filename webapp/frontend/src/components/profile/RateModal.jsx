import { useState } from 'react';
import { api } from '../../api/client.js';
import { useToast } from '../../context/ToastContext.jsx';
import { dateOnly } from '../../utils.js';
import { Loading, useLoad } from '../common.jsx';
import Alert from '../ui/Alert.jsx';
import Avatar from '../ui/Avatar.jsx';
import Button from '../ui/Button.jsx';
import Modal from '../ui/Modal.jsx';
import TextArea from '../ui/TextArea.jsx';
import RatingStars from './RatingStars.jsx';

// TODO(design): the design only words 4 stars ("Tốt"); the other four are ours.
const LABELS = ['', 'Rất tệ', 'Tệ', 'Bình thường', 'Tốt', 'Tuyệt vời'];

/** RATE-02..04: rate a person, or show, edit and delete my earlier rating. */
export default function RateModal({ person, onClose }) {
  const toast = useToast();
  const mine = useLoad(() => api.get(`/users/${person.id}/rating/me`).catch(() => null), [person.id]);
  const [editing, setEditing] = useState(false);
  const [stars, setStars] = useState(null);
  const [comment, setComment] = useState(null);
  const [busy, setBusy] = useState(false);
  const value = stars ?? mine.data?.stars ?? 0;
  const text = comment ?? mine.data?.comment ?? '';
  const existing = !!mine.data;

  const run = async (request, message) => {
    setBusy(true);
    try {
      await request();
      toast.push(message);
      onClose();
    } catch (e) {
      toast.error(e);
      setBusy(false);
    }
  };
  const submit = (e) => {
    e.preventDefault();
    run(() => api.put(`/users/${person.id}/rating`, { stars: value, comment: text || null }), 'Đã lưu đánh giá');
  };
  const remove = () => run(() => api.del(`/users/${person.id}/rating`), 'Đã xóa đánh giá');

  let body;
  if (mine.loading) {
    body = <Loading />;
  } else if (existing && !editing) {
    body = (
      <>
        <Alert tone="info" icon="star" title={`Bạn đã đánh giá ${mine.data.stars} sao`}>
          {mine.data.comment && `“${mine.data.comment}” · `}{dateOnly(mine.data.updatedAt)}
        </Alert>
        <div className="ui-modal__footer ui-rate__footer-left">
          <Button variant="secondary" icon="pencil" onClick={() => setEditing(true)}>Sửa đánh giá</Button>
          <Button variant="secondary" icon="trash" disabled={busy} onClick={remove}>Xóa</Button>
        </div>
      </>
    );
  } else {
    body = (
      <form onSubmit={submit}>
        <div className="ui-rate__person">
          <Avatar user={person} size={56} />
          <strong>{person.fullName}</strong>
        </div>
        <RatingStars value={value} onChange={setStars} />
        <p className={value ? 'ui-rate__label' : 'ui-rate__label ui-rate__label--missing'}>
          {value ? `${LABELS[value]} — ${value}/5 sao` : 'Vui lòng chọn từ 1 đến 5 sao.'}
        </p>
        <TextArea
          className="ui-rate__comment" maxLength={1000} rows={4} aria-label="Nhận xét" placeholder="Nhận xét của bạn…"
          value={text} onChange={(e) => setComment(e.target.value)}
        />
        <div className="ui-modal__footer">
          {existing && (
            <Button variant="ghost-danger" className="ui-modal__footer-start" disabled={busy} onClick={remove}>
              Xóa đánh giá
            </Button>
          )}
          <Button variant="secondary" onClick={onClose}>Hủy</Button>
          <Button type="submit" disabled={busy || !value}>Gửi đánh giá</Button>
        </div>
      </form>
    );
  }

  return (
    <Modal title={existing && !editing ? 'Đánh giá của bạn' : 'Đánh giá người bán'} width={520} onClose={onClose}>
      {body}
    </Modal>
  );
}
