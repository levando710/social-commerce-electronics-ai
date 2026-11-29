import './controls.css';
import './Radio.css';

export default function Radio({ children, className = '', ...inputProps }) {
  return (
    <label className={`ui-control ui-radio ${className}`.trim()}>
      <input type="radio" className="ui-control__input" {...inputProps} />
      <span className="ui-radio__dot" aria-hidden="true" />
      {children}
    </label>
  );
}
