import { compressed } from '../../images.js';
import Icon from '../ui/Icon.jsx';
import PostLink from './PostLink.jsx';
import './PhotoGrid.css';

/**
 * One image: full width. Two: two columns. Three or more: one large + two small, the last one
 * showing "+n" for the rest. Each cell opens the post at that image.
 * TODO(design): the one- and two-image layouts are not in the design.
 */
export default function PhotoGrid({ post }) {
  const images = post.images?.length ? post.images
    : post.thumbnailUrl ? [{ url: post.thumbnailUrl, thumbnailUrl: post.thumbnailUrl }] : [];
  if (!images.length) return null;
  const total = Math.max(post.imageCount || 0, images.length);
  const shown = images.slice(0, 3);
  const more = total - shown.length;
  return (
    <div className={`ui-photo-grid ui-photo-grid--${shown.length}`}>
      {shown.map((im, i) => (
        <PostLink
          key={im.url} id={post.id} extraState={{ imageIndex: i }} className="ui-photo-grid__cell"
          aria-label={`Xem ảnh ${i + 1} của bài ${post.title}`}
        >
          {!(more > 0 && i === shown.length - 1) && <Icon name="image" size="lg" />}
          {/* The original for the large cells, the thumbnail for the small ones. The thumbnail shows behind the
              original until it has loaded. */}
          <img
            src={compressed(shown.length === 1 || i === 0 ? im.url : im.thumbnailUrl || im.url)} alt="" loading="lazy"
            style={im.thumbnailUrl ? { backgroundImage: `url("${compressed(im.thumbnailUrl)}")` } : undefined}
            onError={(e) => { e.currentTarget.style.visibility = 'hidden'; }}
          />
          {/* TODO(design): the design draws "+n" on an empty tile; over a real photo it needs the dark layer. */}
          {more > 0 && i === shown.length - 1 && (
            <span className="ui-photo-grid__more"><Icon name="image" size="lg" />+{more}</span>
          )}
        </PostLink>
      ))}
    </div>
  );
}
