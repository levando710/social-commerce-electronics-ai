import { Fragment, useCallback, useEffect, useRef, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { api } from '../api/client.js';
import { ReportDialog, presenceText, useLoad } from '../components/common.jsx';
import BlockConfirmDialog from '../components/profile/BlockConfirmDialog.jsx';
import ChatInfoPanel from '../components/social/ChatInfoPanel.jsx';
import ChatMessage from '../components/social/ChatMessage.jsx';
import ConversationItem from '../components/social/ConversationItem.jsx';
import PostContextCard from '../components/social/PostContextCard.jsx';
import TypingBubble from '../components/social/TypingBubble.jsx';
import Alert from '../components/ui/Alert.jsx';
import Avatar from '../components/ui/Avatar.jsx';
import Button from '../components/ui/Button.jsx';
import Chip from '../components/ui/Chip.jsx';
import EmptyState from '../components/ui/EmptyState.jsx';
import FilePicker from '../components/ui/FilePicker.jsx';
import Icon from '../components/ui/Icon.jsx';
import IconButton from '../components/ui/IconButton.jsx';
import PopoverMenu from '../components/ui/PopoverMenu.jsx';
import SearchInput from '../components/ui/SearchInput.jsx';
import { useAuth } from '../context/AuthContext.jsx';
import { usePresence, useRealtime } from '../context/RealtimeContext.jsx';
import { useToast } from '../context/ToastContext.jsx';
import { invalidateLists } from '../postStore.js';
import './Messages.css';

/** Thời gian tự hủy có thể chọn (giây). */
const TTL_OPTIONS = [
  [null, 'Tắt'],
  [30, '30 giây'],
  [300, '5 phút'],
  [3600, '1 giờ'],
  [86400, '24 giờ'],
];

const MAX_LENGTH = 2000;
// A new time label after a pause of this length.
const TIME_GAP_MS = 30 * 60 * 1000;

/** "Hôm nay 20:14", "Hôm qua 21:30", "03/11/2026 08:00". */
function timeLabel(iso) {
  const date = new Date(iso);
  const time = date.toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' });
  const days = Math.round((new Date().setHours(0, 0, 0, 0) - new Date(iso).setHours(0, 0, 0, 0)) / 86400_000);
  if (days === 0) return `Hôm nay ${time}`;
  if (days === 1) return `Hôm qua ${time}`;
  return `${date.toLocaleDateString('vi-VN', { day: '2-digit', month: '2-digit', year: 'numeric' })} ${time}`;
}

const startsGroup = (previous, message) => !previous
  || new Date(message.createdAt) - new Date(previous.createdAt) > TIME_GAP_MS
  || new Date(message.createdAt).toDateString() !== new Date(previous.createdAt).toDateString();

// "Nguyễn Đức" is found by "nguyen duc".
const plain = (text) => text.normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[đĐ]/g, 'd').toLowerCase();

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

/** True once the realtime connection has been missing for a moment (not while it is first opening). */
function useDisconnected(connected) {
  const [lost, setLost] = useState(false);
  useEffect(() => {
    if (connected) {
      setLost(false);
      return undefined;
    }
    const t = setTimeout(() => setLost(true), 2500);
    return () => clearTimeout(t);
  }, [connected]);
  return lost;
}

