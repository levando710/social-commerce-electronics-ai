import { Fragment, useCallback, useEffect, useState } from 'react';
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom';
import { api } from '../api/client.js';
import { Avatar, ErrorBox, Loading, ReportButton, invalidateLists, useLoad } from '../components/common.jsx';
import Comments from '../components/Comments.jsx';
import { PostHead, ShareButton, useMessageSeller } from '../components/FeedPost.jsx';
import { useAuth } from '../context/AuthContext.jsx';
import { useToast } from '../context/ToastContext.jsx';
import { CONDITIONS, POST_STATUS, money, timeAgo, dateTime } from '../utils.js';

const SPEC_LABELS = { cpu: 'CPU', ramGb: 'RAM (GB)', storageGb: 'Bộ nhớ (GB)', gpu: 'GPU', screenInch: 'Màn hình (inch)',
  batteryHealth: 'Pin (%)', color: 'Màu' };

/**
 * Bài viết mở dạng lớp phủ trên trang đang xem (feed, tìm kiếm, trang cá nhân…): trang nền giữ nguyên.
 * Đóng bằng ✕, phím Esc, bấm ra ngoài hoặc nút Back.
 */
export function PostModal() {
  const navigate = useNavigate();
  const close = useCallback(() => navigate(-1), [navigate]);
  useEffect(() => {
    const onKey = (e) => { if (e.key === 'Escape') close(); };
    document.addEventListener('keydown', onKey);
    const prev = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    return () => {
      document.removeEventListener('keydown', onKey);
      document.body.style.overflow = prev;
    };
  }, [close]);
  return (
    <div className="post-modal-bg" onClick={close}>
      <button className="post-modal-close" onClick={close} title="Đóng (Esc)">✕</button>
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
  const [saved, setSaved] = useState(null);

  if (loading) return modal ? <div className="card fb-center" style={{ maxWidth: 680 }}><Loading /></div> : <Loading />;
  if (error) return <div className="fb-center" style={{ maxWidth: 680 }}><ErrorBox error={error} /></div>;
  const isSaved = saved ?? post.isSaved;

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
            {Object.entries(post.specs || {}).filter(([, v]) => v !== null && v !== '').map(([k, v]) => (
              <Fragment key={k}><dt>{SPEC_LABELS[k] || k}</dt><dd>{String(v)}</dd></Fragment>
            ))}
            {post.accessories && <><dt>Phụ kiện</dt><dd>{post.accessories}</dd></>}
          </dl>
        </div>

        <div className="fb-post-actions">
          {!post.isOwner && post.status === 'AVAILABLE' && (
            <button onClick={() => messageSeller(post.author.id, post.id)}>✉ Nhắn người bán</button>
          )}
          <button className={isSaved ? 'on' : ''} onClick={() => act(async () => {
            if (!user) throw new Error('Đăng nhập để lưu bài');
            if (isSaved) await api.del(`/posts/${post.id}/save`); else await api.post(`/posts/${post.id}/save`);
            setSaved(!isSaved);
          })}>🔖 {isSaved ? 'Đã lưu' : 'Lưu'}</button>
          <ShareButton post={post} />
          {user && !post.isOwner && !isAdmin && <ReportButton targetType="POST" targetId={post.id} className="ghost" />}
        </div>

        {post.isOwner && (
          <div className="row" style={{ padding: '8px 16px', borderTop: '1px solid var(--c-200)' }}>
            <span className="muted">Quản lý bài:</span>
            {post.status !== 'REMOVED' && (
              <>
                <Link to={`/posts/${post.id}/edit`} className="btn secondary small">✎ Sửa</Link>
                {['AVAILABLE', 'SOLD', 'HIDDEN'].filter((s) => s !== post.status).map((s) => (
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
              navigate('/me?tab=posts');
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
          <div className="muted" style={{ marginTop: 8 }}>{post.commentCount} bình luận</div>
          <Comments postId={post.id} />
        </div>
      </article>
    </div>
  );
}
