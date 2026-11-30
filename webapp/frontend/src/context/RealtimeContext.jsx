import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react';
import { Client } from '@stomp/stompjs';
import { accessExpiresAt, api, refreshTokens, tokens } from '../api/client.js';
import { useAuth } from './AuthContext.jsx';

const RealtimeContext = createContext(null);
const PresenceContext = createContext(null);

const QUEUES = [
  '/user/queue/messages',
  '/user/queue/message-updates',
  '/user/queue/read-receipts',
  '/user/queue/unread-count',
  '/user/queue/notifications',
  '/user/queue/notification-count',
  '/user/queue/presence',
  '/user/queue/typing',
  '/user/queue/errors',
];

/**
 * Kết nối STOMP tới /ws (WS-01). Server đóng phiên khi access token hết hạn → client tự làm mới token
 * trước khi kết nối lại. Cung cấp số tin nhắn / thông báo chưa đọc và trạng thái hoạt động của người dùng.
 */
export function RealtimeProvider({ children }) {
  const { user } = useAuth();
  const clientRef = useRef(null);
  const handlers = useRef(new Map());
  const [connected, setConnected] = useState(false);
  const [unreadMessages, setUnreadMessages] = useState(0);
  const [unreadNotifications, setUnreadNotifications] = useState(0);

  // ----- Trạng thái hoạt động: chỉ theo dõi những người đang hiển thị trên màn hình -----
  const [presence, setPresence] = useState({});
  const watched = useRef(new Set());
  const pending = useRef(new Set());
  const flushTimer = useRef(null);
  const [tick, setTick] = useState(0);

  const fetchPresence = useCallback(async (ids) => {
    for (let i = 0; i < ids.length; i += 100) {
      try {
        const list = await api.get('/users/presence', { ids: ids.slice(i, i + 100).join(',') });
        setPresence((old) => {
          const next = { ...old };
          list.forEach((p) => { next[p.userId] = { online: p.online, lastSeenAt: p.lastSeenAt }; });
          return next;
        });
      } catch {
        /* bỏ qua */
      }
    }
  }, []);

  /** Đăng ký theo dõi một người; các yêu cầu trong 50ms được gộp thành một lần gọi API. */
  const watchPresence = useCallback((id) => {
    if (!id || !tokens.access || watched.current.has(id)) return;
    watched.current.add(id);
    pending.current.add(id);
    clearTimeout(flushTimer.current);
    flushTimer.current = setTimeout(() => {
      const ids = [...pending.current];
      pending.current.clear();
      fetchPresence(ids);
    }, 50);
  }, [fetchPresence]);

  const emit = (dest, payload) => (handlers.current.get(dest) || []).forEach((fn) => fn(payload));

  const on = useCallback((dest, fn) => {
    const list = handlers.current.get(dest) || [];
    handlers.current.set(dest, [...list, fn]);
    return () => handlers.current.set(dest, (handlers.current.get(dest) || []).filter((f) => f !== fn));
  }, []);

  const publish = useCallback((destination, body) => {
    const c = clientRef.current;
    if (!c || !c.connected) return false;
    c.publish({ destination, body: JSON.stringify(body) });
    return true;
  }, []);

  const refreshCounts = useCallback(async () => {
    if (!tokens.access) return;
    try {
      const [m, n] = await Promise.all([api.get('/conversations/unread-count'), api.get('/notifications/unread-count')]);
      setUnreadMessages(m.totalUnread);
      setUnreadNotifications(n.count);
    } catch {
      /* bỏ qua */
    }
  }, []);

  // Nhịp 60 giây để "Hoạt động X phút trước" tự cập nhật.
  useEffect(() => {
    const t = setInterval(() => setTick((x) => x + 1), 60_000);
    return () => clearInterval(t);
  }, []);

  useEffect(() => {
    if (!user) {
      setUnreadMessages(0);
      setUnreadNotifications(0);
      setPresence({});
      watched.current.clear();
      return undefined;
    }
    refreshCounts();
    const proto = location.protocol === 'https:' ? 'wss' : 'ws';
    const client = new Client({
      brokerURL: `${proto}://${location.host}/ws`,
      reconnectDelay: 4000,
      heartbeatIncoming: 10000,
      heartbeatOutgoing: 10000,
      beforeConnect: async () => {
        if (accessExpiresAt() - Date.now() < 30_000) await refreshTokens();
        client.connectHeaders = { Authorization: 'Bearer ' + tokens.access };
      },
      onConnect: () => {
        setConnected(true);
        QUEUES.forEach((q) => client.subscribe(q, (frame) => {
          let payload = null;
          try { payload = JSON.parse(frame.body); } catch { /* bỏ qua */ }
          if (q === '/user/queue/unread-count') setUnreadMessages(payload.totalUnread);
          if (q === '/user/queue/notification-count') setUnreadNotifications(payload.count);
          if (q === '/user/queue/presence') {
            setPresence((old) => ({ ...old, [payload.userId]: { online: payload.online, lastSeenAt: payload.lastSeenAt } }));
          }
          emit(q, payload);
        }));
        // kết nối lại: có thể đã bỏ lỡ sự kiện vào/rời → tải lại trạng thái những người đang theo dõi
        if (watched.current.size) fetchPresence([...watched.current]);
      },
      onWebSocketClose: () => setConnected(false),
      onStompError: () => setConnected(false),
    });
    clientRef.current = client;
    // Kết nối ở tick sau: StrictMode (dev) chạy effect → cleanup → effect ngay lập tức; hoãn một tick để
    // lần chạy bị hủy không mở rồi cắt ngang một WebSocket (gây "ws proxy socket error: ECONNABORTED").
    const timer = setTimeout(() => client.activate(), 0);
    return () => {
      clearTimeout(timer);
      client.deactivate();
      clientRef.current = null;
      setConnected(false);
    };
    // Chỉ kết nối lại khi đổi người dùng, không phải mỗi lần hồ sơ được tải lại.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user?.id, refreshCounts]);

  const value = useMemo(
    () => ({ connected, on, publish, unreadMessages, unreadNotifications, refreshCounts, watchPresence }),
    [connected, on, publish, unreadMessages, unreadNotifications, refreshCounts, watchPresence],
  );
  // tick: re-renders "Hoạt động X phút trước" once a minute
  const live = useMemo(() => ({ presence, tick }), [presence, tick]);

  return (
    <RealtimeContext.Provider value={value}>
      <PresenceContext.Provider value={live}>{children}</PresenceContext.Provider>
    </RealtimeContext.Provider>
  );
}

export const useRealtime = () => useContext(RealtimeContext);

/** Trạng thái hoạt động của một người: { online, lastSeenAt } hoặc undefined (chưa biết / khách). */
export function usePresence(userId) {
  const { user } = useAuth();
  const { watchPresence, connected } = useRealtime();
  const { presence } = useContext(PresenceContext);
  useEffect(() => { if (user && userId && userId !== user.id) watchPresence(userId); }, [user, userId, watchPresence]);
  if (user && userId === user.id) return { online: connected, lastSeenAt: null };
  return presence[userId];
}
