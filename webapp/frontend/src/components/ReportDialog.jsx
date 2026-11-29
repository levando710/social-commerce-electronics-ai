import { useState } from 'react';
import { api } from '../api/client.js';
import { useToast } from '../context/ToastContext.jsx';
import { REPORT_REASONS, REPORT_TARGETS } from '../utils.js';
import Alert from './ui/Alert.jsx';
import Button from './ui/Button.jsx';
import Icon from './ui/Icon.jsx';
import Modal from './ui/Modal.jsx';
import Radio from './ui/Radio.jsx';
import TextArea from './ui/TextArea.jsx';
import UploadTiles from './ui/UploadTiles.jsx';
import './ReportDialog.css';

const MAX_IMAGES = 2;

/**
 * RPT-01 — báo cáo vi phạm cho mọi loại đối tượng.
 * `preview` ({ image, title, sub }) shows what is being reported.
 */
export default function ReportDialog({ targetType, targetId, preview, onClose }) {
  const toast = useToast();
  const [reason, setReason] = useState('SCAM');
  const [description, setDescription] = useState('');
  const [images, setImages] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [busy, setBusy] = useState(false);
  // TODO(backend): nothing tells beforehand that this was already reported; the refusal does.
  const [pending, setPending] = useState(false);
  const name = REPORT_TARGETS[targetType] || 'nội dung';

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      await api.post('/reports', { targetType, targetId, reason, description, imageUrls: images.map((i) => i.url) });
      toast.push('Đã gửi báo cáo, quản trị viên sẽ xem xét');
      onClose();
    } catch (err) {
      if (err.code === 'REPORT_ALREADY_PENDING') setPending(true);
      else toast.error(err);
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal title={`Báo cáo ${name}`} width={540} onClose={onClose}>
      <form className="ui-report" onSubmit={submit}>
        {pending && (
          <Alert tone="warning" icon="clock" title={`Bạn đã báo cáo ${name} này`} className="ui-report__alert">
            Báo cáo trước đang chờ quản trị viên xử lý.
          </Alert>
        )}
        {preview && (
          <div className="ui-report__preview">
            <span className="ui-report__thumb">
              <Icon name="image" size="md" />
              {preview.image && <img src={preview.image} alt="" />}
            </span>
            <div className="ui-report__preview-text">
              <div className="ui-report__preview-title">{preview.title}</div>
              {preview.sub && <div className="ui-report__preview-sub">{preview.sub}</div>}
            </div>
          </div>
        )}
        <fieldset className="ui-report__reasons">
          <legend className="ui-report__label">Lý do báo cáo</legend>
          {Object.entries(REPORT_REASONS).map(([code, label]) => (
            <Radio key={code} name="reason" value={code} checked={reason === code} onChange={() => setReason(code)}>
              {label}
            </Radio>
          ))}
        </fieldset>
        <TextArea label="Mô tả chi tiết" maxLength={1000} value={description} onChange={(e) => setDescription(e.target.value)} />
        <div className="ui-report__images-head">
          <span className="ui-report__label">Ảnh bằng chứng</span>
          <span className="ui-note">{images.length}/{MAX_IMAGES}</span>
        </div>
        <UploadTiles
          purpose="REPORT" value={images} onChange={setImages} max={MAX_IMAGES} onBusyChange={setUploading}
        />
        <div className="ui-modal__footer">
          <Button variant="secondary" onClick={onClose}>Hủy</Button>
          <Button type="submit" variant="danger" icon="flag" disabled={busy || uploading || pending}>Gửi báo cáo</Button>
        </div>
      </form>
    </Modal>
  );
}
