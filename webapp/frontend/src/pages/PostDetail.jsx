import { useCallback, useState } from 'react';
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom';
import { api } from '../api/client.js';
import { ErrorBox, Loading, ReportDialog, invalidateLists, useLoad } from '../components/common.jsx';
import Comments from '../components/Comments.jsx';
import { useMessageSeller, useShareDialog } from '../components/FeedPost.jsx';
import { useRequireLogin } from '../components/LoginRequiredDialog.jsx';
import { useMarkSold } from '../components/post/MarkSoldDialog.jsx';
import { CardMenu } from '../components/post/PostCard.jsx';
import PostGallery from '../components/post/PostGallery.jsx';
import ReactionButton from '../components/post/ReactionButton.jsx';
import Alert from '../components/ui/Alert.jsx';
import Avatar from '../components/ui/Avatar.jsx';
import Button from '../components/ui/Button.jsx';
import ConfirmDialog from '../components/ui/ConfirmDialog.jsx';
import EmptyState from '../components/ui/EmptyState.jsx';
import IconButton from '../components/ui/IconButton.jsx';
import KeyValueList from '../components/ui/KeyValueList.jsx';
import Modal from '../components/ui/Modal.jsx';
import StatusBadge from '../components/ui/StatusBadge.jsx';
import { useAuth } from '../context/AuthContext.jsx';
import { useToast } from '../context/ToastContext.jsx';
import { usePostState } from '../hooks/usePostState.js';
import { useToggleReaction } from '../hooks/useToggleReaction.js';
import { patchPost } from '../postStore.js';
import { SPEC_FIELDS, SPEC_LABELS } from '../specs.js';
import { CONDITIONS, CONNECTIVITY, POST_STATUS, money, timeShort, dateTime } from '../utils.js';
import './PostDetail.css';
import { useSingleFlight } from '../hooks/useSingleFlight.js';

/** Các thông số có giá trị, theo thứ tự của form ngành hàng đó; khóa lạ đứng cuối. */
function orderedSpecs(specs, categorySlug) {
  const order = (SPEC_FIELDS[categorySlug] || []).map((f) => f.key);
  const rank = (key) => (order.includes(key) ? order.indexOf(key) : order.length);
  return Object.entries(specs || {}).filter(([, v]) => v !== null && v !== '').sort(([a], [b]) => rank(a) - rank(b));
}

function labelFor(key, categorySlug) {
  return (SPEC_FIELDS[categorySlug] || []).find((f) => f.key === key)?.label || SPEC_LABELS[key] || key;
}

function specValue(key, value) {
  if (key === 'connectivity') return CONNECTIVITY[value] ?? String(value);
  if (key === 'noiseCancelling' && typeof value === 'boolean') return value ? 'Có' : 'Không';
  return String(value);
}

const specItems = (post) => [
  { label: 'Danh mục', value: post.category.name },
  { label: 'Thương hiệu', value: post.brand.name },
  post.model && { label: 'Model', value: post.model.name + (post.model.releaseYear ? ` (${post.model.releaseYear})` : '') },
  ...orderedSpecs(post.specs, post.category.slug)
    .map(([k, v]) => ({ label: labelFor(k, post.category.slug), value: specValue(k, v) })),
  {
    label: 'Tình trạng',
    value: CONDITIONS[post.condition] + (post.conditionPercent != null ? ` · ${post.conditionPercent}%` : ''),
  },
  post.accessories && { label: 'Phụ kiện', value: post.accessories },
  post.location && { label: 'Khu vực', value: post.location },
].filter(Boolean);

const STATUS_TONE = { AVAILABLE: 'success', SOLD: 'neutral', HIDDEN: 'neutral', REMOVED: 'danger' };

/**
 * Bài viết mở dạng lớp phủ trên trang đang xem (feed, tìm kiếm, trang cá nhân…): trang nền giữ nguyên.
 * Đóng bằng nút đóng, phím Esc, bấm ra ngoài hoặc nút Back.
 */
export function PostModal() {
  const navigate = useNavigate();
  const close = useCallback(() => navigate(-1), [navigate]);
  return (
    <Modal width={1160} flush hideClose aria-label="Chi tiết bài viết" onClose={close}>
      <PostDetail onClose={close} />
    </Modal>
  );
}

