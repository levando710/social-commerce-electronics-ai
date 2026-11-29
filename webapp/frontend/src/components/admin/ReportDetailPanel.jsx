import { useId, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { api } from '../../api/client.js';
import { useToast } from '../../context/ToastContext.jsx';
import { POST_STATUS, REPORT_REASONS, REPORT_STATUS, dateTime, money } from '../../utils.js';
import { ErrorBox, Loading, useLoad } from '../common.jsx';
import PostLink from '../post/PostLink.jsx';
import Alert from '../ui/Alert.jsx';
import Button from '../ui/Button.jsx';
import Card from '../ui/Card.jsx';
import Icon from '../ui/Icon.jsx';
import IconButton from '../ui/IconButton.jsx';
import KeyValueList from '../ui/KeyValueList.jsx';
import Radio from '../ui/Radio.jsx';
import TextArea from '../ui/TextArea.jsx';
import TextField from '../ui/TextField.jsx';
import { TARGETS } from './adminText.js';

/** Which actions the server accepts per target. 'REJECT' is the reject endpoint, not a resolve action. */
const ACTIONS = {
  POST: ['REJECT', 'NONE', 'HIDE_POST', 'LOCK_USER'],
  COMMENT: ['REJECT', 'NONE', 'DELETE_COMMENT', 'LOCK_USER'],
  USER: ['REJECT', 'NONE', 'LOCK_USER'],
  GROUP: ['REJECT', 'NONE', 'LOCK_GROUP'],
  MESSAGE: ['REJECT', 'NONE', 'DELETE_MESSAGE', 'LOCK_USER'],
};

const ACTION_LABELS = {
  REJECT: 'Bỏ qua',
  NONE: 'Đã xử lý, không thao tác thêm',
  HIDE_POST: 'Ẩn bài đăng',
  DELETE_COMMENT: 'Xóa bình luận',
  DELETE_MESSAGE: 'Gỡ tin nhắn',
  LOCK_USER: 'Khóa tài khoản',
  LOCK_GROUP: 'Khóa nhóm',
};
const LOCK_USER_LABEL = {
  POST: 'Khóa tài khoản người bán',
  COMMENT: 'Khóa tài khoản người bình luận',
  MESSAGE: 'Khóa tài khoản người gửi',
};

/** ADM-05/06 — the panel beside the report table (flow 09, screen 2). `onDone` closes it and reloads the list. */
export default function ReportDetailPanel({ id, onClose, onDone }) {
  const toast = useToast();
  const radioName = useId();
  const res = useLoad(() => api.get(`/admin/reports/${id}`), [id]);
  const [action, setAction] = useState('NONE');
  const [note, setNote] = useState('');
  const [lockedUntil, setLockedUntil] = useState('');
  const [busy, setBusy] = useState(false);
  const [taken, setTaken] = useState(false); // somebody else handled it first
  const r = res.data;

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      if (action === 'REJECT') await api.post(`/admin/reports/${id}/reject`, { note: note || null });
      else {
        await api.post(`/admin/reports/${id}/resolve`, {
          action, note: note || null, lockedUntil: action === 'LOCK_USER' && lockedUntil ? new Date(lockedUntil).toISOString() : null,
        });
      }
      toast.push('Đã xử lý báo cáo (các báo cáo trùng cũng được đóng)');
      onDone();
    } catch (err) {
      setBusy(false);
      if (err.code === 'REPORT_ALREADY_HANDLED') {
        setTaken(true);
        res.reload();
      } else toast.error(err);
    }
  };

  return (
    <Card variant="raised" as="aside" className="ui-report-panel" aria-label="Chi tiết báo cáo">
      <div className="ui-report-panel__head">
        <h2>Chi tiết báo cáo</h2>
        <IconButton icon="x" label="Đóng" size="sm" onClick={onClose} />
      </div>
      <ErrorBox error={res.error} />
      {!r && res.loading && <Loading />}
      {taken && (
        <>
          <Alert tone="warning" icon="refresh" title="Báo cáo này vừa được xử lý">
            {r?.handledBy && `Xử lý bởi ${r.handledBy.fullName} lúc ${dateTime(r.handledAt)}.`}
          </Alert>
          <Button variant="secondary" icon="refresh" block onClick={onDone}>Tải lại danh sách</Button>
        </>
      )}
      {r && !taken && (
        <form onSubmit={submit}>
          <Target type={r.targetType} target={r.target} />
          <KeyValueList items={[
            { label: 'Lý do', value: REPORT_REASONS[r.reason] },
            { label: 'Người báo cáo', value: <Link to={`/users/${r.reporter.id}`}>{r.reporter.fullName}</Link> },
            { label: 'Gửi lúc', value: dateTime(r.createdAt) },
            { label: 'Báo cáo khác', value: r.otherReportsOnTarget },
            ...(r.status !== 'PENDING' ? [{
              label: 'Trạng thái',
              value: `${REPORT_STATUS[r.status]?.label || r.status}${r.actionTaken && r.actionTaken !== 'NONE' ? ` · ${ACTION_LABELS[r.actionTaken]}` : ''}`,
            }] : []),
            ...(r.handledBy ? [{ label: 'Xử lý bởi', value: [r.handledBy.fullName, r.handledNote].filter(Boolean).join(' · ') }] : []),
          ]} />
          {r.description && <p className="ui-report-panel__quote">“{r.description}”</p>}
          {r.imageUrls.length > 0 && (
            <div className="ui-report-panel__images">
              {r.imageUrls.map((url, i) => (
                <a key={url} href={url} target="_blank" rel="noreferrer">
                  <Icon name="image" size="lg" />
                  <img src={url} alt={`Ảnh bằng chứng ${i + 1}`} />
                </a>
              ))}
            </div>
          )}
          {r.status === 'PENDING' && (
            <>
              <fieldset className="ui-report-panel__actions">
                <legend>Hành động</legend>
                {ACTIONS[r.targetType].map((a) => (
                  <Radio
                    key={a} name={radioName} value={a} checked={action === a} onChange={() => setAction(a)}
                    className={a === 'LOCK_USER' || a === 'LOCK_GROUP' ? 'ui-report-panel__danger' : ''}
                  >
                    {(a === 'LOCK_USER' && LOCK_USER_LABEL[r.targetType]) || ACTION_LABELS[a]}
                  </Radio>
                ))}
              </fieldset>
              {action === 'LOCK_USER' && (
                <TextField
                  type="datetime-local" label="Khóa đến" hint="Để trống = vô thời hạn"
                  value={lockedUntil} onChange={(e) => setLockedUntil(e.target.value)}
                />
              )}
              <TextArea label="Ghi chú nội bộ" maxLength={500} value={note} onChange={(e) => setNote(e.target.value)} />
              <Button type="submit" icon="check" block disabled={busy}>Xác nhận xử lý</Button>
            </>
          )}
        </form>
      )}
    </Card>
  );
}

