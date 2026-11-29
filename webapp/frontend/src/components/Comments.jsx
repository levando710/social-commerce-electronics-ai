import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api/client.js';
import { useAuth } from '../context/AuthContext.jsx';
import { useToast } from '../context/ToastContext.jsx';
import { timeShort } from '../utils.js';
import { ReportDialog } from './common.jsx';
import CommentComposer from './post/CommentComposer.jsx';
import CommentItem from './post/CommentItem.jsx';
import Button from './ui/Button.jsx';

/** CMT-01..04 dạng bình luận mạng xã hội: bình luận gốc + 1 cấp trả lời. */
export default function Comments({ postId, onCountChange, autoFocus = false }) {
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
        <Comment key={c.id} postId={postId} comment={c} onCountChange={onCountChange}
          onDeleted={() => setPage((old) => ({ ...old, items: old.items.filter((x) => x.id !== c.id) }))} />
      ))}
      {page.page + 1 < page.totalPages && (
        <button className="ghost small" onClick={() => load(page.page + 1, true)}>Xem thêm bình luận</button>
      )}
      {user ? (
        <CommentComposer user={user} value={text} onChange={setText} onSubmit={send} autoFocus={autoFocus} />
      ) : (
        <div className="muted" style={{ marginTop: 8 }}><Link to="/login">Đăng nhập</Link> để bình luận</div>
      )}
    </div>
  );
}

function Comment({ postId, comment, onDeleted, onCountChange, isReply }) {
  const { user } = useAuth();
  const toast = useToast();
  const [c, setC] = useState(comment);
  const [editing, setEditing] = useState(false);
  const [editText, setEditText] = useState(comment.content);
  const [replies, setReplies] = useState(null);
  const [replyText, setReplyText] = useState('');
  const [replying, setReplying] = useState(false);
  const [reporting, setReporting] = useState(false);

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
    if (!replyText.trim()) return;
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

  const actions = [
    user && !isReply && { label: 'Trả lời', onClick: () => { setReplying(true); if (!replies) loadReplies(); } },
    user && user.id !== c.user.id && { label: 'Báo cáo', onClick: () => setReporting(true) },
    user?.id === c.user.id && { label: 'Sửa', onClick: () => setEditing(true) },
    c.canDelete && { label: 'Xóa', onClick: remove },
  ];

  const editor = editing && (
    <div className="ui-comment__editor">
      <input
        value={editText} maxLength={1000} autoFocus aria-label="Nội dung bình luận"
        onChange={(e) => setEditText(e.target.value)}
      />
      <Button size="sm" onClick={save}>Lưu</Button>
      <Button size="sm" variant="secondary" onClick={() => setEditing(false)}>Hủy</Button>
    </div>
  );

  const showReplies = !isReply && (replies || replying);

  return (
    <>
      <CommentItem
        user={c.user}
        content={c.content}
        editor={editor || undefined}
        time={<>{timeShort(c.createdAt)}{c.isEdited && ' · đã sửa'}</>}
        actions={actions}
        footer={!isReply && c.replyCount > 0 && !replies && (
          <button type="button" className="ui-comment__action" onClick={loadReplies}>Xem {c.replyCount} phản hồi</button>
        )}
      >
        {showReplies && (
          <>
            {(replies || []).map((r) => (
              <Comment key={r.id} postId={postId} comment={r} isReply onCountChange={onCountChange}
                onDeleted={() => setReplies((old) => old.filter((x) => x.id !== r.id))} />
            ))}
            {replying && (
              <CommentComposer
                user={user} autoFocus placeholder={`Trả lời ${c.user.fullName}…`}
                value={replyText} onChange={setReplyText} onSubmit={reply}
              />
            )}
          </>
        )}
      </CommentItem>
      {reporting && <ReportDialog targetType="COMMENT" targetId={c.id} onClose={() => setReporting(false)} />}
    </>
  );
}
