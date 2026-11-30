import { forwardRef, useId } from 'react';
import Field from './Field.jsx';
import Icon from './Icon.jsx';

/** Single-line input. `icon` is shown on the left; a readOnly field shows a lock. */
const TextField = forwardRef(function TextField(
  { label, icon, error, hint, id, readOnly, className, type = 'text', ...inputProps },
  ref,
) {
  const autoId = useId();
  const inputId = id || autoId;
  const messageId = error || hint ? `${inputId}-message` : undefined;
  const leftIcon = icon || (readOnly ? 'lock' : null);
  const box = ['ui-input-box', error && 'ui-input-box--error', inputProps.disabled && 'ui-input-box--disabled']
    .filter(Boolean).join(' ');
  return (
    <Field label={label} htmlFor={inputId} error={error} hint={hint} messageId={messageId} className={className}>
      <div className={box}>
        {leftIcon && <Icon name={leftIcon} size="md" />}
        <input
          ref={ref} id={inputId} type={type} className="ui-input" readOnly={readOnly}
          aria-invalid={error ? true : undefined} aria-describedby={messageId} {...inputProps}
        />
      </div>
    </Field>
  );
});

export default TextField;