/** The reported thing: a small preview with a way to open it. */
function Target({ type, target: t }) {
  const location = useLocation();
  if (!t) return null;
  const gone = t.deleted ? ' · đã xóa' : '';
  const view = (to, state) => <Button as={Link} to={to} state={state} variant="secondary" size="sm">Xem</Button>;
  const overlay = { background: location };
  const info = {
    POST: () => ({
      image: t.thumbnailUrl, title: t.title,
      sub: `${t.author?.fullName} · ${money(t.price)} · ${POST_STATUS[t.status] || t.status}${gone}`,
      action: view(`/posts/${t.id}`, overlay),
    }),
    COMMENT: () => ({
      title: `“${t.content}”`, sub: `Tác giả: ${t.author?.fullName}${gone}`,
      action: view(`/posts/${t.postId}`, overlay),
    }),
    USER: () => ({ title: t.fullName, sub: `${t.email} · ${t.status}`, action: view(`/users/${t.id}`) }),
    GROUP: () => ({
      title: t.name, sub: `Chủ nhóm: ${t.owner?.fullName} · ${t.privacy} · ${t.status}${t.deleted ? ' · đã giải tán' : ''}`,
      action: view(`/groups/${t.id}`),
    }),
    MESSAGE: () => ({
      image: t.imageUrl, title: t.content || t.type, sub: `Người gửi: ${t.sender?.fullName}${t.removed ? ' · đã gỡ' : ''}`,
    }),
  }[type]?.();
  if (!info) return null;
  return (
    <>
      <div className="ui-report-panel__target">
        <span className="ui-report-panel__thumb">
          <Icon name={info.image ? 'image' : TARGETS[type].icon} size="md" />
          {info.image && <img src={info.image} alt="" />}
        </span>
        <div>
          <strong>{info.title}</strong>
          <span>{info.sub}</span>
        </div>
        {info.action}
      </div>
      {type === 'COMMENT' && <p className="ui-note"><PostLink id={t.postId}>Bài #{t.postId}</PostLink></p>}
      {type === 'MESSAGE' && <Conversation target={t} />}
    </>
  );
}

/** The 5 messages before and after the reported one. */
function Conversation({ target: t }) {
  const context = t.context || [];
  const before = context.filter((m) => m.id < t.id);
  const after = context.filter((m) => m.id > t.id);
  const line = (m) => <li key={m.id}>#{m.senderId}: {m.content || m.type}</li>;
  return (
    <div className="ui-report-panel__context">
      <p className="ui-note">Chỉ hiển thị ±5 tin quanh tin bị báo cáo.</p>
      <ul>
        {before.map(line)}
        <li className="ui-report-panel__flagged">#{t.sender?.id}: {t.content || t.type}</li>
        {after.map(line)}
      </ul>
    </div>
  );
}
