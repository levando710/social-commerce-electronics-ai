import { useId } from 'react';
import Button from './Button.jsx';
import Icon from './Icon.jsx';
import Modal from './Modal.jsx';
import './ConfirmDialog.css';

const DEFAULT_ICONS = { danger: 'alert-triangle', warning: 'alert-triangle', primary: 'check' };

/**
 * Yes/no dialog. tone: danger | warning | primary. `bullets` lists consequences.
 * The caller mounts it while the question is open; `busy` disables both buttons.
 */
export default function ConfirmDialog({
  tone = 'danger', icon, title, text, bullets, confirmLabel = 'Đồng ý', confirmIcon, cancelLabel = 'Hủy',
  onConfirm, onCancel, busy = false, centered = false, hideCancel = false,
  children,
}) {
  const titleId = useId();
  return (
    <Modal onClose={busy ? () => {} : onCancel} hideClose labelledBy={titleId} className={centered ? 'ui-confirm ui-confirm--centered' : 'ui-confirm'}>
      {/* TODO(design): state cards use a 64px circle; dialogs use 56px. */}
      <span className={`ui-confirm__icon ui-confirm__icon--${tone}`}>
        <Icon name={icon || DEFAULT_ICONS[tone]} size="lg" />
      </span>
      <h2 className="ui-confirm__title" id={titleId}>{title}</h2>
      {text && <p className="ui-confirm__text">{text}</p>}
      {bullets && (
        <ul className="ui-confirm__bullets">
          {bullets.map((b) => <li key={b}><Icon name="check" size="sm" />{b}</li>)}
        </ul>
      )}
      {children}
      <div className="ui-modal__footer">
        {!hideCancel && <Button variant="secondary" onClick={onCancel} disabled={busy}>{cancelLabel}</Button>}
        <Button variant={tone === 'danger' ? 'danger' : 'primary'} icon={confirmIcon} onClick={onConfirm} disabled={busy}>
          {confirmLabel}
        </Button>
      </div>
    </Modal>
  );
}
