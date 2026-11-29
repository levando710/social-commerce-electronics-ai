import { useEffect, useId, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import Icon from './Icon.jsx';
import IconButton from './IconButton.jsx';
import { useEscapeLayer, useScrollLock } from './overlay.js';
import './Modal.css';

/**
 * Dialog above the whole viewport. Closes on Escape, the close button and a click on the backdrop.
 * width: 480 | 520 | 540 | 560 | 640 | 820 | 1160. `icon` + iconTone ('ai' | 'danger') decorate the title.
 * `flush` removes the padding; `hideClose` drops the close button. Give `aria-label` or `labelledBy`
 * when there is no `title`.
 *
 * TODO(design): the design keeps the header visible above the backdrop; the backdrop covers the whole viewport here.
 */
export default function Modal({
  title, icon, iconTone = 'ai', onClose, width = 480, footer, flush = false, hideClose = false,
  className = '', labelledBy, 'aria-label': ariaLabel, children,
}) {
  const titleId = useId();
  const dialog = useRef(null);
  const pressedOnBackdrop = useRef(false);
  // Read during the first render, before anything inside the dialog can take the focus.
  const [opener] = useState(() => document.activeElement);

  useScrollLock();
  useEscapeLayer(onClose);

  useEffect(() => {
    if (!dialog.current.contains(document.activeElement)) dialog.current.focus();
    return () => { if (opener?.isConnected) opener.focus({ preventScroll: true }); };
  }, [opener]);

  const cls = ['ui-modal', `ui-modal--${width}`, flush && 'ui-modal--flush', className].filter(Boolean).join(' ');

  // Portal: the dialog must not inherit the styles of wherever its trigger lives. React still bubbles events
  // from a portal to the trigger's ancestors, hence the stopPropagation.
  return createPortal(
    <div
      className="ui-modal-overlay"
      onMouseDown={(e) => { pressedOnBackdrop.current = e.target === e.currentTarget; }}
      onClick={(e) => {
        e.stopPropagation();
        if (e.target === e.currentTarget && pressedOnBackdrop.current) onClose();
      }}
    >
      <div
        ref={dialog}
        className={cls}
        role="dialog"
        aria-modal="true"
        aria-labelledby={labelledBy || (title ? titleId : undefined)}
        aria-label={ariaLabel}
        tabIndex={-1}
      >
        {(title || !hideClose) && (
          <div className="ui-modal__header">
            {icon && (
              <span className={`ui-modal__icon ui-modal__icon--${iconTone}`}><Icon name={icon} size="md" /></span>
            )}
            <h2 className="ui-modal__title" id={titleId}>{title}</h2>
            {!hideClose && <IconButton icon="x" label="Đóng" size="sm" className="ui-modal__close" onClick={onClose} />}
          </div>
        )}
        {children}
        {footer && <div className="ui-modal__footer">{footer}</div>}
      </div>
    </div>,
    document.body,
  );
}
