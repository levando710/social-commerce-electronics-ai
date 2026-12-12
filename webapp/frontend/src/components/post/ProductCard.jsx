import { Link } from 'react-router-dom';
import { compressed } from '../../images.js';
import Icon from '../ui/Icon.jsx';
import './ProductCard.css';

/**
 * Grid card of one product. Its width follows the grid it is placed in.
 * `as` / `to` choose the link (router Link by default).
 */
export default function ProductCard({ image, badge, price, title, meta, as: Tag = Link, ...linkProps }) {
  return (
    <Tag className="ui-product" {...linkProps}>
      <span className="ui-product__image">
        <Icon name="image" size="lg" />
        {image && <img src={compressed(image)} alt="" loading="lazy" onError={(e) => { e.currentTarget.style.visibility = 'hidden'; }} />}
        {badge && <span className="ui-product__badge">{badge}</span>}
      </span>
      <span className="ui-product__price">{price}</span>
      <span className="ui-product__title">{title}</span>
      {meta && <span className="ui-product__meta">{meta}</span>}
    </Tag>
  );
}
