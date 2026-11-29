import { useEffect, useState } from 'react';
import Alert from '../ui/Alert.jsx';
import Button from '../ui/Button.jsx';
import FilePicker, { isAcceptedImage } from '../ui/FilePicker.jsx';
import Icon from '../ui/Icon.jsx';
import KeyValueList from '../ui/KeyValueList.jsx';
import Modal from '../ui/Modal.jsx';
import StatusBadge from '../ui/StatusBadge.jsx';
import './OcrScanModal.css';

/**
 * "Quét thông số từ ảnh" (flow 04, screen 1). Only mounted when FEATURES.ocr is on.
 * TODO(backend): there is no OCR API. `recognize(file)` must resolve to [{ key, label, value }];
 * `onFill(rows)` receives them. Nothing is recognised until such a function is passed in.
 */
export default function OcrScanModal({ recognize, onFill, onClose }) {
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [rows, setRows] = useState(null);

  useEffect(() => {
    if (!file) return undefined;
    const url = URL.createObjectURL(file);
    setPreview(url);
    setRows(null);
    let active = true;
    Promise.resolve(recognize?.(file) ?? []).then((r) => active && setRows(r), () => active && setRows([]));
    return () => { active = false; URL.revokeObjectURL(url); };
  }, [file, recognize]);

  const pick = (files) => { if (isAcceptedImage(files[0])) setFile(files[0]); };

  return (
    <Modal title="Quét thông số từ ảnh" icon="scan" iconTone="ai" width={820} onClose={onClose}>
      <p className="ui-ocr__intro">Tải ảnh màn hình “Giới thiệu máy”, nhãn dán hoặc tem hộp để tự điền thông số.</p>
      <div className="ui-ocr">
        <div className="ui-ocr__image">
          {preview ? <img src={preview} alt="Ảnh đang quét" /> : <Icon name="scan" size="lg" />}
        </div>
        <div>
          {rows?.length > 0 && (
            <>
              <h3 className="ui-ocr__heading">Thông số nhận diện được</h3>
              <KeyValueList
                className="ui-ocr__rows"
                items={rows.map((r) => ({ label: r.label, value: <>{r.value}<StatusBadge tone="ai">AI</StatusBadge></> }))}
              />
            </>
          )}
          {rows?.length === 0 && (
            <Alert tone="warning" icon="scan" title="Không nhận diện được thông số">
              Hãy chụp rõ màn hình “Giới thiệu máy” hoặc tem hộp, hoặc tự nhập thông số.
            </Alert>
          )}
        </div>
      </div>
      <div className="ui-modal__footer">
        <FilePicker onFiles={pick}>
          {(open) => (
            <Button variant="secondary" icon="image" className="ui-modal__footer-start" onClick={open}>
              {file ? 'Chọn ảnh khác' : 'Chọn ảnh'}
            </Button>
          )}
        </FilePicker>
        <Button variant="secondary" onClick={onClose}>Hủy</Button>
        <Button variant="ai" icon="sparkles" disabled={!rows?.length} onClick={() => onFill(rows)}>Điền vào biểu mẫu</Button>
      </div>
    </Modal>
  );
}
