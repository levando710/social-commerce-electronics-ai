import { useEffect, useId, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import Icon from './Icon.jsx';
import { useEscapeLayer } from './overlay.js';
import './PopoverMenu.css';

/**
 * Menu below and right-aligned to its trigger.
 * trigger: (props, open) => element; spread the props onto a button.
 * items: [{ id, label, icon, lead, sub, danger, disabled, to, onSelect }] — falsy entries are skipped;
 * `lead` replaces the icon (e.g. an avatar), `to` makes the item a router link.
 */
export default function PopoverMenu({ trigger, items, label, className = '' }) {
  const [open, setOpen] = useState(false);
  const root = useRef(null);
  const menu = useRef(null);
  const menuId = useId();
  const entries = () => [...(menu.current?.querySelectorAll('[role="menuitem"]:not(:disabled)') || [])];

  const close = (restoreFocus) => {
    setOpen(false);
    if (restoreFocus) root.current?.querySelector('[aria-haspopup="menu"]')?.focus();
  };

  useEscapeLayer(() => close(true), open);

  useEffect(() => {
    if (!open) return undefined;
    entries()[0]?.focus({ preventScroll: true });
    const onPointerDown = (e) => { if (!root.current.contains(e.target)) setOpen(false); };
    document.addEventListener('pointerdown', onPointerDown);
    return () => document.removeEventListener('pointerdown', onPointerDown);
  }, [open]);

  const onKeyDown = (e) => {
    if (e.key === 'Tab') { setOpen(false); return; }
    const list = entries();
    const i = list.indexOf(document.activeElement);
    const to = {
      ArrowDown: (i + 1) % list.length,
      ArrowUp: (i - 1 + list.length) % list.length,
      Home: 0,
      End: list.length - 1,
    }[e.key];
    if (to === undefined) return;
    e.preventDefault();
    list[to]?.focus();
  };

  return (
    <span className={`ui-popover ${className}`.trim()} ref={root}>
      {trigger({
        'aria-haspopup': 'menu',
        'aria-expanded': open,
        'aria-controls': open ? menuId : undefined,
        onClick: () => setOpen((o) => !o),
      }, open)}
      {open && (
        <div className="ui-popover__menu" id={menuId} ref={menu} role="menu" aria-label={label} onKeyDown={onKeyDown}>
          {items.filter(Boolean).map((item) => {
            const Tag = item.to ? Link : 'button';
            return (
              <Tag
                key={item.id}
                {...(item.to ? { to: item.to } : { type: 'button', disabled: item.disabled })}
                role="menuitem"
                tabIndex={-1}
                className={`ui-popover__item ${item.danger ? 'ui-popover__item--danger' : ''}`.trim()}
                onClick={() => {
                  // Focus returns to the trigger first, so that a dialog opened by the item can give it back.
                  close(!item.to);
                  item.onSelect?.();
                }}
              >
                {item.lead ?? (item.icon && <Icon name={item.icon} size="md" />)}
                <span className="ui-popover__text">
                  {item.label}
                  {item.sub && <span className="ui-popover__sub">{item.sub}</span>}
                </span>
              </Tag>
            );
          })}
        </div>
      )}
    </span>
  );
}
