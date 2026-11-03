import { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { api } from '../api/client.js';
import { PresenceAvatar, ReportButton, presenceText } from '../components/common.jsx';
import { PostLink } from '../components/FeedPost.jsx';
import { useAuth } from '../context/AuthContext.jsx';
import { usePresence, useRealtime } from '../context/RealtimeContext.jsx';
import { useToast } from '../context/ToastContext.jsx';
import { money, timeAgo } from '../utils.js';

/** Thời gian tự hủy có thể chọn (giây). */
const TTL_OPTIONS = [
  [null, 'Tắt'],
  [30, '30 giây'],
  [300, '5 phút'],
  [3600, '1 giờ'],
  [86400, '1 ngày'],
];

/** Người kia đang soạn tin: { [conversationId]: hạn hiển thị (ms) }. Tự hết sau 6 giây không có tín hiệu mới. */
function useTypingMap() {
  const { on } = useRealtime();
  const [typing, setTyping] = useState({});
  useEffect(() => on('/user/queue/typing', (t) => {
    setTyping((old) => ({ ...old, [t.conversationId]: t.typing ? Date.now() + 6000 : 0 }));
  }), [on]);
  useEffect(() => on('/user/queue/messages', (m) => {
    setTyping((old) => (old[m.conversationId] ? { ...old, [m.conversationId]: 0 } : old));
  }), [on]);
  useEffect(() => {
    const t = setInterval(() => setTyping((old) => {
      const now = Date.now();
      return Object.values(old).some((until) => until && until < now)
        ? Object.fromEntries(Object.entries(old).map(([k, v]) => [k, v && v < now ? 0 : v])) : old;
    }), 1000);
    return () => clearInterval(t);
  }, []);
  return typing;
}

/** MSG-01..06 + WS-01 — giao diện kiểu Messenger, có trạng thái hoạt động, "đang soạn tin…", tin tự hủy. */
export default function Messages() {
  const { id } = useParams();
  const convId = id ? Number(id) : null;
  const { on } = useRealtime();
  const navigate = useNavigate();
  const [convs, setConvs] = useState([]);
  const typing = useTypingMap();

  const loadConvs = useCallback(async () => {
    try {
      const res = await api.get('/conversations', { size: 50 });
      setConvs(res.items);
    } catch {
      /* bỏ qua */
    }
  }, []);

  useEffect(() => { loadConvs(); }, [loadConvs]);
  useEffect(() => on('/user/queue/messages', () => loadConvs()), [on, loadConvs]);
  useEffect(() => on('/user/queue/unread-count', () => loadConvs()), [on, loadConvs]);

  const current = convs.find((c) => c.id === convId);

  return (
    <div className="chat fb-center" style={{ maxWidth: 1100 }}>
      <div className="chat-list">
        <div className="chat-head"><h2 style={{ margin: 0 }}>Đoạn chat</h2></div>
        {convs.length === 0 && <div className="empty small">Chưa có cuộc trò chuyện. Nhắn người bán từ một bài đăng.</div>}
        {convs.map((c) => (
          <ConversationRow key={c.id} c={c} active={c.id === convId} typing={typing[c.id] > Date.now()}
            onClick={() => navigate(`/messages/${c.id}`)} />
        ))}
      </div>
      <div className="chat-main">
        {convId ? <Conversation key={convId} convId={convId} other={current?.otherUser}
          otherTyping={typing[convId] > Date.now()} onActivity={loadConvs} />
          : <div className="empty" style={{ margin: 'auto' }}>Chọn một đoạn chat</div>}
      </div>
    </div>
  );
}

function ConversationRow({ c, active, typing, onClick }) {
  const p = usePresence(c.otherUser.id);
  const bold = c.unreadCount > 0;
  return (
    <div className={'conv' + (active ? ' active' : '')} onClick={onClick}>
      <PresenceAvatar user={c.otherUser} />
      <div style={{ minWidth: 0, flex: 1 }}>
        <div className="row between">
          <strong style={{ fontWeight: bold ? 800 : 600 }}>{c.otherUser.fullName}</strong>
          {bold && <span className="badge" style={{ background: '#111', color: '#fff' }}>{c.unreadCount}</span>}
        </div>
        <div className="muted" style={{ whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis',
          fontWeight: bold ? 700 : 400, color: bold || typing ? 'var(--c-900)' : undefined }}>
          {typing ? <em>đang soạn tin…</em> : (
            <>
              {c.lastMessage ? preview(c.lastMessage) : 'Chưa có tin nhắn'}
              {c.lastMessage && ' · ' + timeAgo(c.lastMessage.createdAt)}
            </>
          )}
        </div>
        {!typing && p && !p.online && presenceText(p) && <div className="presence-text">{presenceText(p)}</div>}
      </div>
    </div>
  );
}

function preview(m) {
  if (m.isRemoved) return 'Tin nhắn đã bị gỡ';
  if (m.isExpired) return '⏱ Tin nhắn đã tự hủy';
  if (m.type === 'IMAGE') return '🖼 Ảnh';
  if (m.type === 'POST_LINK') return '🏷 Đã chia sẻ một bài đăng';
  return m.content;
}

/** Đếm ngược mm:ss / hh:mm:ss tới expiresAt; gọi onExpire một lần khi hết giờ. */
function Countdown({ expiresAt, onExpire }) {
  const [left, setLeft] = useState(() => new Date(expiresAt).getTime() - Date.now());
  useEffect(() => {
    const t = setInterval(() => {
      const ms = new Date(expiresAt).getTime() - Date.now();
      setLeft(ms);
      if (ms <= 0) {
        clearInterval(t);
        onExpire();
      }
    }, 1000);
    return () => clearInterval(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [expiresAt]);
  const s = Math.max(0, Math.ceil(left / 1000));
  const h = Math.floor(s / 3600);
  const mm = String(Math.floor((s % 3600) / 60)).padStart(2, '0');
  const ss = String(s % 60).padStart(2, '0');
  return <span className="countdown" title="Tin nhắn tự hủy">⏱ {h > 0 ? `${h}:${mm}:${ss}` : `${mm}:${ss}`}</span>;
}

function Conversation({ convId, other, otherTyping, onActivity }) {
  const { user, isAdmin } = useAuth();
  const { on, publish, connected } = useRealtime();
  const toast = useToast();
  const presence = usePresence(other?.id);
  const [items, setItems] = useState([]); // cũ → mới
  const [hasMore, setHasMore] = useState(false);
  const [text, setText] = useState('');
  const [sending, setSending] = useState(false);
  const [ttl, setTtl] = useState(null);
  const [ttlMenu, setTtlMenu] = useState(false);
  const bottom = useRef(null);
  const fileRef = useRef(null);
  const typingState = useRef({ sentAt: 0, active: false, timer: null });

  const markRead = useCallback(async (lastId) => {
    if (!lastId) return;
    if (!publish('/app/chat.read', { conversationId: convId, lastMessageId: lastId })) {
      try { await api.patch(`/conversations/${convId}/read`, { lastMessageId: lastId }); } catch { /* bỏ qua */ }
    }
    onActivity();
  }, [convId, publish, onActivity]);

  const load = useCallback(async (beforeId) => {
    try {
      const res = await api.get(`/conversations/${convId}/messages`, { beforeId, size: 30 });
      const page = [...res.items].reverse();
      setItems((old) => (beforeId ? [...page, ...old] : page));
      setHasMore(res.hasMore);
      if (!beforeId) {
        const lastTheirs = [...page].reverse().find((m) => m.senderId !== user.id);
        if (lastTheirs && !lastTheirs.readAt) markRead(lastTheirs.id);
        setTimeout(() => bottom.current?.scrollIntoView(), 0);
      }
    } catch (e) {
      toast.error(e);
    }
  }, [convId, user.id, markRead, toast]);

  useEffect(() => { load(); }, [load]);

  useEffect(() => on('/user/queue/messages', (m) => {
    if (m.conversationId !== convId) return;
    setItems((old) => (old.some((x) => x.id === m.id) ? old : [...old, m]));
    setTimeout(() => bottom.current?.scrollIntoView({ behavior: 'smooth' }), 0);
    if (m.senderId !== user.id) markRead(m.id);
  }), [on, convId, user.id, markRead]);

  useEffect(() => on('/user/queue/read-receipts', (r) => {
    if (r.conversationId !== convId) return;
    setItems((old) => old.map((m) => (m.senderId === user.id && m.id <= r.lastMessageId && !m.readAt ? { ...m, readAt: r.readAt } : m)));
  }), [on, convId, user.id]);

  useEffect(() => on('/user/queue/message-updates', (u) => {
    if (u.conversationId !== convId) return;
    setItems((old) => old.map((m) => (m.id === u.messageId ? { ...m, isRemoved: true, content: null, imageUrl: null, post: null } : m)));
  }), [on, convId]);

  useEffect(() => on('/user/queue/errors', (err) => toast.error({ code: err.code, message: err.message, extra: err })), [on, toast]);

  useEffect(() => {
    if (otherTyping) setTimeout(() => bottom.current?.scrollIntoView({ behavior: 'smooth' }), 0);
  }, [otherTyping]);

  /** Báo "đang soạn tin…": gửi tối đa 3 giây/lần khi gõ, gửi "dừng" sau 4 giây không gõ hoặc khi gửi tin. */
  const signalTyping = (active) => {
    const st = typingState.current;
    clearTimeout(st.timer);
    if (active) {
      if (!st.active || Date.now() - st.sentAt > 3000) {
        publish('/app/chat.typing', { conversationId: convId, typing: true });
        st.sentAt = Date.now();
        st.active = true;
      }
      st.timer = setTimeout(() => signalTyping(false), 4000);
    } else if (st.active) {
      publish('/app/chat.typing', { conversationId: convId, typing: false });
      st.active = false;
    }
  };
  useEffect(() => () => {
    clearTimeout(typingState.current.timer);
    if (typingState.current.active) publish('/app/chat.typing', { conversationId: convId, typing: false });
  }, [convId, publish]);

  const send = async (body) => {
    const payload = { conversationId: convId, clientMsgId: crypto.randomUUID(), ttlSeconds: ttl, ...body };
    if (publish('/app/chat.send', payload)) return; // kết quả về qua /user/queue/messages
    try {
      const m = await api.post(`/conversations/${convId}/messages`, payload);
      setItems((old) => (old.some((x) => x.id === m.id) ? old : [...old, m]));
      onActivity();
    } catch (e) {
      toast.error(e);
    }
  };

  const submit = async (e) => {
    e.preventDefault();
    if (!text.trim()) return;
    setSending(true);
    signalTyping(false);
    await send({ type: 'TEXT', content: text });
    setText('');
    setSending(false);
  };

  const sendImage = async (e) => {
    const f = e.target.files[0];
    e.target.value = '';
    if (!f) return;
    try {
      const [img] = await api.upload('MESSAGE', [f]);
      await send({ type: 'IMAGE', imageUrl: img.url });
    } catch (err) {
      toast.error(err);
    }
  };

  const expire = (id) => setItems((old) => old.map((m) => (m.id === id
    ? { ...m, isExpired: true, content: null, imageUrl: null, post: null } : m)));

  const lastMine = [...items].reverse().find((m) => m.senderId === user.id);
  const ttlLabel = TTL_OPTIONS.find(([v]) => v === ttl)?.[1];

  return (
    <>
      <div className="chat-head">
        {other ? (
          <Link to={`/users/${other.id}`} className="user-chip">
            <PresenceAvatar user={other} />
            <span>
              <strong>{other.fullName}</strong>
              <div className={'presence-text' + (presence?.online ? ' on' : '')}>
                {otherTyping ? 'đang soạn tin…' : presenceText(presence)}
              </div>
            </span>
          </Link>
        ) : <strong>Hội thoại #{convId}</strong>}
        <span className="spacer" />
        <span className="muted">{connected ? '● Realtime' : '○ REST'}</span>
      </div>
      <div className="chat-msgs">
        {hasMore && <button className="ghost small" style={{ alignSelf: 'center' }} onClick={() => load(items[0]?.id)}>Tải tin cũ hơn</button>}
        {items.map((m) => {
          const mine = m.senderId === user.id;
          const hidden = m.isRemoved || m.isExpired;
          return (
            <div key={m.id} className={'bubble ' + (mine ? 'me' : 'them') + (hidden ? ' removed' : '') + (m.expiresAt && !hidden ? ' ephemeral' : '')}>
              {m.isRemoved ? 'Tin nhắn đã bị gỡ do vi phạm' : m.isExpired ? '⏱ Tin nhắn đã tự hủy' : (
                <>
                  {m.content && <div style={{ whiteSpace: 'pre-wrap' }}>{m.content}</div>}
                  {m.imageUrl && <a href={m.imageUrl} target="_blank" rel="noreferrer"><img src={m.imageUrl} alt="" /></a>}
                  {m.type === 'POST_LINK' && (m.post ? (
                    <PostLink id={m.post.id} className="row" style={{ color: 'inherit', marginTop: 4 }}>
                      {m.post.thumbnailUrl && <img src={m.post.thumbnailUrl} alt="" style={{ width: 56, height: 42, objectFit: 'cover', borderRadius: 4 }} />}
                      <span><strong>{m.post.title}</strong><br />{money(m.post.price)}</span>
                    </PostLink>
                  ) : <em>Bài đăng không còn khả dụng</em>)}
                </>
              )}
              <div className="meta">
                {m.expiresAt && !hidden && <><Countdown expiresAt={m.expiresAt} onExpire={() => expire(m.id)} /> · </>}
                {timeAgo(m.createdAt)}
                {mine && m.id === lastMine?.id && (m.readAt ? ' · Đã xem' : ' · Đã gửi')}
                {!mine && !hidden && !isAdmin && <> · <ReportButton targetType="MESSAGE" targetId={m.id} label="" className="ghost small" /></>}
              </div>
            </div>
          );
        })}
        {otherTyping && (
          <div className="bubble them typing-bubble" title={`${other?.fullName || ''} đang soạn tin…`}>
            <span /><span /><span />
          </div>
        )}
        <div ref={bottom} />
      </div>
      <form className="chat-input" onSubmit={submit}>
        <button type="button" className="ghost" title="Gửi ảnh" onClick={() => fileRef.current.click()}>🖼</button>
        <input ref={fileRef} type="file" accept="image/jpeg,image/png,image/webp" hidden onChange={sendImage} />
        <div style={{ position: 'relative' }}>
          <button type="button" className={ttl ? '' : 'ghost'} title="Tin nhắn tự hủy" onClick={() => setTtlMenu((v) => !v)}>
            ⏱{ttl ? ` ${ttlLabel}` : ''}
          </button>
          {ttlMenu && (
            <div className="ttl-menu">
              <div className="muted" style={{ padding: '4px 8px' }}>Tin nhắn tự hủy sau</div>
              {TTL_OPTIONS.map(([v, label]) => (
                <button key={label} type="button" className={'item' + (v === ttl ? ' on' : '')}
                  onClick={() => { setTtl(v); setTtlMenu(false); }}>{label}</button>
              ))}
            </div>
          )}
        </div>
        <input placeholder={ttl ? `Aa · tự hủy sau ${ttlLabel}` : 'Aa'} maxLength={2000} value={text}
          onChange={(e) => { setText(e.target.value); signalTyping(e.target.value.length > 0); }}
          onBlur={() => signalTyping(false)} />
        <button disabled={sending || !text.trim()}>Gửi</button>
      </form>
    </>
  );
}
