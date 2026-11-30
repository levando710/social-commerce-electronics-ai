import { useRef, useState } from 'react';
import { api } from '../../api/client.js';
import { useToast } from '../../context/ToastContext.jsx';
import FilePicker, { isAcceptedImage } from './FilePicker.jsx';
import Icon from './Icon.jsx';
import './UploadTiles.css';

const REJECTED = ['FILE_TOO_LARGE', 'UNSUPPORTED_FILE_TYPE'];

/**
 * Picked images as tiles plus the dashed "Thêm ảnh" tile (UPL-01). value = [{ url, thumbnailUrl }].
 * A refused file gets a red tile and an explanation until the next pick.
 * `compact` draws the square 88px tiles of the post form with a "+ n/max" tile; `invalid` marks it in red.
 */
export default function UploadTiles({ purpose, value, onChange, max, onBusyChange, compact = false, invalid = false }) {
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const [rejected, setRejected] = useState(null); // the message about the refused files

  // A tile can be removed while an upload is running.
  const current = useRef(value);
  current.current = value;

  const pick = async (files) => {
    const room = max - value.length;
    const good = files.filter(isAcceptedImage);
    const bad = files.find((f) => !isAcceptedImage(f));
    const limits = `Tối đa ${max} ảnh, định dạng JPG/PNG/WEBP.`;
    if (bad) setRejected(`Ảnh “${bad.name}” vượt quá 5 MB hoặc sai định dạng. ${limits}`);
    else if (good.length > room) setRejected(`Chỉ thêm được ${room} ảnh nữa. ${limits}`);
    else setRejected(null);
    if (!good.length) return;
    setBusy(true);
    onBusyChange?.(true);
    try {
      const uploaded = await api.upload(purpose, good.slice(0, room));
      onChange([...current.current, ...uploaded].slice(0, max));
    } catch (e) {
      if (REJECTED.includes(e.code)) setRejected(`${e.message}. ${limits}`);
      else toast.error(e);
    } finally {
      setBusy(false);
      onBusyChange?.(false);
    }
  };

  return (
    <>
      <div className={`ui-tiles${compact ? ' ui-tiles--compact' : ''}${invalid ? ' ui-tiles--invalid' : ''}`}>
        {value.map((img, i) => (
          <div className="ui-tiles__tile" key={img.url}>
            <Icon name="image" size="lg" />
            <img
              src={img.thumbnailUrl || img.url} alt={`Ảnh ${i + 1}`}
              onError={(e) => { e.currentTarget.style.visibility = 'hidden'; }}
            />
            <button
              type="button" className="ui-tiles__remove" aria-label={`Bỏ ảnh ${i + 1}`}
              onClick={() => { setRejected(null); onChange(value.filter((_, j) => j !== i)); }}
            >
              <Icon name="x" size="xs" />
            </button>
          </div>
        ))}
        {rejected && (
          <div className="ui-tiles__tile ui-tiles__tile--error"><Icon name="image" size="lg" /></div>
        )}
        {value.length < max && (
          <FilePicker onFiles={pick} multiple={max > 1}>
            {(open) => (
              <button
                type="button" className="ui-tiles__add" disabled={busy} onClick={open}
                aria-label={compact ? `Thêm ảnh (${value.length}/${max})` : undefined}
              >
                <Icon name={compact ? 'plus' : 'upload'} size="md" />
                {busy ? 'Đang tải…' : compact ? `${value.length}/${max}` : 'Thêm ảnh'}
              </button>
            )}
          </FilePicker>
        )}
      </div>
      {rejected && <p className="ui-tiles__error" role="alert">{rejected}</p>}
    </>
  );
}
