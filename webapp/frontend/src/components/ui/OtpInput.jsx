import { useRef } from 'react';
import './OtpInput.css';

/** One box per digit; `value` is the digit string, `onChange` receives the new string. */
export default function OtpInput({
  value = '', onChange, length = 6, error = false, disabled = false, autoFocus = false, label = 'Mã OTP',
}) {
  const boxes = useRef([]);
  const focus = (i) => boxes.current[Math.max(0, Math.min(length - 1, i))]?.focus();

  /** Writes the typed (or pasted, or auto-filled) digits starting at box i. */
  const write = (i, text) => {
    const digits = text.replace(/\D/g, '');
    if (!digits) return;
    const start = Math.min(i, value.length);
    const next = (value.slice(0, start) + digits + value.slice(start + digits.length)).slice(0, length);
    onChange(next);
    focus(start + digits.length);
  };

  const onKeyDown = (i) => (e) => {
    if (e.key === 'Backspace') {
      e.preventDefault();
      const at = value[i] !== undefined ? i : value.length - 1;
      if (at < 0) return;
      onChange(value.slice(0, at) + value.slice(at + 1));
      focus(at);
    } else if (e.key === 'ArrowLeft') {
      e.preventDefault();
      focus(i - 1);
    } else if (e.key === 'ArrowRight') {
      e.preventDefault();
      focus(i + 1);
    }
  };

  return (
    <div className={`ui-otp ${error ? 'ui-otp--error' : ''}`.trim()} role="group" aria-label={label}>
      {Array.from({ length }, (_, i) => (
        <input
          key={i}
          ref={(el) => { boxes.current[i] = el; }}
          className="ui-otp__box"
          inputMode="numeric"
          autoComplete={i === 0 ? 'one-time-code' : 'off'}
          aria-label={`${label}, chữ số ${i + 1}`}
          aria-invalid={error ? true : undefined}
          autoFocus={autoFocus && i === 0}
          disabled={disabled}
          value={value[i] || ''}
          onChange={(e) => {
            // A filled box receives "old + new"; keep only what was just typed.
            const typed = e.target.value;
            write(i, value[i] && typed.length === 2 ? typed.replace(value[i], '') : typed);
          }}
          onPaste={(e) => { e.preventDefault(); write(0, e.clipboardData.getData('text')); }}
          onKeyDown={onKeyDown(i)}
          onFocus={(e) => e.target.select()}
        />
      ))}
    </div>
  );
}
