import { Fragment, useCallback, useState } from 'react';
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom';
import { api } from '../api/client.js';
import { Avatar, ErrorBox, Loading, ReportButton, invalidateLists, useLoad } from '../components/common.jsx';
import Comments from '../components/Comments.jsx';
import { useEscapeLayer, useScrollLock } from '../components/ui/overlay.js';
import { PostHead, ShareButton, useMessageSeller } from '../components/FeedPost.jsx';
import { useAuth } from '../context/AuthContext.jsx';
import { useToast } from '../context/ToastContext.jsx';
import { usePostState } from '../hooks/usePostState.js';
import { useToggleReaction } from '../hooks/useToggleReaction.js';
import ReactionButton from '../components/post/ReactionButton.jsx';
import { patchPost } from '../postStore.js';
import Icon from '../components/ui/Icon.jsx';
import { SPEC_FIELDS, SPEC_LABELS } from '../specs.js';
import { CONDITIONS, CONNECTIVITY, POST_STATUS, money, timeAgo, dateTime } from '../utils.js';

/** Các thông số có giá trị, theo thứ tự của form ngành hàng đó; khóa lạ đứng cuối. */
function orderedSpecs(specs, categorySlug) {
  const order = (SPEC_FIELDS[categorySlug] || []).map((f) => f.key);
  const rank = (key) => (order.includes(key) ? order.indexOf(key) : order.length);
  return Object.entries(specs || {}).filter(([, v]) => v !== null && v !== '').sort(([a], [b]) => rank(a) - rank(b));
}

function labelFor(key, categorySlug) {
  return (SPEC_FIELDS[categorySlug] || []).find((f) => f.key === key)?.label || SPEC_LABELS[key] || key;
}

/** Đánh dấu đã bán; nếu có người từng nhắn về bài thì cho chọn người mua (không bắt buộc). */
function MarkSold({ postId, act }) {
  const [candidates, setCandidates] = useState(null);
  const [buyerId, setBuyerId] = useState('');
  const sell = (id) => act(async () => {
    await api.patch(`/posts/${postId}/status`, { status: 'SOLD', buyerId: id ? Number(id) : null });
    setCandidates(null);
  }, 'Đã đánh dấu đã bán');
  const toast = useToast();
  // Không đi qua `act` khi chỉ hỏi danh sách: `act` tải lại bài và sẽ xóa mất hộp chọn vừa mở.
  const start = async () => {
    try {
      const found = await api.get(`/posts/${postId}/buyer-candidates`);
      if (found.length) setCandidates(found);
      else await sell('');
    } catch (e) {
      toast.error(e);
    }
  };
  if (!candidates) return <button className="secondary small" onClick={start}>→ {POST_STATUS.SOLD}</button>;
  return (
    <span className="row" style={{ gap: 8 }}>
      <label style={{ fontSize: 13 }}>
        Bán cho ai?{' '}
        <select value={buyerId} onChange={(e) => setBuyerId(e.target.value)} style={{ width: 'auto' }}>
          <option value="">Không ghi nhận</option>
          {candidates.map((c) => <option key={c.id} value={c.id}>{c.fullName}</option>)}
        </select>
      </label>
      <button className="small" onClick={() => sell(buyerId)}>Xác nhận đã bán</button>
      <button className="ghost small" onClick={() => setCandidates(null)}>Hủy</button>
    </span>
  );
}

function specValue(key, value) {
  if (key === 'connectivity') return CONNECTIVITY[value] ?? String(value);
  if (key === 'noiseCancelling' && typeof value === 'boolean') return value ? 'Có' : 'Không';
  return String(value);
}

/**
 * Bài viết mở dạng lớp phủ trên trang đang xem (feed, tìm kiếm, trang cá nhân…): trang nền giữ nguyên.
 * Đóng bằng ✕, phím Esc, bấm ra ngoài hoặc nút Back.
 */
export function PostModal() {
  const navigate = useNavigate();
  const close = useCallback(() => navigate(-1), [navigate]);
  // Shared with ui/Modal: Escape closes only the topmost dialog, and the scroll lock survives nesting.
  useScrollLock();
  useEscapeLayer(close);
  return (
    <div className="post-modal-bg" onClick={close}>
      {/* No handler of its own: the click reaches the backdrop, which closes once (two would go back twice). */}
      <button type="button" className="post-modal-close" title="Đóng (Esc)" aria-label="Đóng"><Icon name="x" size="md" /></button>
      <div className="post-modal" onClick={(e) => e.stopPropagation()}>
        <PostDetail modal />
      </div>
    </div>
  );
}

