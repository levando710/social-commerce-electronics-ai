import './controls.css';
import './Toggle.css';

/** On/off switch. Pass `label` (visible text) or `aria-label`. */
export default function Toggle({ label, className = '', 'aria-label': ariaLabel, ...inputProps }) {
  return (
    <label className={`ui-control ui-toggle ${className}`.trim()}>
      <input type="checkbox" role="switch" className="ui-control__input" aria-label={ariaLabel} {...inputProps} />
      <span className="ui-toggle__track" aria-hidden="true" />
      {label}
    </label>
  );
}
