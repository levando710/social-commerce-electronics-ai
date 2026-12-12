import { compressed } from '../../images.js';
import Icon from '../ui/Icon.jsx';
import './ListingRow.css';

/**
 * Horizontal row of a listing (saved posts, my posts): thumbnail, title, price, meta, side line, actions.
 * `title` may be a link; `badge` follows the title; `menu` is the "..." button beside the actions.
 * `inline` puts the actions side by side, vertically centred (my posts).
 * TODO(design): the saved screen draws a broken thumbnail strip; 120x90 is used for both screens.
 */
export default function ListingRow({ image, title, badge, price, meta, note, actions, menu, inline = false }) {
  return (
    <article className={`ui-listing${inline ? ' ui-listing--inline' : ''}`}>
      <span className="ui-listing__thumb">
        <Icon name="image" size="lg" />
        {image && <img src={compressed(image)} alt="" loading="lazy" onError={(e) => { e.currentTarget.style.visibility = 'hidden'; }} />}
      </span>
      <div className="ui-listing__text">
        <div className="ui-listing__title">{title}{badge}</div>
        <div className="ui-listing__price">{price}</div>
        {meta && <div className="ui-listing__meta">{meta}</div>}
        {note && <div className="ui-listing__note">{note}</div>}
      </div>
      {actions && <div className="ui-listing__actions">{actions}</div>}
      {menu && <div className="ui-listing__menu">{menu}</div>}
    </article>
  );
}
