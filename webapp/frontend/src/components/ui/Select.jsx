import { forwardRef, useId } from 'react';
import Field from './Field.jsx';
import Icon from './Icon.jsx';
import './Select.css';

/** Native select. Pass `options` ([{ value, label, disabled }]) or <option> children. */
const Select = forwardRef(function Select(
  { label, options, error, hint, id, className, children, ...props },
  ref,
) {
  const autoId = useId();
  const inputId = id || autoId;
  const messageId = error || hint ? `${inputId}-message` : undefined;
  const box = ['ui-input-box ui-select', error && 'ui-input-box--error', props.disabled && 'ui-input-box--disabled']
    .filter(Boolean).join(' ');
  return (
    <Field label={label} htmlFor={inputId} error={error} hint={hint} messageId={messageId} className={className}>
      <div className={box}>
        <select
          ref={ref} id={inputId} className="ui-input ui-select__input"
          aria-invalid={error ? true : undefined} aria-describedby={messageId} {...props}
        >
          {options?.map((o) => <option key={o.value} value={o.value} disabled={o.disabled}>{o.label}</option>)}
          {children}
        </select>
        <Icon name="chevron-down" size="md" className="ui-select__chevron" />
      </div>
    </Field>
  );
});

export default Select;
