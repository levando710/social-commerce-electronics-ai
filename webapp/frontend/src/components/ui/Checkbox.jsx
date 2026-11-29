import Icon from './Icon.jsx';
import './controls.css';
import './Checkbox.css';

export default function Checkbox({ children, className = '', ...inputProps }) {
  return (
    <label className={`ui-control ui-checkbox ${className}`.trim()}>
      <input type="checkbox" className="ui-control__input" {...inputProps} />
      <span className="ui-checkbox__box" aria-hidden="true"><Icon name="check" size="xs" /></span>
      {children}
    </label>
  );
}
