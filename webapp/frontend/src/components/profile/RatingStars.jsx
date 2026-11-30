import Icon from '../ui/Icon.jsx';
import './Rating.css';

const STARS = [1, 2, 3, 4, 5];

const star = (filled) => (
  <span className={`ui-star${filled ? ' ui-star--on' : ''}`}><Icon name={filled ? 'star-filled' : 'star'} size="sm" /></span>
);

/**
 * Five stars. Read-only by default (rounded value); with `onChange` it is a radio group
 * (value 0 = nothing chosen yet).
 */
export default function RatingStars({ value, onChange, className = '' }) {
  const rounded = Math.round(Number(value) || 0);
  if (!onChange) {
    return (
      <span className={`ui-stars ${className}`.trim()} role="img" aria-label={`${rounded} trên 5 sao`}>
        {STARS.map((n) => <span key={n}>{star(n <= rounded)}</span>)}
      </span>
    );
  }
  return (
    <div className={`ui-stars ui-stars--input ${className}`.trim()} role="radiogroup" aria-label="Số sao">
      {STARS.map((n) => (
        <label key={n} className="ui-stars__choice">
          <input
            type="radio" name="stars" className="ui-control__input" checked={rounded === n} aria-label={`${n} sao`}
            onChange={() => onChange(n)}
          />
          {star(n <= rounded)}
        </label>
      ))}
    </div>
  );
}
