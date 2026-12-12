import { money } from '../../utils.js';
import { compressed } from '../../images.js';
import PostLink from '../post/PostLink.jsx';
import Button from '../ui/Button.jsx';
import Icon from '../ui/Icon.jsx';
import './PostContextCard.css';

/** The listing a conversation is about. */
export default function PostContextCard({ post }) {
  return (
    <div className="ui-context">
      <span className="ui-context__thumb">
        <Icon name="image" size="md" />
        {post.thumbnailUrl && <img src={compressed(post.thumbnailUrl)} alt="" />}
      </span>
      <div className="ui-context__text">
        <span className="ui-context__label">Đang hỏi về</span>
        <span className="ui-context__title">{post.title}</span>
        <span className="ui-context__price">{money(post.price)}</span>
      </div>
      <Button as={PostLink} id={post.id} variant="secondary" size="sm">Xem bài</Button>
    </div>
  );
}
