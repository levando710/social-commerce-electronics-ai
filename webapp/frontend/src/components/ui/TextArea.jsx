import { forwardRef, useId } from 'react';
import Field from './Field.jsx';
import './TextArea.css';

/** size: md (min 67px, report form) | lg (min 83px, profile form). */
const TextArea = forwardRef(function TextArea(
  { label, error, hint, id, size = 'md', className, rows = 1, ...props },
  ref,
) {
  const autoId = useId();
  const inputId = id || autoId;
  const messageId = error || hint ? `${inputId}-message` : undefined;
  return (
    <Field label={label} htmlFor={inputId} error={error} hint={hint} messageId={messageId} className={className}>
      <textarea
        ref={ref} id={inputId} rows={rows}
        className={`ui-textarea ui-textarea--${size} ${error ? 'ui-textarea--error' : ''}`.trim()}
        aria-invalid={error ? true : undefined} aria-describedby={messageId} {...props}
      />
    </Field>
  );
});

export default TextArea;
