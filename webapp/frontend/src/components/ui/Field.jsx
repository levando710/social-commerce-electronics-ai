import './Field.css';

/** Label + control + error/hint line. Used by TextField, TextArea, Select and the legacy common#Field. */
export default function Field({ label, htmlFor, error, hint, messageId, className = '', children }) {
  return (
    <div className={`ui-field field ${className}`.trim()}>
      {label && <label className="ui-field__label" htmlFor={htmlFor}>{label}</label>}
      {children}
      {error
        ? <div className="ui-field__error" id={messageId} role="alert">{error}</div>
        : hint && <div className="ui-field__hint" id={messageId}>{hint}</div>}
    </div>
  );
}
