import { CONDITIONS, money } from '../utils.js';
import { compressed } from '../images.js';
import PostLink from './post/PostLink.jsx';
import Icon from './ui/Icon.jsx';
import './AiProductCard.css';

/** A listing cited by the assistant ("Nguồn tham khảo"); `children` holds what was checked about it. */
export default function AiProductCard({ post, children }) {
  const thumbnail = post.thumbnailUrl || post.images?.[0]?.url;
  return (
    <article className="ui-source">
      <PostLink id={post.id} className="ui-source__card">
        <span className="ui-source__thumb">
          <Icon name="image" size="md" />
          {thumbnail && <img src={compressed(thumbnail)} alt="" loading="lazy" />}
        </span>
        <span className="ui-source__text">
          <span className="ui-source__title">{post.title}</span>
          <span className="ui-source__price">{money(post.price)}</span>
          <span className="ui-source__meta">
            {[`#P${post.id}`, CONDITIONS[post.condition], post.location].filter(Boolean).join(' · ')}
          </span>
        </span>
        <Icon name="chevron-right" size="sm" />
      </PostLink>
      {children}
    </article>
  );
}
