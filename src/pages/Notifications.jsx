import { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { api } from '../api/client.js';
import { Avatar, ErrorBox, LoadMore, useCursorList } from '../components/common.jsx';
import { useRealtime } from '../context/RealtimeContext.jsx';
import { useToast } from '../context/ToastContext.jsx';
import { notificationLink, notificationText, timeAgo } from '../utils.js';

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

  return (
    <div className="fb-center" style={{ maxWidth: 680 }}>
      <div className="card">
        <div className="row between">
          <h1 style={{ margin: 0 }}>Thông báo</h1>
          <button className="ghost small" onClick={async () => {
            try {
              await api.patch('/notifications/read-all');
              list.setItems((old) => old.map((x) => ({ ...x, isRead: true })));
              refreshCounts();
            } catch (e) { toast.error(e); }
          }}>✓ Đánh dấu tất cả là đã đọc</button>
        </div>
        <div className="tabs" style={{ marginTop: 8 }}>
          <button className={!unreadOnly ? 'active' : ''} onClick={() => setUnreadOnly(false)}>Tất cả</button>
          <button className={unreadOnly ? 'active' : ''} onClick={() => setUnreadOnly(true)}>Chưa đọc</button>
        </div>
        <ErrorBox error={list.error} />
        {list.items.length === 0 && !list.loading && <div className="empty">Không có thông báo</div>}
        {list.items.map((n) => (
          <div key={n.id} className={'notif' + (n.isRead ? '' : ' unread')} style={{ cursor: 'pointer' }} onClick={() => open(n)}>
            {n.actor ? <Avatar user={n.actor} /> : <span className="avatar" style={{ background: 'var(--c-900)' }}>⚖</span>}
            <div style={{ flex: 1 }}>
              <div style={{ fontWeight: n.isRead ? 400 : 600 }}>{notificationText(n)}</div>
              <div className="muted">{timeAgo(n.createdAt)}</div>
            </div>
            {!n.isRead && <span style={{ fontSize: 10 }}>●</span>}
          </div>
        ))}
        <LoadMore list={list} />
      </div>
    </div>
  );
}
