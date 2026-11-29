import Icon from './Icon.jsx';
import './controls.css';
import './Radio.css';
import './RadioCard.css';

/** A radio rendered as a card: icon, title, description and the radio dot on the right. */
export default function RadioCard({ icon, title, description, className = '', ...inputProps }) {
  return (
    <label className={`ui-control ui-radio-card ${className}`.trim()}>
      {icon && <Icon name={icon} size="md" className="ui-radio-card__icon" />}
      <span className="ui-radio-card__text">
        <span className="ui-radio-card__title">{title}</span>
        {description && <span className="ui-radio-card__description">{description}</span>}
      </span>
      <input type="radio" className="ui-control__input" {...inputProps} />
      <span className="ui-radio__dot" aria-hidden="true" />
    </label>
  );
}
