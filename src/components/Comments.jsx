import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api/client.js';
import { useAuth } from '../context/AuthContext.jsx';
import { useToast } from '../context/ToastContext.jsx';
import { timeAgo } from '../utils.js';
import { Avatar, ReportButton } from './common.jsx';

/** CMT-01..04 dạng bình luận mạng xã hội: bình luận gốc + 1 cấp trả lời. */
export default function Comments({ postId, onCountChange }) {
  const { user } = useAuth();
  const toast = useToast();
  const [page, setPage] = useState(null);
  const [text, setText] = useState('');

  const load = async (p = 0, append = false) => {
    try {
      const res = await api.get(`/posts/${postId}/comments`, { page: p, size: 10 });
      setPage((old) => (append && old ? { ...res, items: [...old.items, ...res.items] } : res));
    } catch (e) {
      toast.error(e);
    }
  };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { load(0); }, [postId]);

  const send = async (e) => {
    e.preventDefault();
    if (!text.trim()) return;
    try {
      const c = await api.post(`/posts/${postId}/comments`, { content: text });
      setText('');
      setPage((old) => ({ ...old, items: [...(old?.items || []), c], totalItems: (old?.totalItems || 0) + 1 }));
      onCountChange?.(1);
    } catch (err) {
      toast.error(err);
    }
  };

  if (!page) return <div className="muted">Đang tải bình luận…</div>;
  return (
    <div>
      {page.items.map((c) => (
        <CommentItem key={c.id} postId={postId} comment={c} onCountChange={onCountChange}
          onDeleted={() => setPage((old) => ({ ...old, items: old.items.filter((x) => x.id !== c.id) }))} />
      ))}
      {page.page + 1 < page.totalPages && (
        <button className="ghost small" onClick={() => load(page.page + 1, true)}>Xem thêm bình luận</button>
      )}
      {user ? (
        <form className="fb-comment-input" onSubmit={send}>
          <Avatar user={user} />
          <input placeholder="Viết bình luận…" maxLength={1000} value={text} onChange={(e) => setText(e.target.value)} />
          <button className="small" disabled={!text.trim()}>Gửi</button>
        </form>
      ) : (
        <div className="muted" style={{ marginTop: 8 }}><Link to="/login">Đăng nhập</Link> để bình luận</div>
      )}
    </div>
  );
}

function CommentItem({ postId, comment, onDeleted, onCountChange, isReply }) {
  const { user } = useAuth();
  const toast = useToast();
  const [c, setC] = useState(comment);
  const [editing, setEditing] = useState(false);
  const [editText, setEditText] = useState(comment.content);
  const [replies, setReplies] = useState(null);
  const [replyText, setReplyText] = useState('');
  const [replying, setReplying] = useState(false);

  const loadReplies = async () => {
    try {
      const res = await api.get(`/posts/${postId}/comments`, { parentId: c.id, size: 50 });
      setReplies(res.items);
    } catch (e) {
      toast.error(e);
    }
  };

  const save = async () => {
    try {
      setC(await api.put(`/comments/${c.id}`, { content: editText }));
      setEditing(false);
    } catch (e) {
      toast.error(e);
    }
  };

  const remove = async () => {
    if (!confirm('Xóa bình luận này?')) return;
    try {
      await api.del(`/comments/${c.id}`);
      onCountChange?.(-(1 + (isReply ? 0 : c.replyCount)));
      onDeleted();
    } catch (e) {
      toast.error(e);
    }
  };

  const reply = async (e) => {
    e.preventDefault();
    try {
      const r = await api.post(`/posts/${postId}/comments`, { content: replyText, parentId: c.id });
      setReplies((old) => [...(old || []), r]);
      setReplyText('');
      setC((x) => ({ ...x, replyCount: x.replyCount + 1 }));
      onCountChange?.(1);
    } catch (err) {
      toast.error(err);
    }
  };

  return (
    <div>
      <div className="fb-comment">
        <Link to={`/users/${c.user.id}`}><Avatar user={c.user} /></Link>
        <div style={{ minWidth: 0, flex: 1 }}>
          {editing ? (
            <div className="row">
              <input value={editText} maxLength={1000} onChange={(e) => setEditText(e.target.value)} style={{ flex: 1 }} />
              <button className="small" onClick={save}>Lưu</button>
              <button className="secondary small" onClick={() => setEditing(false)}>Hủy</button>
            </div>
          ) : (
            <div className="bubble-c">
              <Link to={`/users/${c.user.id}`} className="who">{c.user.fullName}</Link>
              <div>{c.content}</div>
            </div>
          )}
          <div className="acts">
            <span>{timeAgo(c.createdAt)}{c.isEdited && ' · đã sửa'}</span>
            {user && !isReply && <button onClick={() => { setReplying(true); if (!replies) loadReplies(); }}>Trả lời</button>}
            {user?.id === c.user.id && <button onClick={() => setEditing(true)}>Sửa</button>}
            {c.canDelete && <button onClick={remove}>Xóa</button>}
            {user && user.id !== c.user.id && <ReportButton targetType="COMMENT" targetId={c.id} className="ghost small" />}
          </div>
          {!isReply && c.replyCount > 0 && !replies && (
            <div className="acts"><button onClick={loadReplies}>↳ Xem {c.replyCount} phản hồi</button></div>
          )}
        </div>
      </div>
      {!isReply && (replies || replying) && (
        <div className="fb-replies">
          {(replies || []).map((r) => (
            <CommentItem key={r.id} postId={postId} comment={r} isReply onCountChange={onCountChange}
              onDeleted={() => setReplies((old) => old.filter((x) => x.id !== r.id))} />
          ))}
          {replying && (
            <form className="fb-comment-input" onSubmit={reply}>
              <Avatar user={user} />
              <input autoFocus placeholder={`Trả lời ${c.user.fullName}…`} maxLength={1000} value={replyText}
                onChange={(e) => setReplyText(e.target.value)} />
              <button className="small" disabled={!replyText.trim()}>Gửi</button>
            </form>
          )}
        </div>
      )}
    </div>
  );
}