/** POST-04 — một bài viết mở rộng: ảnh lớn, thông tin sản phẩm, người bán, bình luận mở sẵn. */
export default function PostDetail({ modal = false }) {
  const { id } = useParams();
  const { user, isAdmin } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const messageSeller = useMessageSeller();
  const { data: post, error, loading, reload } = useLoad(() => api.get(`/posts/${id}`), [id]);
  const location = useLocation();
  const [img, setImg] = useState(location.state?.imageIndex || 0);
  const { isSaved, commentCount } = usePostState(post);
  const reaction = useToggleReaction(post);

  if (loading) return modal ? <div className="card fb-center" style={{ maxWidth: 680 }}><Loading /></div> : <Loading />;
  if (error) return <div className="fb-center" style={{ maxWidth: 680 }}><ErrorBox error={error} /></div>;

  const act = async (fn, msg) => {
    try {
      await fn();
      invalidateLists();
      if (msg) toast.push(msg);
      reload();
    } catch (e) {
      toast.error(e);
    }
  };

  // Not through `act`: saving must not reload the post; lists and cards follow through patchPost.
  const toggleSave = async () => {
    if (!user) return toast.push('Đăng nhập để lưu bài');
    try {
      if (isSaved) await api.del(`/posts/${post.id}/save`); else await api.post(`/posts/${post.id}/save`);
      patchPost(post.id, { isSaved: !isSaved });
    } catch (e) {
      toast.error(e);
    }
  };

  return (
    <div className="fb-center" style={{ maxWidth: 680 }}>
      <article className="card fb-post">
        <div className="fb-post-head">
          <PostHead post={post}
            time={<span title={dateTime(post.createdAt)}>{timeAgo(post.createdAt)}</span>}
            extra={<> · {post.viewCount} lượt xem</>} />
          <span className={'tag' + (post.status !== 'AVAILABLE' ? ' dark' : '')}>{POST_STATUS[post.status]}</span>
        </div>

        <div className="fb-post-text">
          <h1 style={{ marginBottom: 4 }}>{post.title}</h1>
          <div className="row">
            <span className="price" style={{ fontSize: 22 }}>{money(post.price)}</span>
            <span className="tag">{CONDITIONS[post.condition]}{post.conditionPercent != null && ` · ${post.conditionPercent}%`}</span>
            {post.location && <span className="muted">📍 {post.location}</span>}
          </div>
          {post.description && <p style={{ whiteSpace: 'pre-wrap', marginTop: 10 }}>{post.description}</p>}
        </div>

        {post.images.length > 0 && (
          <div style={{ padding: '0 16px' }}>
            <img className="gallery-main" src={post.images[img]?.url} alt="" />
            {post.images.length > 1 && (
              <div className="gallery-thumbs">
                {post.images.map((im, i) => (
                  <img key={im.url} src={im.url} alt="" className={i === img ? 'active' : ''} onClick={() => setImg(i)} />
                ))}
              </div>
            )}
          </div>
        )}

        <div style={{ padding: '12px 16px' }}>
          <dl className="kv">
            <dt>Danh mục</dt><dd>{post.category.name}</dd>
            <dt>Thương hiệu</dt><dd>{post.brand.name}</dd>
            {post.model && <><dt>Model</dt><dd>{post.model.name}{post.model.releaseYear && ` (${post.model.releaseYear})`}</dd></>}
            {orderedSpecs(post.specs, post.category.slug).map(([k, v]) => (
              <Fragment key={k}><dt>{labelFor(k, post.category.slug)}</dt><dd>{specValue(k, v)}</dd></Fragment>
            ))}
            {post.accessories && <><dt>Phụ kiện</dt><dd>{post.accessories}</dd></>}
          </dl>
        </div>

        <div className="fb-post-actions">
          {/* TODO(design): the detail screen of the design has no heart; it leads the action row (Q9). */}
          <ReactionButton compact {...reaction} />
          {!post.isOwner && post.status === 'AVAILABLE' && (
            <button onClick={() => messageSeller(post.author.id, post.id)}>✉ Nhắn người bán</button>
          )}
          <button type="button" className={isSaved ? 'on' : ''} aria-pressed={isSaved} onClick={toggleSave}>
            <Icon name="bookmark" size="sm" /> {isSaved ? 'Đã lưu' : 'Lưu'}
          </button>
          <ShareButton post={post} />
          {user && !post.isOwner && !isAdmin && <ReportButton targetType="POST" targetId={post.id} className="ghost" />}
        </div>

        {post.isOwner && (
          <div className="row" style={{ padding: '8px 16px', borderTop: '1px solid var(--c-200)' }}>
            <span className="muted">Quản lý bài:</span>
            {post.status !== 'REMOVED' && (
              <>
                <Link to={`/posts/${post.id}/edit`} className="btn secondary small">✎ Sửa</Link>
                {post.status !== 'SOLD' && <MarkSold postId={post.id} act={act} />}
                {['AVAILABLE', 'HIDDEN'].filter((s) => s !== post.status).map((s) => (
                  <button key={s} className="secondary small" onClick={() => act(() => api.patch(`/posts/${post.id}/status`, { status: s }),
                    'Đã đổi trạng thái')}>→ {POST_STATUS[s]}</button>
                ))}
                {!post.group && (
                  <button className="secondary small" onClick={() => act(() => api.patch(`/posts/${post.id}/visibility`,
                    { visibility: post.visibility === 'PUBLIC' ? 'FRIENDS' : 'PUBLIC' }), 'Đã đổi quyền xem')}>
                    {post.visibility === 'PUBLIC' ? '👥 Chỉ bạn bè' : '🌐 Công khai'}
                  </button>
                )}
              </>
            )}
            <button className="danger small" onClick={() => confirm('Xóa bài này?') && act(async () => {
              await api.del(`/posts/${post.id}`);
              navigate('/my-posts');
            }, 'Đã xóa bài')}>🗑 Xóa</button>
          </div>
        )}
        {isAdmin && !post.isOwner && (
          <div className="row" style={{ padding: '8px 16px', borderTop: '1px solid var(--c-200)' }}>
            <span className="muted">Quản trị:</span>
            <button className="danger small" onClick={() => confirm('Xóa bài với quyền Admin? (được ghi nhật ký)') && act(async () => {
              await api.del(`/posts/${post.id}`);
              navigate('/');
            }, 'Đã xóa bài')}>🗑 Xóa bài</button>
          </div>
        )}

        <div className="fb-comments">
          <div className="muted" style={{ marginTop: 8 }}>{commentCount} bình luận</div>
          <Comments
            postId={post.id} autoFocus={!!location.state?.focusComment}
            onCountChange={(d) => patchPost(post.id, (p) => ({ commentCount: p.commentCount + d }))}
          />
        </div>
      </article>
    </div>
  );
}
