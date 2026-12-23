import { useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api/client.js';
import { ErrorBox, Loading, Pager, ReportDialog, useLoad } from '../components/common.jsx';
import { useMessageSeller, useShareDialog } from '../components/FeedPost.jsx';
import ListingRow from '../components/post/ListingRow.jsx';
import { CardMenu } from '../components/post/PostCard.jsx';
import PostLink from '../components/post/PostLink.jsx';
import Button from '../components/ui/Button.jsx';
import Card from '../components/ui/Card.jsx';
import EmptyState from '../components/ui/EmptyState.jsx';
import StatusBadge from '../components/ui/StatusBadge.jsx';
import { useAuth } from '../context/AuthContext.jsx';
import { useToast } from '../context/ToastContext.jsx';
import { usePostState } from '../hooks/usePostState.js';
import { patchPost } from '../postStore.js';
import { POST_STATUS, money } from '../utils.js';
import './Collections.css';
import { useSingleFlight } from '../hooks/useSingleFlight.js';

/** "Đã lưu" (flow 03, screen 6). */
export default function Saved() {
  const [page, setPage] = useState(0);
  const res = useLoad(() => api.get('/users/me/saved-posts', { page, size: 10 }), [page]);
  const items = res.data?.items;

  // Removing the last row of a later page goes back one page.
  const removed = () => (items.length === 1 && page > 0 ? setPage(page - 1) : res.reload());

  return (
    <>
      <header className="ui-layout__header">
        <h1 className="ui-layout__title">Đã lưu</h1>
        {res.data && <span className="ui-note">{res.data.totalItems} mục</span>}
      </header>
      {/* TODO(backend): saved posts cannot be filtered by category, so the chips are hidden. */}
      <ErrorBox error={res.error} />
      {!res.data && res.loading && <Loading />}
      {items?.length === 0 && (
        <Card>
          <EmptyState
            icon="bookmark" title="Chưa có bài đã lưu" text="Bấm “Lưu” trên bài đăng để xem lại sau."
            actions={<Button as={Link} to="/search" icon="shopping-bag">Tới Chợ</Button>}
          />
        </Card>
      )}
      <div className="ui-collection__rows">
        {items?.map((post) => <SavedRow key={post.id} post={post} onRemoved={removed} />)}
      </div>
      <Pager page={res.data} onChange={setPage} />
    </>
  );
}

function SavedRow({ post, onRemoved }) {
  const { user, isAdmin } = useAuth();
  const toast = useToast();
  const messageSeller = useMessageSeller();
  const share = useShareDialog(post);
  const [reporting, setReporting] = useState(false);
  const { isSaved } = usePostState(post);
  const isOwner = post.author.id === user.id;

  const once = useSingleFlight();
  const toggleSave = () => once(async () => {
    try {
      if (isSaved) await api.del(`/posts/${post.id}/save`);
      else await api.post(`/posts/${post.id}/save`);
      patchPost(post.id, { isSaved: !isSaved });
      onRemoved();
    } catch (e) {
      toast.error(e);
    }
  });

  return (
    <>
      <ListingRow
        image={post.thumbnailUrl || post.images?.[0]?.url}
        title={<PostLink id={post.id}>{post.title}</PostLink>}
        badge={post.status !== 'AVAILABLE' && <StatusBadge>{POST_STATUS[post.status]}</StatusBadge>}
        price={money(post.price)}
        // TODO(backend): there is no "saved at" time, so "Đã lưu … trước" is hidden.
        meta={[post.group ? post.group.name : post.author.fullName, post.location].filter(Boolean).join(' · ')}
        actions={(
          <>
            {!isOwner && post.status === 'AVAILABLE' && (
              <Button size="sm" icon="message-square" onClick={() => messageSeller(post.author.id, post.id)}>Nhắn tin</Button>
            )}
            <Button variant="secondary" size="sm" icon="bookmark" onClick={toggleSave}
              aria-pressed={isSaved} className={isSaved ? 'ui-saved' : undefined}>{isSaved ? 'Bỏ lưu' : 'Lưu'}</Button>
          </>
        )}
        menu={(
          <CardMenu
            items={[
              { id: 'share', label: 'Chia sẻ', icon: 'share', onSelect: share.open },
              !isOwner && !isAdmin && { id: 'report', label: 'Báo cáo', icon: 'flag', onSelect: () => setReporting(true) },
            ]}
          />
        )}
      />
      {share.dialog}
      {reporting && (
        <ReportDialog
          targetType="POST" targetId={post.id} onClose={() => setReporting(false)}
          preview={{ image: post.thumbnailUrl, title: post.title, sub: `${post.author.fullName} · ${money(post.price)}` }}
        />
      )}
    </>
  );
}
