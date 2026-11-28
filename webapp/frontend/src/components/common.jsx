import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api/client.js';
import { useToast } from '../context/ToastContext.jsx';
import { REPORT_REASONS, timeAgo } from '../utils.js';
import { usePresence } from '../context/RealtimeContext.jsx';

/** Tải dữ liệu bất đồng bộ; deps thay đổi thì tải lại. */
export function useLoad(fn, deps) {
  const [state, setState] = useState({ data: null, error: null, loading: true });
  const run = useCallback(async () => {
    setState((s) => ({ ...s, loading: true }));
    try {
      const data = await fn();
      setState({ data, error: null, loading: false });
    } catch (error) {
      setState({ data: null, error, loading: false });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
  useEffect(() => { run(); }, [run]);
  return { ...state, reload: run, setData: (data) => setState((s) => ({ ...s, data })) };
}

export function Loading() {
  return <div className="empty">Đang tải…</div>;
}

export function ErrorBox({ error }) {
  if (!error) return null;
  return (
    <div className="alert error">
      <span className="mono">{error.code}</span> — {error.message}
    </div>
  );
}

export function Avatar({ user, size }) {
  const cls = 'avatar' + (size === 'lg' ? ' lg' : '');
  if (user?.avatarUrl) return <img className={cls} src={user.avatarUrl} alt="" />;
  return <span className={cls}>{(user?.fullName || '?').trim().charAt(0).toUpperCase()}</span>;
}

/**
 * Avatar kèm chấm trạng thái hoạt động (chấm đen viền trắng = đang hoạt động, tông đơn sắc).
 * Chỉ hiện khi đã đăng nhập; người dùng khác được theo dõi trạng thái qua RealtimeContext.
 */
export function PresenceAvatar({ user, size }) {
  const p = usePresence(user?.id);
  return (
    <span className={'presence-wrap' + (size === 'lg' ? ' lg' : '')}>
      <Avatar user={user} size={size} />
      {p?.online && <span className="presence-dot" title="Đang hoạt động" />}
    </span>
  );
}

/** "Đang hoạt động" / "Hoạt động 5 phút trước" (trong 7 ngày) / "" */
export function presenceText(p) {
  if (!p) return '';
  if (p.online) return 'Đang hoạt động';
  if (!p.lastSeenAt) return '';
  const diff = Date.now() - new Date(p.lastSeenAt).getTime();
  if (diff > 7 * 86400_000) return '';
  return 'Hoạt động ' + timeAgo(p.lastSeenAt);
}

export function UserChip({ user, sub }) {
  if (!user) return <span className="muted">Quản trị viên</span>;
  return (
    <Link to={`/users/${user.id}`} className="user-chip">
      <Avatar user={user} />
      <span>
        <strong>{user.fullName}</strong>
        {user.ratingAvg > 0 && <span className="muted"> ★ {Number(user.ratingAvg).toFixed(1)}</span>}
        {sub && <div className="muted">{sub}</div>}
      </span>
    </Link>
  );
}

/** Phân trang offset theo Page<T> của BE. */
export function Pager({ page, onChange }) {
  if (!page || page.totalPages <= 1) return null;
  return (
    <div className="row" style={{ justifyContent: 'center', marginTop: 16 }}>
      <button className="secondary small" disabled={page.page <= 0} onClick={() => onChange(page.page - 1)}>‹ Trước</button>
      <span className="muted">Trang {page.page + 1}/{page.totalPages} · {page.totalItems} kết quả</span>
      <button className="secondary small" disabled={page.page + 1 >= page.totalPages} onClick={() => onChange(page.page + 1)}>Sau ›</button>
    </div>
  );
}

/**
 * Bộ nhớ của các danh sách cursor (bảng tin, bảng tin nhóm): bài đã tải, cursor và vị trí cuộn.
 * Quay lại danh sách (đóng bài, bấm Back…) thì khôi phục đúng chỗ đang xem thay vì tải lại từ đầu.
 */
const listCache = new Map();
const LIST_CACHE_TTL = 10 * 60 * 1000;

function freshCache(key) {
  const c = key ? listCache.get(key) : null;
  return c && Date.now() - c.loadedAt < LIST_CACHE_TTL ? c : null;
}

/** Bỏ bộ nhớ các danh sách có key bắt đầu bằng prefix (vd sau khi đăng/sửa/xóa bài). */
export function invalidateLists(prefix = '') {
  [...listCache.keys()].filter((k) => k.startsWith(prefix)).forEach((k) => listCache.delete(k));
}

/** Danh sách phân trang cursor (bảng tin, bảng tin nhóm, thông báo). cacheKey: ghi nhớ trạng thái khi rời trang. */
export function useCursorList(fetchPage, deps, cacheKey) {
  const initial = freshCache(cacheKey);
  const [items, setItems] = useState(initial ? initial.items : []);
  const [cursor, setCursor] = useState(initial ? initial.cursor : null);
  const [hasMore, setHasMore] = useState(initial ? initial.hasMore : true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const load = useCallback(async (reset) => {
    setLoading(true);
    try {
      const res = await fetchPage(reset ? null : cursor);
      setItems((old) => (reset ? res.items : [...old, ...res.items]));
      setCursor(res.nextCursor);
      setHasMore(!!res.nextCursor);
      setError(null);
      if (reset && cacheKey) listCache.set(cacheKey, { ...(listCache.get(cacheKey) || {}), loadedAt: Date.now(), scrollY: 0 });
    } catch (e) {
      setError(e);
    } finally {
      setLoading(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [cursor, ...deps]);

  // Lần đầu (hoặc bộ nhớ đã cũ) mới tải; đã có bộ nhớ thì dùng lại, không gọi API.
  useEffect(() => {
    if (freshCache(cacheKey)?.items?.length) return;
    load(true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);

  // Ghi nhớ dữ liệu mỗi khi danh sách thay đổi.
  useEffect(() => {
    if (!cacheKey || !items.length) return;
    const c = listCache.get(cacheKey) || { loadedAt: Date.now(), scrollY: 0 };
    listCache.set(cacheKey, { ...c, items, cursor, hasMore });
  }, [cacheKey, items, cursor, hasMore]);

  // Khôi phục vị trí cuộn khi quay lại; ghi nhớ vị trí trong lúc cuộn.
  useLayoutEffect(() => {
    const c = freshCache(cacheKey);
    if (c?.scrollY) window.scrollTo(0, c.scrollY);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [cacheKey]);
  useEffect(() => {
    if (!cacheKey) return undefined;
    const onScroll = () => {
      const c = listCache.get(cacheKey);
      // đang mở bài dạng lớp phủ (body khóa cuộn) thì không ghi đè vị trí
      if (c && document.body.style.overflow !== 'hidden') c.scrollY = window.scrollY;
    };
    window.addEventListener('scroll', onScroll, { passive: true });
    return () => window.removeEventListener('scroll', onScroll);
  }, [cacheKey]);

  return { items, setItems, hasMore, loading, error, loadMore: () => load(false), reload: () => load(true) };
}

/**
 * Lướt vô hạn: một "điểm canh" ở cuối danh sách, khi cuộn tới gần (cách 800px) thì tự tải trang kế tiếp.
 * Nếu tải lỗi thì hiện nút thử lại.
 */
export function LoadMore({ list }) {
  const sentinel = useRef(null);
  const loadRef = useRef(list.loadMore);
  loadRef.current = list.loadMore;
  // The first page is loaded by useCursorList itself; loading it here as well would list the same posts twice.
  const canLoad = list.items.length > 0 && list.hasMore && !list.loading && !list.error;

  useEffect(() => {
    if (!canLoad || !sentinel.current) return undefined;
    const io = new IntersectionObserver((entries) => {
      if (entries[0].isIntersecting) loadRef.current();
    }, { rootMargin: '800px 0px' });
    io.observe(sentinel.current);
    return () => io.disconnect();
  }, [canLoad, list.items.length]);

  if (!list.hasMore) return list.items.length ? <div className="empty small">Bạn đã xem hết bài viết</div> : null;
  return (
    <div ref={sentinel} className="row" style={{ justifyContent: 'center', margin: '16px 0', minHeight: 40 }}>
      {list.error
        ? <button className="secondary" onClick={list.loadMore}>Tải lỗi — thử lại</button>
        : <span className="muted">Đang tải thêm…</span>}
    </div>
  );
}

/** Upload ảnh qua UPL-01; value = [{url, thumbnailUrl}]. */
export function ImageUploader({ purpose, value, onChange, max }) {
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const onFiles = async (e) => {
    const files = [...e.target.files];
    e.target.value = '';
    if (!files.length) return;
    setBusy(true);
    try {
      const res = await api.upload(purpose, files.slice(0, Math.max(0, max - value.length)));
      onChange([...value, ...res]);
    } catch (err) {
      toast.error(err);
    } finally {
      setBusy(false);
    }
  };
  return (
    <div className="stack">
      <div className="upload-list">
        {value.map((img, i) => (
          <div className="item" key={img.url}>
            <img src={img.thumbnailUrl || img.url} alt="" />
            <button type="button" className="small" onClick={() => onChange(value.filter((_, j) => j !== i))}>×</button>
          </div>
        ))}
      </div>
      {value.length < max && (
        <label className="btn secondary small" style={{ width: 'fit-content' }}>
          {busy ? 'Đang tải ảnh…' : `+ Thêm ảnh (${value.length}/${max})`}
          <input type="file" accept="image/jpeg,image/png,image/webp" multiple={max > 1} hidden onChange={onFiles} />
        </label>
      )}
      <div className="muted">jpg / png / webp, tối đa 5 MB mỗi ảnh. Ảnh được bỏ EXIF/GPS khi lưu.</div>
    </div>
  );
}

export function Modal({ title, onClose, children }) {
  return (
    <div className="modal-bg" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <div className="row between" style={{ marginBottom: 12 }}>
          <h2 style={{ margin: 0 }}>{title}</h2>
          <button className="ghost" onClick={onClose}>✕</button>
        </div>
        {children}
      </div>
    </div>
  );
}

/** RPT-01 — nút báo cáo vi phạm cho mọi loại đối tượng. */
export function ReportButton({ targetType, targetId, label = 'Báo cáo', className = 'ghost small' }) {
  const toast = useToast();
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState('SCAM');
  const [description, setDescription] = useState('');
  const [images, setImages] = useState([]);
  const submit = async (e) => {
    e.preventDefault();
    try {
      await api.post('/reports', { targetType, targetId, reason, description, imageUrls: images.map((i) => i.url) });
      toast.push('Đã gửi báo cáo, quản trị viên sẽ xem xét');
      setOpen(false);
    } catch (err) {
      toast.error(err);
    }
  };
  return (
    <>
      <button className={className} onClick={() => setOpen(true)}>⚑ {label}</button>
      {open && (
        <Modal title={`Báo cáo ${targetType}`} onClose={() => setOpen(false)}>
          <form onSubmit={submit}>
            <div className="field">
              <label>Lý do</label>
              <select value={reason} onChange={(e) => setReason(e.target.value)}>
                {Object.entries(REPORT_REASONS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
              </select>
            </div>
            <div className="field">
              <label>Mô tả</label>
              <textarea maxLength={1000} value={description} onChange={(e) => setDescription(e.target.value)} />
            </div>
            <div className="field">
              <label>Ảnh bằng chứng (tối đa 2)</label>
              <ImageUploader purpose="REPORT" value={images} onChange={setImages} max={2} />
            </div>
            <button className="full">Gửi báo cáo</button>
          </form>
        </Modal>
      )}
    </>
  );
}

export function Field({ label, children }) {
  return (
    <div className="field">
      <label>{label}</label>
      {children}
    </div>
  );
}
