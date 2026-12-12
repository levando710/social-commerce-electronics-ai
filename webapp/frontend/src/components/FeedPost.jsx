// Containers of the post cards: state and requests live here, the markup in components/post.
import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../api/client.js';
import { useAuth } from '../context/AuthContext.jsx';
import { useToast } from '../context/ToastContext.jsx';
import { usePostState } from '../hooks/usePostState.js';
import { useToggleReaction } from '../hooks/useToggleReaction.js';
import { invalidateLists, patchPost } from '../postStore.js';
import { money } from '../utils.js';
import { compressed } from '../images.js';
import { useRequireLogin } from './LoginRequiredDialog.jsx';
import { PresenceAvatar, ReportDialog } from './common.jsx';
import PostCard from './post/PostCard.jsx';
import SharedPostCard from './post/SharedPostCard.jsx';
import Button from './ui/Button.jsx';
import Card from './ui/Card.jsx';
import ConfirmDialog from './ui/ConfirmDialog.jsx';
import UiGroupAvatar from './ui/GroupAvatar.jsx';
import Modal from './ui/Modal.jsx';
import Select from './ui/Select.jsx';
import TextArea from './ui/TextArea.jsx';
import './ShareDialog.css';
import { useSingleFlight } from '../hooks/useSingleFlight.js';

export { default as PostLink } from './post/PostLink.jsx';
export { default as PhotoGrid } from './post/PhotoGrid.jsx';

/** Ảnh đại diện của nhóm (ảnh bìa thu nhỏ, bo góc vuông); chưa có ảnh thì hiện biểu tượng. */
export function GroupAvatar({ group, size = 40 }) {
  return <UiGroupAvatar group={group} size={size} />;
}

/** Mở (hoặc tạo) hội thoại với người bán kèm link bài (MSG-01 + postId). */
export function useMessageSeller() {
  const toast = useToast();
  const navigate = useNavigate();
  const { user } = useAuth();
  const requireLogin = useRequireLogin();
  return async (sellerId, postId) => {
    if (!user) return requireLogin('message');
    try {
      const conv = await api.post('/conversations', { userId: sellerId, postId });
      navigate(`/messages/${conv.id}`);
    } catch (e) {
      toast.error(e);
    }
  };
}

/** Một bài đăng bán trong danh sách. Nhận PostSummary. */
export default function FeedPost({ post, onChanged, nested = false, extraItems }) {
  const { user, isAdmin } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const requireLogin = useRequireLogin();
  const messageSeller = useMessageSeller();
  const share = useShareDialog(post);
  const [reporting, setReporting] = useState(false);
  const { isSaved, commentCount } = usePostState(post);
  const reaction = useToggleReaction(post);
  const author = post.author;
  const isOwner = !!user && user.id === author.id;

  const once = useSingleFlight();
  const toggleSave = () => once(async () => {
    if (!user) return requireLogin();
    try {
      if (isSaved) await api.del(`/posts/${post.id}/save`);
      else await api.post(`/posts/${post.id}/save`);
      patchPost(post.id, { isSaved: !isSaved });
      onChanged?.();
    } catch (e) {
      toast.error(e);
    }
  });

  const menuItems = [
    { id: 'share', label: 'Chia sẻ', icon: 'share', onSelect: share.open },
    isOwner && { id: 'edit', label: 'Sửa bài', icon: 'pencil', onSelect: () => navigate(`/posts/${post.id}/edit`) },
    user && !isOwner && !isAdmin && { id: 'report', label: 'Báo cáo', icon: 'flag', onSelect: () => setReporting(true) },
    ...(extraItems || []),
  ];

  return (
    <>
      <PostCard
        post={post}
        nested={nested}
        {...reaction}
        isSaved={isSaved}
        commentCount={commentCount}
        onToggleSave={toggleSave}
        onGuestComment={user ? undefined : requireLogin}
        onMessage={!isOwner && post.status === 'AVAILABLE' ? () => messageSeller(author.id, post.id) : undefined}
        menuItems={menuItems}
      />
      {share.dialog}
      {reporting && (
        <ReportDialog
          targetType="POST" targetId={post.id} onClose={() => setReporting(false)}
          preview={{ image: post.thumbnailUrl, title: post.title, sub: `${author.fullName} · ${money(post.price)}` }}
        />
      )}
    </>
  );
}

/**
 * Danh sách bài dạng bảng tin dọc (không dùng lưới). Lượt chia sẻ hiển thị dạng "X đã chia sẻ" bao bài gốc.
 * `empty`: a line of text, or an element shown instead of the list. `extraMenu(post)` adds items to a post's menu.
 */
