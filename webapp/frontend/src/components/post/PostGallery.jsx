import { useState } from 'react';
import { compressed } from '../../images.js';
import Icon from '../ui/Icon.jsx';
import './PostGallery.css';

const hide = (e) => { e.currentTarget.style.visibility = 'hidden'; };

/** Dark media column of the post detail: counter, large photo, thumbnails. `onClose` adds the close button. */
export default function PostGallery({ images, initial = 0, title, onClose }) {
  const [index, setIndex] = useState(initial);
  const current = images[index] ? index : 0;
  return (
    <div className="ui-gallery">
      <div className="ui-gallery__bar">
        <span>{images.length > 0 && `${current + 1} / ${images.length}`}</span>
        {onClose && (
          <button type="button" className="ui-gallery__close" aria-label="Đóng" title="Đóng (Esc)" onClick={onClose}>
            <Icon name="x" size="md" />
          </button>
        )}
      </div>
      <div className="ui-gallery__main">
        <Icon name="image" size="lg" />
        {images[current] && <img key={images[current].url} src={compressed(images[current].url)} alt={title} onError={hide} />}
      </div>
      {images.length > 1 && (
        <div className="ui-gallery__thumbs">
          {images.map((im, i) => (
            <button
              key={im.url} type="button" aria-label={`Xem ảnh ${i + 1}`} aria-pressed={i === current}
              className={`ui-gallery__thumb${i === current ? ' ui-gallery__thumb--active' : ''}`}
              onClick={() => setIndex(i)}
            >
              <Icon name="image" size="sm" />
              <img src={compressed(im.url)} alt="" loading="lazy" onError={hide} />
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
