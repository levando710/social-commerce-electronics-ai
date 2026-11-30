import Icon from './Icon.jsx';
import './EmptyState.css';

/** Centred "nothing here" block. tone: primary | warning; `actions` holds the buttons. */
export default function EmptyState({ icon, tone = 'primary', title, text, actions, className = '' }) {
  return (
    <div className={`ui-empty ${className}`.trim()}>
      {icon && (
        <span className={`ui-empty__icon ui-empty__icon--${tone}`}><Icon name={icon} size="lg" /></span>
      )}
      <h2 className="ui-empty__title">{title}</h2>
      {text && <p className="ui-empty__text">{text}</p>}
      {actions && <div className="ui-empty__actions">{actions}</div>}
    </div>
  );
}
