import { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { api } from '../api/client.js';
import { useAuth } from '../context/AuthContext.jsx';
import { useToast } from '../context/ToastContext.jsx';
import { CONDITIONS, POST_STATUS, money, timeAgo } from '../utils.js';
import { Avatar, Modal, PresenceAvatar, invalidateLists } from './common.jsx';
import Comments from './Comments.jsx';

/**
 * Link mở bài dạng lớp phủ: giữ trang hiện tại làm nền (state.background) để trang nền không bị thay.
 * Đang ở trong lớp phủ thì giữ nguyên nền cũ.
 */
export function PostLink({ id, extraState, ...props }) {
  const location = useLocation();
  return (
    <Link to={`/posts/${id}`} state={{ background: location.state?.background || location, ...extraState }} {...props} />
  );
}

/**
 * Khung ảnh kiểu mạng xã hội: 1 ảnh full; 2 ảnh chia đôi; 3 ảnh = 1 lớn + 2 nhỏ; 4 ảnh lưới 2×2;
 * từ 5 ảnh: 2 trên + 3 dưới, ô cuối phủ "+n" khi còn ảnh. Bấm ô nào mở bài đúng ảnh đó.
 */
export function PhotoGrid({ post }) {
  const images = post.images?.length ? post.images
    : post.thumbnailUrl ? [{ url: post.thumbnailUrl, thumbnailUrl: post.thumbnailUrl }] : [];
  if (!images.length) return null;
  const total = Math.max(post.imageCount || 0, images.length);
  const shown = images.slice(0, 5);
  const layout = `n${Math.min(shown.length, 5)}`;
  const more = total - shown.length;
  return (
    <div className={`photo-grid ${layout}`}>
      {shown.map((im, i) => (
        <PostLink key={im.url} id={post.id} extraState={{ imageIndex: i }} className={`cell c${i}`}>
          {/* 1 ảnh hoặc ô lớn dùng ảnh gốc cho nét, các ô nhỏ dùng thumbnail */}
          <img src={shown.length === 1 || (shown.length === 3 && i === 0) ? im.url : im.thumbnailUrl || im.url}
            alt="" loading="lazy" onError={(e) => { e.currentTarget.style.visibility = 'hidden'; }} />
          {more > 0 && i === shown.length - 1 && <span className="more">+{more}</span>}
        </PostLink>
      ))}
    </div>
  );
}

/** Ảnh đại diện của nhóm (ảnh bìa thu nhỏ, bo góc vuông); chưa có ảnh thì hiện biểu tượng. */
export function GroupAvatar({ group, size = 40 }) {
  const style = { width: size, height: size };
  return group.coverUrl
    ? <img className="group-avatar" src={group.coverUrl} alt="" style={style} />
    : <span className="group-avatar" style={{ ...style, fontSize: size * 0.45 }}>👥</span>;
}

/**
 * Đầu bài viết. Bài trong nhóm: avatar chính là ảnh nhóm (kèm avatar nhỏ của người đăng), dòng trên tên nhóm,
 * dòng dưới tên người đăng. Bài trên trang cá nhân: avatar + tên người đăng.
 * time: phần thời gian (thường là link mở bài); extra: thông tin thêm ở dòng meta.
 */
export function PostHead({ post, time, extra }) {
  const { author, group } = post;
  const rating = author.ratingAvg > 0 ? <> · ★ {Number(author.ratingAvg).toFixed(1)}</> : null;
  if (group) {
    return (
      <>
        <div className="avatar-stack">
          <Link to={`/groups/${group.id}`}><GroupAvatar group={group} /></Link>
          <Link to={`/users/${author.id}`} className="mini" title={author.fullName}><Avatar user={author} /></Link>
        </div>
        <div style={{ flex: 1, minWidth: 0 }}>
          <div><Link to={`/groups/${group.id}`} className="name">{group.name}</Link></div>
          <div className="meta">
            <Link to={`/users/${author.id}`} className="author">{author.fullName}</Link>
            {' · '}{time}{rating}{extra}
          </div>
        </div>
      </>
    );
  }
  return (
    <>
      <Link to={`/users/${author.id}`}><Avatar user={author} /></Link>
      <div style={{ flex: 1, minWidth: 0 }}>
        <div><Link to={`/users/${author.id}`} className="name">{author.fullName}</Link></div>
        <div className="meta">
          {time}{' · '}{post.visibility === 'FRIENDS' ? '👥 Bạn bè' : '🌐 Công khai'}{rating}{extra}
        </div>
      </div>
    </>
  );
}

/** Mở (hoặc tạo) hội thoại với người bán kèm link bài (MSG-01 + postId). */
export function useMessageSeller() {
  const toast = useToast();
  const navigate = useNavigate();
  const { user } = useAuth();
  return async (sellerId, postId) => {
    if (!user) return navigate('/login');
    try {
      const conv = await api.post('/conversations', { userId: sellerId, postId });
      navigate(`/messages/${conv.id}`);
    } catch (e) {
      toast.error(e);
    }
  };
}

/**
 * Một bài đăng bán hiển thị như một post trên mạng xã hội: người bán, sản phẩm + giá, ảnh lớn,
 * thanh hành động (bình luận / lưu / nhắn tin) và bình luận mở ngay tại chỗ.
 * Nhận PostSummary (danh sách) hoặc PostDetail (trang chi tiết).
 */
export default function FeedPost({ post, detail = false, openComments = false, onChanged }) {
  const { user } = useAuth();
  const toast = useToast();
  const messageSeller = useMessageSeller();
  const [saved, setSaved] = useState(post.isSaved);
  const [showComments, setShowComments] = useState(openComments);
  const [commentCount, setCommentCount] = useState(post.commentCount);
  const author = post.author;
  const isOwner = user && author && user.id === author.id;

  const toggleSave = async () => {
    if (!user) return toast.push('Đăng nhập để lưu bài');
    try {
      if (saved) await api.del(`/posts/${post.id}/save`);
      else await api.post(`/posts/${post.id}/save`);
      setSaved(!saved);
      onChanged?.();
    } catch (e) {
      toast.error(e);
    }
  };

  return (
    <article className="card fb-post">
      <div className="fb-post-head">
        <PostHead post={post} time={<PostLink id={post.id} className="meta">{timeAgo(post.createdAt)}</PostLink>} />
        {post.status !== 'AVAILABLE' && <span className="tag dark">{POST_STATUS[post.status]}</span>}
      </div>

      <div className="fb-post-text">
        <PostLink id={post.id} className="title">{post.title}</PostLink>
        <div className="row" style={{ marginTop: 4 }}>
          <span className="price">{money(post.price)}</span>
          <span className="tag">{CONDITIONS[post.condition]}</span>
          {post.location && <span className="muted">📍 {post.location}</span>}
        </div>
      </div>

      {!detail && <PhotoGrid post={post} />}

      <div className="fb-post-stats">
        <span>{saved ? '🔖 Bạn đã lưu bài này' : ''}</span>
        <button className="ghost small" onClick={() => setShowComments((v) => !v)}>{commentCount} bình luận</button>
      </div>

      <div className="fb-post-actions">
        <button onClick={() => setShowComments((v) => !v)}>💬 Bình luận</button>
        <button onClick={toggleSave} className={saved ? 'on' : ''}>{saved ? '🔖 Đã lưu' : '🔖 Lưu'}</button>
        <ShareButton post={post} />
        {!isOwner && post.status === 'AVAILABLE' && (
          <button onClick={() => messageSeller(author.id, post.id)}>✉ Nhắn người bán</button>
        )}
        {isOwner && <Link to={`/posts/${post.id}/edit`}>✎ Sửa bài</Link>}
      </div>

      {showComments && (
        <div className="fb-comments">
          <Comments postId={post.id} postAuthorId={author.id} onCountChange={(d) => setCommentCount((c) => c + d)} />
        </div>
      )}
    </article>
  );
}

/** Danh sách bài dạng bảng tin dọc (không dùng lưới). Lượt chia sẻ hiển thị dạng "X đã chia sẻ" bao bài gốc. */
export function PostFeed({ items, empty = 'Chưa có bài đăng nào', onChanged }) {
  if (!items?.length) return <div className="card empty">{empty}</div>;
  return items.map((p) => (p.share
    ? <SharedPost key={'s' + p.share.id} item={p} onChanged={onChanged} />
    : <FeedPost key={'p' + p.id} post={p} onChanged={onChanged} />));
}

/** Một lượt chia sẻ: người chia sẻ, nơi chia sẻ, lời bình, rồi bài gốc lồng bên trong. */
export function SharedPost({ item, onChanged }) {
  const { user, isAdmin } = useAuth();
  const toast = useToast();
  const [deleted, setDeleted] = useState(false);
  const s = item.share;
  if (deleted) return null;
  const canDelete = user && (user.id === s.user.id || isAdmin);
  return (
    <article className="card fb-post shared">
      <div className="fb-post-head">
        <Link to={`/users/${s.user.id}`}><PresenceAvatar user={s.user} /></Link>
        <div style={{ flex: 1, minWidth: 0 }}>
          <div>
            <Link to={`/users/${s.user.id}`} className="name">{s.user.fullName}</Link>
            <span className="muted"> đã chia sẻ một bài viết</span>
            {s.group && <> <span className="muted">vào</span> <Link to={`/groups/${s.group.id}`} className="name">{s.group.name}</Link></>}
          </div>
          <div className="meta">
            {timeAgo(s.createdAt)}{' · '}{s.group ? '👥 Nhóm' : s.visibility === 'FRIENDS' ? '👥 Bạn bè' : '🌐 Công khai'}
          </div>
        </div>
        {canDelete && (
          <button className="ghost small" title="Xóa lượt chia sẻ" onClick={async () => {
            if (!confirm('Xóa lượt chia sẻ này? Bài gốc không bị ảnh hưởng.')) return;
            try {
              await api.del(`/shares/${s.id}`);
              invalidateLists();
              setDeleted(true);
              onChanged?.();
            } catch (e) {
              toast.error(e);
            }
          }}>✕</button>
        )}
      </div>
      {s.caption && <div className="fb-post-text" style={{ whiteSpace: 'pre-wrap' }}>{s.caption}</div>}
      <div className="shared-inner">
        <FeedPost post={{ ...item, share: null }} onChanged={onChanged} />
      </div>
    </article>
  );
}

/** Nút "Chia sẻ": chọn trang cá nhân hoặc một nhóm đã tham gia, quyền xem, lời bình. */
export function ShareButton({ post }) {
  const { user } = useAuth();
  const toast = useToast();
  const [open, setOpen] = useState(false);
  const [groups, setGroups] = useState(null);
  const [form, setForm] = useState({ target: '', visibility: 'PUBLIC', caption: '' });
  const [busy, setBusy] = useState(false);

  const openModal = async () => {
    if (!user) return toast.push('Đăng nhập để chia sẻ bài');
    setOpen(true);
    if (!groups) {
      try { setGroups((await api.get('/groups', { joined: true, size: 50 })).items); } catch { setGroups([]); }
    }
  };
  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      await api.post(`/posts/${post.id}/shares`, {
        caption: form.caption || null,
        groupId: form.target ? Number(form.target) : null,
        visibility: form.target ? null : form.visibility,
      });
      invalidateLists();
      toast.push(form.target ? 'Đã chia sẻ vào nhóm' : 'Đã chia sẻ lên trang cá nhân');
      setOpen(false);
      setForm({ target: '', visibility: 'PUBLIC', caption: '' });
    } catch (err) {
      toast.error(err);
    } finally {
      setBusy(false);
    }
  };
  return (
    <>
      <button onClick={openModal}>↗ Chia sẻ</button>
      {open && (
        <Modal title="Chia sẻ bài viết" onClose={() => setOpen(false)}>
          <form onSubmit={submit}>
            <div className="row" style={{ marginBottom: 12 }}>
              <Avatar user={user} />
              <div style={{ flex: 1 }}>
                <strong>{user.fullName}</strong>
                <div className="row">
                  <select value={form.target} onChange={(e) => setForm({ ...form, target: e.target.value })}
                    style={{ width: 'auto', padding: '2px 8px', fontSize: 13 }}>
                    <option value="">Trang cá nhân</option>
                    {(groups || []).map((g) => <option key={g.id} value={g.id}>Nhóm: {g.name}</option>)}
                  </select>
                  {!form.target && (
                    <select value={form.visibility} onChange={(e) => setForm({ ...form, visibility: e.target.value })}
                      style={{ width: 'auto', padding: '2px 8px', fontSize: 13 }}>
                      <option value="PUBLIC">🌐 Công khai</option>
                      <option value="FRIENDS">👥 Bạn bè</option>
                    </select>
                  )}
                </div>
              </div>
            </div>
            <textarea placeholder="Hãy nói gì đó về bài viết này…" maxLength={1000} value={form.caption}
              onChange={(e) => setForm({ ...form, caption: e.target.value })} />
            <div className="card flat row" style={{ margin: '12px 0', padding: 10 }}>
              {post.thumbnailUrl && <img src={post.thumbnailUrl} alt="" style={{ width: 64, height: 48, objectFit: 'cover', borderRadius: 6 }} />}
              <div style={{ minWidth: 0 }}>
                <strong>{post.title}</strong>
                <div className="muted">{money(post.price)} · {post.author.fullName}</div>
              </div>
            </div>
            <p className="muted">Chỉ những người xem được bài gốc mới thấy lượt chia sẻ này.</p>
            <button className="full" disabled={busy}>{busy ? 'Đang chia sẻ…' : 'Chia sẻ ngay'}</button>
          </form>
        </Modal>
      )}
    </>
  );
}