export function PostFeed({ items, empty = 'Chưa có bài đăng nào', onChanged, extraMenu }) {
  if (!items?.length) return <Card className="ui-feed-empty">{typeof empty === 'string' ? <p className="ui-list-note">{empty}</p> : empty}</Card>;
  return items.map((p) => (p.share
    ? <SharedPost key={'s' + p.share.id} item={p} onChanged={onChanged} />
    : <FeedPost key={'p' + p.id} post={p} onChanged={onChanged} extraItems={extraMenu?.(p)} />));
}

/** Một lượt chia sẻ: người chia sẻ, nơi chia sẻ, lời bình, rồi bài gốc lồng bên trong. */
export function SharedPost({ item, onChanged }) {
  const { user, isAdmin } = useAuth();
  const toast = useToast();
  const [deleted, setDeleted] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const s = item.share;
  if (deleted) return null;
  const canDelete = user && (user.id === s.user.id || isAdmin);

  const remove = async () => {
    setConfirming(false);
    try {
      await api.del(`/shares/${s.id}`);
      invalidateLists();
      setDeleted(true);
      onChanged?.();
    } catch (e) {
      toast.error(e);
    }
  };

  return (
    <SharedPostCard
      share={s}
      avatar={<PresenceAvatar user={s.user} />}
      menuItems={canDelete
        ? [{ id: 'delete', label: 'Xóa lượt chia sẻ', icon: 'trash', danger: true, onSelect: () => setConfirming(true) }]
        : null}
    >
      <FeedPost post={{ ...item, share: null }} onChanged={onChanged} nested />
      {confirming && (
        <ConfirmDialog
          icon="trash" title="Xóa lượt chia sẻ này?" text="Bài gốc không bị ảnh hưởng."
          confirmLabel="Xóa" onConfirm={remove} onCancel={() => setConfirming(false)}
        />
      )}
    </SharedPostCard>
  );
}

/** State of the share dialog of one post: `open()` and the `dialog` element to render. */
export function useShareDialog(post) {
  const { user } = useAuth();
  const requireLogin = useRequireLogin();
  const [visible, setVisible] = useState(false);
  const open = () => (user ? setVisible(true) : requireLogin());
  return { open, dialog: visible && <ShareDialog post={post} onClose={() => setVisible(false)} /> };
}

/** Chọn trang cá nhân hoặc một nhóm đã tham gia, quyền xem, lời bình. */
function ShareDialog({ post, onClose }) {
  const { user } = useAuth();
  const toast = useToast();
  const [groups, setGroups] = useState(null);
  const [form, setForm] = useState({ target: '', visibility: 'PUBLIC', caption: '' });
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api.get('/groups', { joined: true, size: 50 }).then((r) => setGroups(r.items), () => setGroups([]));
  }, []);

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
      onClose();
    } catch (err) {
      toast.error(err);
      setBusy(false);
    }
  };

  return (
    <Modal title="Chia sẻ bài viết" onClose={onClose}>
      <form onSubmit={submit}>
        <Select label={`Chia sẻ với tên ${user.fullName} lên`} value={form.target}
          onChange={(e) => setForm({ ...form, target: e.target.value })}>
          <option value="">Trang cá nhân</option>
          {(groups || []).map((g) => <option key={g.id} value={g.id}>Nhóm: {g.name}</option>)}
        </Select>
        {!form.target && (
          <Select label="Quyền xem" value={form.visibility}
            onChange={(e) => setForm({ ...form, visibility: e.target.value })}>
            <option value="PUBLIC">Công khai</option>
            <option value="FRIENDS">Bạn bè</option>
          </Select>
        )}
        <TextArea label="Lời bình" placeholder="Hãy nói gì đó về bài viết này…" maxLength={1000} value={form.caption}
          onChange={(e) => setForm({ ...form, caption: e.target.value })} />
        <div className="ui-share-preview">
          {post.thumbnailUrl && <img src={compressed(post.thumbnailUrl)} alt="" />}
          <div>
            <strong>{post.title}</strong>
            <div>{money(post.price)} · {post.author.fullName}</div>
          </div>
        </div>
        <p className="ui-share-preview__note">Chỉ những người xem được bài gốc mới thấy lượt chia sẻ này.</p>
        <Button type="submit" block disabled={busy}>{busy ? 'Đang chia sẻ…' : 'Chia sẻ ngay'}</Button>
      </form>
    </Modal>
  );
}
