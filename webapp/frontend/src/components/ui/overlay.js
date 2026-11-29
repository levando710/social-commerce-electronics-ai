// Shared behaviour of the overlays (Modal, PopoverMenu, the post overlay).
import { useEffect, useRef } from 'react';

let locks = 0;
let overflowBeforeLock = '';

/** Locks body scrolling while mounted. Counted, so stacked overlays can close in any order. */
export function useScrollLock(active = true) {
  useEffect(() => {
    if (!active) return undefined;
    if (locks === 0) {
      overflowBeforeLock = document.body.style.overflow;
      document.body.style.overflow = 'hidden';
    }
    locks += 1;
    return () => {
      locks -= 1;
      if (locks === 0) document.body.style.overflow = overflowBeforeLock;
    };
  }, [active]);
}

const layers = [];

function onKeyDown(e) {
  if (e.key !== 'Escape' || e.defaultPrevented || e.isComposing) return;
  layers[layers.length - 1]?.current?.();
}

/** Escape reaches only the overlay opened last. */
export function useEscapeLayer(onEscape, active = true) {
  const handler = useRef(onEscape);
  handler.current = onEscape;
  useEffect(() => {
    if (!active) return undefined;
    if (!layers.length) document.addEventListener('keydown', onKeyDown);
    layers.push(handler);
    return () => {
      layers.splice(layers.indexOf(handler), 1);
      if (!layers.length) document.removeEventListener('keydown', onKeyDown);
    };
  }, [active]);
}
