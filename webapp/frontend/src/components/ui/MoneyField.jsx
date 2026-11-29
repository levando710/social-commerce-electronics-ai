import { useLayoutEffect, useRef } from 'react';
import TextField from './TextField.jsx';

const digitsOf = (value) => String(value ?? '').replace(/\D/g, '');

/**
 * TextField for an amount in VND: shows "16.200.000", hands the plain digits to onValue.
 * The caret stays after the same digit while the dots move.
 */
export default function MoneyField({ value, onValue, inputRef, ...props }) {
  const own = useRef(null);
  const ref = inputRef || own;
  const caret = useRef(null);
  const digits = digitsOf(value);
  const shown = digits ? Number(digits).toLocaleString('vi-VN') : '';

  useLayoutEffect(() => {
    if (caret.current === null || !ref.current) return;
    let left = caret.current;
    let at = 0;
    while (at < shown.length && left > 0) {
      if (/\d/.test(shown[at])) left -= 1;
      at += 1;
    }
    ref.current.setSelectionRange(at, at);
    caret.current = null;
  });

  return (
    <TextField
      ref={ref} inputMode="numeric" autoComplete="off" value={shown}
      onChange={(e) => {
        caret.current = digitsOf(e.target.value.slice(0, e.target.selectionStart)).length;
        onValue(digitsOf(e.target.value).slice(0, 11));
      }}
      {...props}
    />
  );
}