/** Seller line with the follow button. */
function Seller({ post, menuItems }) {
  const { user } = useAuth();
  const toast = useToast();
  const requireLogin = useRequireLogin();
  const { author, group } = post;
  const relation = useLoad(
    () => (user && !post.isOwner ? api.get(`/users/${author.id}`).catch(() => null) : Promise.resolve(null)),
    [author.id, user?.id, post.isOwner],
  );
  const following = !!relation.data?.relationship?.isFollowing;

  const toggleFollow = async () => {
    if (!user) return requireLogin();
    try {
      if (following) await api.del(`/users/${author.id}/follow`);
      else await api.post(`/users/${author.id}/follow`);
      invalidateLists();
      toast.push(following ? 'Đã bỏ theo dõi' : 'Đã theo dõi');
      relation.reload();
    } catch (e) {
      toast.error(e);
    }
  };

  return (
    <header className="ui-detail__seller">
      <Link to={`/users/${author.id}`} className="ui-post-header__avatar"><Avatar user={author} /></Link>
      <div className="ui-post-header__text">
        <Link to={`/users/${author.id}`} className="ui-post-header__name">{author.fullName}</Link>
        <div className="ui-post-header__meta">
          <span>
            {author.ratingCount > 0 && <>★ {Number(author.ratingAvg).toFixed(1)} ({author.ratingCount} đánh giá) · </>}
            <span title={dateTime(post.createdAt)}>{timeShort(post.createdAt)}</span>
            {' '}· {post.viewCount} lượt xem
            {group && <> · trong <Link to={`/groups/${group.id}`}>{group.name}</Link></>}
          </span>
        </div>
      </div>
      {!post.isOwner && (
        <Button
          variant={following ? 'secondary' : 'soft'} size="sm" icon={following ? 'user-check' : 'user-plus'}
          disabled={!!user && !relation.data} onClick={toggleFollow}
        >
          {following ? 'Đang theo dõi' : 'Theo dõi'}
        </Button>
      )}
      <CardMenu items={menuItems} />
    </header>
  );
}

