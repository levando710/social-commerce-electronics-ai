import { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { api } from '../api/client.js';
import { ErrorBox, Loading, Pager, invalidateLists, useLoad } from '../components/common.jsx';
import { useShareDialog } from '../components/FeedPost.jsx';
import ListingRow from '../components/post/ListingRow.jsx';
import { useMarkSold } from '../components/post/MarkSoldDialog.jsx';
import PostLink from '../components/post/PostLink.jsx';
import PostOwnerMenu from '../components/post/PostOwnerMenu.jsx';
import Alert from '../components/ui/Alert.jsx';
import Button from '../components/ui/Button.jsx';
import Card from '../components/ui/Card.jsx';
import ConfirmDialog from '../components/ui/ConfirmDialog.jsx';
import EmptyState from '../components/ui/EmptyState.jsx';
import StatusBadge from '../components/ui/StatusBadge.jsx';
import Tabs from '../components/ui/Tabs.jsx';
import { useToast } from '../context/ToastContext.jsx';
import { money, timeAgo } from '../utils.js';
import './Collections.css';

const PAGE_SIZE = 10;
const TABS = [
  { id: 'selling', label: 'Đang bán', statuses: ['AVAILABLE'], empty: 'Không có bài nào đang bán.' },
  { id: 'sold', label: 'Đã bán', statuses: ['SOLD'], empty: 'Chưa có bài nào đã bán.' },
  // Posts removed by an administrator are listed with the hidden ones (flow 04, state 3b).
  { id: 'hidden', label: 'Đã ẩn', statuses: ['HIDDEN', 'REMOVED'], empty: 'Không có bài nào đang ẩn.' },
];

const BADGES = {
  AVAILABLE: ['success', 'Đang bán'],
  SOLD: ['neutral', 'Đã bán'],
  HIDDEN: ['neutral', 'Đã ẩn'],
  REMOVED: ['danger', 'Đã bị ẩn'],
};

const fetchMine = (status, page, size) => api.get('/users/me/posts', { status, page, size });

/** "Bài đăng của tôi" (flow 04, screen 3). */
export default function MyPosts() {
  const [params, setParams] = useSearchParams();
  const tab = TABS.find((t) => t.id === params.get('tab')) || TABS[0];
  const [page, setPage] = useState(0);
  const [shownTab, setShownTab] = useState(tab.id);
  if (shownTab !== tab.id) { setShownTab(tab.id); setPage(0); }
  const [revision, setRevision] = useState(0);

  const counts = useLoad(async () => {
    const entries = await Promise.all(TABS.flatMap((t) => t.statuses)
      .map(async (s) => [s, await fetchMine(s, 0, 1).then((r) => r.totalItems)]));
    return Object.fromEntries(entries);
  }, [revision]);

  const res = useLoad(async () => {
    const [main, removed] = await Promise.all([
      fetchMine(tab.statuses[0], page, PAGE_SIZE),
      // Removed posts are few: all of them head the first page.
      tab.statuses[1] && page === 0 ? fetchMine(tab.statuses[1], 0, 50) : null,
    ]);
    return { ...main, tab: tab.id, items: [...(removed?.items || []), ...main.items] };
  }, [tab.id, page, revision]);

  const data = res.data?.tab === tab.id ? res.data : null;
  const total = (t) => (counts.data ? t.statuses.reduce((sum, s) => sum + counts.data[s], 0) : undefined);
  const nothingAtAll = counts.data && TABS.every((t) => total(t) === 0);

  const reload = (removesRow) => {
    // Removing the last row of a later page goes back one page.
    if (removesRow && data?.items.length === 1 && page > 0) setPage(page - 1);
    setRevision((n) => n + 1);
  };

  return (
    <>
      <header className="ui-layout__header">
        <h1 className="ui-layout__title">Bài đăng của tôi</h1>
        <Button as={Link} to="/posts/new" icon="plus">Đăng bán</Button>
      </header>
      <Tabs
        items={TABS.map((t) => ({ id: t.id, label: t.label, count: total(t) }))} value={tab.id} label="Trạng thái bài"
        className="ui-collection__tabs"
        onChange={(id) => setParams(id === TABS[0].id ? {} : { tab: id }, { replace: true })}
      />
      <ErrorBox error={res.error} />
      {!data && res.loading && <Loading />}
      {data?.items.length === 0 && (nothingAtAll ? (
        <Card>
          <EmptyState
            icon="tag" title="Bạn chưa đăng bán món nào" text="Đăng bài đầu tiên chỉ trong 1 phút, có AI gợi ý giá."
            actions={<Button as={Link} to="/posts/new" icon="plus">Đăng bán</Button>}
          />
        </Card>
      ) : <p className="ui-list-note">{tab.empty}</p>)}
      <div className="ui-collection__rows">
        {data?.items.map((post) => <MyRow key={post.id} post={post} onChanged={reload} />)}
      </div>
      <Pager page={data} onChange={setPage} />
    </>
  );
}

function MyRow({ post, onChanged }) {
  const toast = useToast();
  const share = useShareDialog(post);
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);

  const act = async (fn, message, removesRow = true) => {
    setBusy(true);
    try {
      await fn();
      invalidateLists();
      toast.push(message);
      onChanged(removesRow);
    } catch (e) {
      toast.error(e);
    } finally {
      setBusy(false);
    }
  };
  const markSold = useMarkSold(post.id, act);

  const setStatus = (status) => act(() => api.patch(`/posts/${post.id}/status`, { status }), 'Đã đổi trạng thái');
  const setVisibility = (visibility) => act(
    () => api.patch(`/posts/${post.id}/visibility`, { visibility }), 'Đã đổi quyền xem', false,
  );
  const remove = async () => {
    await act(() => api.del(`/posts/${post.id}`), 'Đã xóa bài');
    setConfirming(false);
  };

  const removed = post.status === 'REMOVED';
  const [tone, label] = BADGES[post.status];
  const audience = post.group ? 'Nhóm' : post.visibility === 'FRIENDS' ? 'Bạn bè' : 'Công khai';
  // TODO(backend): PostSummary has no viewCount, so "lượt xem" is hidden.
  const meta = [
    post.group ? `Đăng trong nhóm ${post.group.name}` : `Đăng ${timeAgo(post.createdAt)}`,
    post.group && timeAgo(post.createdAt),
    `${post.commentCount} bình luận`,
  ].filter(Boolean).join(' · ');

  return (
    <>
      <ListingRow
        inline
        image={post.thumbnailUrl || post.images?.[0]?.url}
        title={<PostLink id={post.id}>{post.title}</PostLink>}
        price={money(post.price)}
        meta={meta}
        note={<><StatusBadge tone={tone}>{label}</StatusBadge><StatusBadge>{audience}</StatusBadge></>}
        actions={!removed && (
          <>
            {post.status !== 'SOLD' && (
              <Button variant="secondary" size="sm" icon="check" disabled={busy} onClick={markSold.start}>
                Đánh dấu đã bán
              </Button>
            )}
            <Button as={Link} to={`/posts/${post.id}/edit`} variant="secondary" size="sm" icon="pencil">Sửa</Button>
          </>
        )}
        menu={(
          <PostOwnerMenu
            post={post} onVisibility={setVisibility} onStatus={setStatus} onSell={markSold.start}
            onShare={share.open} onDelete={() => setConfirming(true)}
          />
        )}
      />
      {removed && (
        // TODO(backend): the summary carries no reason; it is only in the notification.
        <Alert tone="danger" icon="shield" title="Bài đã bị ẩn do vi phạm">
          Quản trị viên đã gỡ “{post.title}”. Xem lý do trong Thông báo.
        </Alert>
      )}
      {share.dialog}
      {markSold.dialog}
      {confirming && (
        <ConfirmDialog
          icon="trash" title="Xóa bài đăng này?" text="Bài sẽ bị gỡ khỏi bảng tin, nhóm và kết quả tìm kiếm."
          confirmLabel="Xóa bài" busy={busy} onConfirm={remove} onCancel={() => setConfirming(false)}
        />
      )}
    </>
  );
}