/** MSG-01..06 + WS-01 — đoạn chat (flow 06): danh sách, cuộc trò chuyện, thông tin người kia. */
export default function Messages() {
  const { id } = useParams();
  const convId = id ? Number(id) : null;
  const { user } = useAuth();
  const { on } = useRealtime();
  const navigate = useNavigate();
  const [convs, setConvs] = useState(null);
  const [q, setQ] = useState('');
  const [unreadOnly, setUnreadOnly] = useState(false);
  const typing = useTypingMap();

  const loadConvs = useCallback(async () => {
    try {
      const res = await api.get('/conversations', { size: 50 });
      setConvs(res.items);
    } catch {
      setConvs((old) => old || []);
    }
  }, []);

  const reloadTimer = useRef(null);
  // One message brings several events (the message, the unread count, the read mark): reload once for all.
  const reloadSoon = useCallback(() => {
    clearTimeout(reloadTimer.current);
    reloadTimer.current = setTimeout(loadConvs, 300);
  }, [loadConvs]);
  useEffect(() => () => clearTimeout(reloadTimer.current), []);

  useEffect(() => { loadConvs(); }, [loadConvs]);
  useEffect(() => on('/user/queue/messages', reloadSoon), [on, reloadSoon]);
  useEffect(() => on('/user/queue/unread-count', reloadSoon), [on, reloadSoon]);

  const current = convs?.find((c) => c.id === convId);
  // TODO(backend): conversations cannot be searched or filtered; this looks only at the loaded ones.
  const shown = convs?.filter((c) => (!unreadOnly || c.unreadCount > 0)
    && plain(c.otherUser.fullName).includes(plain(q.trim())));

  return (
    <div className="ui-chat">
      <aside className="ui-chat__list">
        {/* TODO(design): the "..." button of this heading has no action, so it is left out. */}
        <h1>Đoạn chat</h1>
        <SearchInput size="sm" placeholder="Tìm kiếm trên Tin nhắn" value={q} onChange={(e) => setQ(e.target.value)} />
        <div className="ui-chat__filters">
          <Chip selected={!unreadOnly} onClick={() => setUnreadOnly(false)}>Tất cả</Chip>
          <Chip selected={unreadOnly} onClick={() => setUnreadOnly(true)}>Chưa đọc</Chip>
        </div>
        <div className="ui-chat__rows">
          {convs?.length === 0 && <p className="ui-list-note">Chưa có cuộc trò chuyện. Nhắn người bán từ một bài đăng.</p>}
          {convs?.length > 0 && shown.length === 0 && <p className="ui-list-note">Không có đoạn chat phù hợp.</p>}
          {shown?.map((c) => (
            <ConversationItem
              key={c.id} conversation={c} meId={user.id} active={c.id === convId} typing={typing[c.id] > Date.now()}
              onClick={() => navigate(`/messages/${c.id}`)}
            />
          ))}
        </div>
      </aside>

      {convId ? (
        <Conversation
          key={convId} convId={convId} other={current?.otherUser}
          otherTyping={typing[convId] > Date.now()} onActivity={reloadSoon}
        />
      ) : (
        // TODO(design): the design has no screen without a chosen conversation.
        <section className="ui-chat__main ui-chat__main--empty">
          <EmptyState icon="message-square" title="Chọn một đoạn chat" text="Hoặc nhắn người bán từ một bài đăng." />
        </section>
      )}
    </div>
  );
}