/** POST-04 — một bài viết mở rộng: ảnh lớn, thông tin sản phẩm, người bán, bình luận mở sẵn. */
export default function PostDetail({ onClose }) {
  const { id } = useParams();
  const { user, isAdmin } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const location = useLocation();
  const requireLogin = useRequireLogin();
  const messageSeller = useMessageSeller();
  const { data: post, error, loading, reload } = useLoad(() => api.get(`/posts/${id}`), [id]);
  const { isSaved, commentCount } = usePostState(post);
  const reaction = useToggleReaction(post);
  const share = useShareDialog(post);
  const [reporting, setReporting] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const once = useSingleFlight();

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
  const markSold = useMarkSold(post?.id, act);

  const wrap = (children) => (
    <div className={`ui-detail-state${onClose ? '' : ' ui-detail-state--page'}`}>
      {onClose && <IconButton icon="x" label="Đóng" size="sm" className="ui-detail-state__close" onClick={onClose} />}
      {children}
    </div>
  );
  // Reloading the same post keeps it on screen.
  if (loading && post?.id !== Number(id)) return wrap(<Loading />);
  if (error) {
    if (error.status !== 403 && error.status !== 404) return wrap(<ErrorBox error={error} />);
    return wrap(
      <EmptyState
        icon="eye-off" tone="warning" title="Nội dung này hiện không khả dụng"
        text="Bài viết đã bị xóa, đã ẩn hoặc bạn không có quyền xem."
        actions={<Button as={Link} to="/" variant="secondary" icon="home">Về Bảng tin</Button>}
      />,
    );
  }
  if (!post) return wrap(<Loading />);

  // Not through `act`: saving must not reload the post; lists and cards follow through patchPost.
  const toggleSave = () => once(async () => {
    if (!user) return requireLogin();
    try {
      if (isSaved) await api.del(`/posts/${post.id}/save`); else await api.post(`/posts/${post.id}/save`);
      patchPost(post.id, { isSaved: !isSaved });
    } catch (e) {
      toast.error(e);
    }
  });

  const remove = async () => {
    setConfirming(false);
    await act(async () => {
      await api.del(`/posts/${post.id}`);
      navigate(post.isOwner ? '/my-posts' : '/');
    }, 'Đã xóa bài');
  };

  const setStatus = (status) => act(() => api.patch(`/posts/${post.id}/status`, { status }), 'Đã đổi trạng thái');
  const manageable = post.isOwner && post.status !== 'REMOVED';
  const sold = post.status === 'SOLD';
  const canReport = user && !post.isOwner && !isAdmin;
  const toPublic = post.visibility !== 'PUBLIC';

  // TODO(design): the owner and admin actions of the menu are not in the design.
  const menuItems = [
    { id: 'share', label: 'Chia sẻ', icon: 'share', onSelect: share.open },
    canReport && { id: 'report', label: 'Báo cáo', icon: 'flag', onSelect: () => setReporting(true) },
    manageable && post.status !== 'AVAILABLE'
      && { id: 'show', label: 'Chuyển sang đang bán', icon: 'eye', onSelect: () => setStatus('AVAILABLE') },
    manageable && post.status !== 'HIDDEN'
      && { id: 'hide', label: 'Ẩn bài', icon: 'eye-off', onSelect: () => setStatus('HIDDEN') },
    manageable && !post.group && {
      id: 'visibility', icon: toPublic ? 'globe' : 'users',
      label: toPublic ? 'Chuyển sang Công khai' : 'Chuyển sang Bạn bè',
      onSelect: () => act(
        () => api.patch(`/posts/${post.id}/visibility`, { visibility: toPublic ? 'PUBLIC' : 'FRIENDS' }),
        'Đã đổi quyền xem',
      ),
    },
    (post.isOwner || isAdmin) && {
      id: 'delete', label: post.isOwner ? 'Xóa bài' : 'Xóa bài (quản trị)', icon: 'trash', danger: true,
      onSelect: () => setConfirming(true),
    },
  ];

  return (
    <article className={`ui-detail${onClose ? '' : ' ui-detail--page'}`}>
      <PostGallery
        key={post.id} images={post.images} initial={location.state?.imageIndex || 0} title={post.title}
        onClose={onClose}
      />
      <div className="ui-detail__side">
        <Seller post={post} menuItems={menuItems} />
        <h1 className="ui-detail__title">{post.title}</h1>
        <div className="ui-detail__price-row">
          <span className={`ui-detail__price${sold ? ' ui-detail__price--sold' : ''}`}>{money(post.price)}</span>
          <StatusBadge tone={STATUS_TONE[post.status]}>{POST_STATUS[post.status]}</StatusBadge>
          <StatusBadge>{post.group ? 'Nhóm' : toPublic ? 'Bạn bè' : 'Công khai'}</StatusBadge>
        </div>
        {sold && (
          <Alert tone="warning" icon="tag" title="Sản phẩm đã được bán" className="ui-detail__block">
            Bạn vẫn có thể xem thông tin và bình luận.
          </Alert>
        )}
        <div className="ui-detail__specs"><KeyValueList items={specItems(post)} /></div>
        {post.description && <p className="ui-detail__description">{post.description}</p>}

        <div className="ui-detail__actions">
          {/* TODO(design): the detail screen of the design has no heart; it leads the action row (Q9). */}
          <ReactionButton compact {...reaction} />
          {!post.isOwner && post.status === 'AVAILABLE' && (
            <Button className="ui-detail__main-action" icon="message-square" onClick={() => messageSeller(post.author.id, post.id)}>
              Nhắn tin người bán
            </Button>
          )}
          {manageable && (
            <Button as={Link} to={`/posts/${post.id}/edit`} variant="secondary" icon="pencil">Sửa bài</Button>
          )}
          {manageable && !sold && (
            <Button className="ui-detail__main-action" icon="check" onClick={markSold.start}>Đánh dấu đã bán</Button>
          )}
          <Button variant="secondary" icon="bookmark" aria-pressed={isSaved} onClick={toggleSave}
            className={isSaved ? 'ui-saved' : undefined}>
            {isSaved ? 'Đã lưu' : 'Lưu'}
          </Button>
          <IconButton icon="share" label="Chia sẻ" size="sm" onClick={share.open} />
          {canReport && (
            <IconButton icon="flag" label="Báo cáo" size="sm" className="ui-detail__flag" onClick={() => setReporting(true)} />
          )}
        </div>

        <div className="ui-detail__comments">
          {/* TODO(backend): comments cannot be sorted, so "Mới nhất" is hidden. */}
          <h2 className="ui-detail__comments-title">Bình luận ({commentCount})</h2>
          <Comments
            key={post.id} postId={post.id} autoFocus={!!location.state?.focusComment}
            onCountChange={(d) => patchPost(post.id, (p) => ({ commentCount: p.commentCount + d }))}
          />
        </div>
      </div>

      {share.dialog}
      {markSold.dialog}
      {reporting && (
        <ReportDialog
          targetType="POST" targetId={post.id} onClose={() => setReporting(false)}
          preview={{ image: post.images[0]?.url, title: post.title, sub: `${post.author.fullName} · ${money(post.price)}` }}
        />
      )}
      {confirming && (
        <ConfirmDialog
          icon="trash" title="Xóa bài này?"
          text={post.isOwner ? 'Bài viết sẽ không còn hiển thị với mọi người.' : 'Xóa bài với quyền Admin (được ghi nhật ký).'}
          confirmLabel="Xóa bài" onConfirm={remove} onCancel={() => setConfirming(false)}
        />
      )}
    </article>
  );
}
