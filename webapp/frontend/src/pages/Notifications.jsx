import { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { api } from '../api/client.js';
import { ErrorBox, LoadMore, useCursorList } from '../components/common.jsx';
import { CenteredLayout } from '../components/layout/PageLayouts.jsx';
import NotificationItem from '../components/social/NotificationItem.jsx';
import Button from '../components/ui/Button.jsx';
import Card from '../components/ui/Card.jsx';
import Chip from '../components/ui/Chip.jsx';
import EmptyState from '../components/ui/EmptyState.jsx';
import { useRealtime } from '../context/RealtimeContext.jsx';
import { useToast } from '../context/ToastContext.jsx';
import { notificationLink } from '../utils.js';
import './Notifications.css';

/** NTF-01..04 — thông báo nhận realtime qua /user/queue/notifications. */
export default function Notifications() {
  const toast = useToast();
  const navigate = useNavigate();
  const location = useLocation();
  const { on, refreshCounts } = useRealtime();
  const [unreadOnly, setUnreadOnly] = useState(false);
  const list = useCursorList((cursor) => api.get('/notifications', { unreadOnly, cursor, size: 20 }), [unreadOnly]);

  useEffect(() => on('/user/queue/notifications', (n) => {
    list.setItems((old) => [n, ...old.filter((x) => x.id !== n.id)]);
  }), [on, list.setItems]); // eslint-disable-line react-hooks/exhaustive-deps

  const open = async (n) => {
    if (!n.isRead) {
      try {
        await api.patch(`/notifications/${n.id}/read`);
        list.setItems((old) => old.map((x) => (x.id === n.id ? { ...x, isRead: true } : x)));
        refreshCounts();
      } catch (e) {
        toast.error(e);
      }
    }
    const link = notificationLink(n);
    // bài viết mở dạng lớp phủ trên trang thông báo
    if (link) navigate(link, link.startsWith('/posts/') ? { state: { background: location } } : undefined);
  };

  const readAll = async () => {
    try {
      await api.patch('/notifications/read-all');
      list.setItems((old) => old.map((x) => ({ ...x, isRead: true })));
      refreshCounts();
    } catch (e) {
      toast.error(e);
    }
  };

  // TODO(design): "Mới" is read as "not read yet"; the design does not say what splits the two groups.
  const groups = [
    ['Mới', list.items.filter((n) => !n.isRead)],
    ['Trước đó', list.items.filter((n) => n.isRead)],
  ].filter(([, items]) => items.length);

  return (
    <CenteredLayout className="ui-notifications">
      <Card variant="raised" className="ui-notifications__card">
        <div className="ui-notifications__head">
          <h1>Thông báo</h1>
          <Button variant="ghost" size="sm" onClick={readAll}>Đánh dấu tất cả đã đọc</Button>
        </div>
        <div className="ui-notifications__filters">
          <Chip selected={!unreadOnly} onClick={() => setUnreadOnly(false)}>Tất cả</Chip>
          <Chip selected={unreadOnly} onClick={() => setUnreadOnly(true)}>Chưa đọc</Chip>
        </div>
        <ErrorBox error={list.error} />
        {list.items.length === 0 && list.loading && <p className="ui-list-note" role="status">Đang tải…</p>}
        {list.items.length === 0 && !list.loading && !list.error && (
          <EmptyState
            icon="bell"
            title={unreadOnly ? 'Không còn thông báo chưa đọc' : 'Bạn chưa có thông báo nào'}
            text="Thông báo về bình luận, theo dõi, đánh giá và nhóm sẽ hiện tại đây."
          />
        )}
        {groups.map(([title, items]) => (
          <section key={title}>
            <h2>{title}</h2>
            <ul>
              {items.map((n) => <NotificationItem key={n.id} notification={n} onOpen={open} />)}
            </ul>
          </section>
        ))}
        <LoadMore list={list} endText={null} />
      </Card>
    </CenteredLayout>
  );
}