function Conversation({ convId, other, otherTyping, onActivity }) {
  const { user, isAdmin } = useAuth();
  const { on, publish, connected } = useRealtime();
  const toast = useToast();
  const presence = usePresence(other?.id);
  const disconnected = useDisconnected(connected);
  const profile = useLoad(
    () => (other ? api.get(`/users/${other.id}`).catch(() => null) : Promise.resolve(null)),
    [other?.id],
  );
  const [items, setItems] = useState([]); // cũ → mới
  const [hasMore, setHasMore] = useState(false);
  const [text, setText] = useState('');
  const [sending, setSending] = useState(false);
  const [ttl, setTtl] = useState(null);
  // Set by a BLOCKED_RELATIONSHIP answer, or by blocking here.
  const [blocked, setBlocked] = useState(false);
  const [reporting, setReporting] = useState(null); // { targetType, targetId }
  const [blocking, setBlocking] = useState(false);
  const [busy, setBusy] = useState(false);
  const bottom = useRef(null);
  // Sent over the socket but not echoed back yet: a refusal arrives later and the words must not be lost.
  const unconfirmed = useRef(null);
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
        setTimeout(() => bottom.current?.scrollIntoView({ block: 'nearest' }), 0);
      }
    } catch (e) {
      toast.error(e);
    }
  }, [convId, user.id, markRead, toast]);

  useEffect(() => { load(); }, [load]);

  const scrollDown = () => setTimeout(() => bottom.current?.scrollIntoView({ behavior: 'smooth', block: 'nearest' }), 0);

  useEffect(() => on('/user/queue/messages', (m) => {
    if (m.conversationId !== convId) return;
    if (m.senderId === user.id && m.content === unconfirmed.current) unconfirmed.current = null;
    setItems((old) => (old.some((x) => x.id === m.id) ? old : [...old, m]));
    scrollDown();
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

  const failed = useCallback((e) => {
    if (e.code === 'BLOCKED_RELATIONSHIP') setBlocked(true);
    else toast.error(e);
  }, [toast]);

  useEffect(
    () => on('/user/queue/errors', (err) => {
      const lost = unconfirmed.current;
      unconfirmed.current = null;
      if (lost) setText((draft) => draft || lost);
      failed({ code: err.code, message: err.message, extra: err });
    }),
    [on, failed],
  );

  // The typing bubble and the connection banner must not hide the last message.
  useEffect(() => {
    if (otherTyping || disconnected) scrollDown();
  }, [otherTyping, disconnected]);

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

  /** Returns false when the message could not be handed over (the draft is then kept). */
  const send = async (body) => {
    const payload = { conversationId: convId, clientMsgId: crypto.randomUUID(), ttlSeconds: ttl, ...body };
    if (publish('/app/chat.send', payload)) { // kết quả về qua /user/queue/messages
      if (body.type === 'TEXT') unconfirmed.current = body.content;
      return true;
    }
    try {
      const m = await api.post(`/conversations/${convId}/messages`, payload);
      setItems((old) => (old.some((x) => x.id === m.id) ? old : [...old, m]));
      scrollDown();
      onActivity();
      return true;
    } catch (e) {
      failed(e);
      return false;
    }
  };

  const tooLong = text.length > MAX_LENGTH;
  const submit = async (e) => {
    e.preventDefault();
    if (!text.trim() || tooLong || sending) return;
    setSending(true);
    signalTyping(false);
    if (await send({ type: 'TEXT', content: text })) setText('');
    setSending(false);
  };

  const sendImage = async ([file]) => {
    try {
      const [img] = await api.upload('MESSAGE', [file]);
      await send({ type: 'IMAGE', imageUrl: img.url });
    } catch (err) {
      failed(err);
    }
  };

  const block = async () => {
    setBusy(true);
    try {
      await api.post(`/users/${other.id}/block`);
      invalidateLists();
      toast.push('Đã chặn');
      setBlocked(true);
    } catch (e) {
      toast.error(e);
    } finally {
      setBusy(false);
      setBlocking(false);
    }
  };

  const expire = (messageId) => setItems((old) => old.map((m) => (m.id === messageId
    ? { ...m, isExpired: true, content: null, imageUrl: null, post: null } : m)));

  const lastMine = [...items].reverse().find((m) => m.senderId === user.id);
  const about = [...items].reverse().find((m) => m.type === 'POST_LINK' && m.post && !m.isRemoved && !m.isExpired)?.post;
  const ttlLabel = TTL_OPTIONS.find(([v]) => v === ttl)?.[1];
  const ttlItems = TTL_OPTIONS.map(([value, label]) => ({
    id: label,
    label,
    lead: value === ttl ? <Icon name="check" size="md" /> : <span className="ui-chat__unchecked" />,
    onSelect: () => setTtl(value),
  }));
  const ttlMenu = (trigger, className) => (
    <PopoverMenu label="Tin nhắn tự hủy sau" items={ttlItems} trigger={trigger} className={className} />
  );

  const canReport = other && !isAdmin;
  const reportUser = () => setReporting({ targetType: 'USER', targetId: other.id });
  const status = otherTyping ? 'đang soạn tin…' : presenceText(presence);

  return (
    <>
      <section className="ui-chat__main">
        <header className="ui-chat__head">
          {other ? (
            <Link to={`/users/${other.id}`} className="ui-chat__who">
              <Avatar user={other} presence={!!presence?.online} />
              <span>
                <strong>{other.fullName}</strong>
                {status && <span className={presence?.online || otherTyping ? 'ui-chat__online' : undefined}>{status}</span>}
              </span>
            </Link>
          ) : <strong className="ui-chat__who">Hội thoại #{convId}</strong>}
          {/* TODO(backend): messages cannot be searched, so the search button is hidden. */}
          {other && (
            <PopoverMenu
              label="Tuỳ chọn cuộc trò chuyện"
              items={[
                { id: 'profile', label: 'Xem trang cá nhân', icon: 'user', to: `/users/${other.id}` },
                canReport && { id: 'report', label: 'Báo cáo', icon: 'flag', onSelect: reportUser },
                !blocked && { id: 'block', label: 'Chặn', icon: 'ban', danger: true, onSelect: () => setBlocking(true) },
              ]}
              trigger={(props) => <IconButton icon="more-horizontal" label="Tuỳ chọn cuộc trò chuyện" size="sm" {...props} />}
            />
          )}
        </header>

        {about && <div className="ui-chat__context"><PostContextCard post={about} /></div>}
        <div className="ui-chat__scroll">
          {hasMore && (
            <Button variant="ghost" size="sm" className="ui-chat__older" onClick={() => load(items[0]?.id)}>Tải tin cũ hơn</Button>
          )}
          {items.map((m, index) => (
            <Fragment key={m.id}>
              {startsGroup(items[index - 1], m) && <p className="ui-chat__time">{timeLabel(m.createdAt)}</p>}
              <ChatMessage
                message={m} mine={m.senderId === user.id} other={other} onExpire={expire}
                onReport={isAdmin ? undefined : (x) => setReporting({ targetType: 'MESSAGE', targetId: x.id })}
              />
              {m.id === lastMine?.id && <p className="ui-chat__receipt">{m.readAt ? 'Đã xem' : 'Đã gửi'}</p>}
            </Fragment>
          ))}
          {otherTyping && <TypingBubble user={other} />}
          <div ref={bottom} />
        </div>

        {disconnected && (
          <Alert tone="warning" icon="refresh" title="Đang kết nối lại…" className="ui-chat__offline">
            Trong lúc chờ, tin nhắn được gửi qua kết nối dự phòng.
          </Alert>
        )}

        {blocked ? (
          <div className="ui-chat__compose">
            <p className="ui-chat__locked"><Icon name="ban" size="md" />Bạn không thể nhắn tin cho người này</p>
          </div>
        ) : (
          <form className="ui-chat__compose" onSubmit={submit}>
            <FilePicker onFiles={sendImage}>
              {(open) => <IconButton icon="image" label="Gửi ảnh" size="sm" className="ui-chat__tool" onClick={open} />}
            </FilePicker>
            {ttlMenu((props) => (
              <IconButton
                icon="clock" label={ttl ? `Tin nhắn tự hủy: ${ttlLabel}` : 'Tin nhắn tự hủy'} size="sm"
                active={!!ttl} className="ui-chat__tool" {...props}
              />
            ), 'ui-popover--up ui-popover--start')}
            <input
              className={`ui-chat__input${tooLong ? ' ui-chat__input--error' : ''}`}
              aria-label="Tin nhắn" aria-invalid={tooLong || undefined} autoComplete="off"
              placeholder={ttl ? `Aa · tự hủy sau ${ttlLabel}` : 'Aa'} value={text}
              onChange={(e) => { setText(e.target.value); signalTyping(e.target.value.length > 0); }}
              onBlur={() => signalTyping(false)}
            />
            <IconButton
              type="submit" icon="send" label="Gửi" size="sm" className="ui-chat__send"
              disabled={sending || !text.trim() || tooLong}
            />
            {tooLong && (
              <p className="ui-chat__count" role="alert">
                {text.length.toLocaleString('vi-VN')} / {MAX_LENGTH.toLocaleString('vi-VN')} ký tự
              </p>
            )}
          </form>
        )}
      </section>

      {other && (
        <ChatInfoPanel
          user={other} profile={profile.data} ttlLabel={ttlLabel}
          ttlMenu={(trigger) => ttlMenu(trigger)}
          onBlock={blocked ? undefined : () => setBlocking(true)}
          onReport={canReport ? reportUser : undefined}
        />
      )}

      {reporting && <ReportDialog {...reporting} onClose={() => setReporting(null)} />}
      {blocking && (
        <BlockConfirmDialog name={other.fullName} busy={busy} onConfirm={block} onCancel={() => setBlocking(false)} />
      )}
    </>
  );
}
