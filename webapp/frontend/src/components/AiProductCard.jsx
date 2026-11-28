import { CONDITIONS, money } from '../utils.js';
import { PostLink } from './FeedPost.jsx';

export default function AiProductCard({ post, children }) {
  const thumbnail = post.thumbnailUrl || post.images?.[0]?.url;
  return (
    <article className="card post-card ai-product">
      {thumbnail && <img className="thumb" src={thumbnail} alt="" loading="lazy" />}
      <div className="body">
        <PostLink id={post.id} className="title">{post.title}</PostLink>
        <div className="row">
          <span className="price">{money(post.price)}</span>
          {CONDITIONS[post.condition] && <span className="tag">{CONDITIONS[post.condition]}</span>}
        </div>
        {post.location && <div className="muted">{post.location}</div>}
        {children}
      </div>
    </article>
  );
}
