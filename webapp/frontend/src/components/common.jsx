import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';
import { api } from '../api/client.js';
import { invalidateLists, listCache, patchItems, subscribePosts } from '../postStore.js';
import { timeAgo } from '../utils.js';
import { usePresence } from '../context/RealtimeContext.jsx';
import UiAvatar from './ui/Avatar.jsx';
import Icon from './ui/Icon.jsx';
import Alert from './ui/Alert.jsx';
import Button from './ui/Button.jsx';
import ReportDialog from './ReportDialog.jsx';

export { ReportDialog };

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
  return <div className="ui-list-note" role="status">Đang tải…</div>;
}

export function ErrorBox({ error }) {
  if (!error) return null;
  return <Alert tone="danger" className="ui-list-error">{error.code} — {error.message}</Alert>;
}

/**
 * Avatar kèm chấm trạng thái hoạt động.
 * Chỉ hiện khi đã đăng nhập; người dùng khác được theo dõi trạng thái qua RealtimeContext.
 */
export function PresenceAvatar({ user, size }) {
  const p = usePresence(user?.id);
  return <UiAvatar user={user} size={size} presence={!!p?.online} />;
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

/** Phân trang offset theo Page<T> của BE. TODO(design): no pager in the design (Q8). */
export function Pager({ page, onChange }) {
  if (!page || page.totalPages <= 1) return null;
  return (
    <div className="ui-pager">
      <Button variant="secondary" size="sm" icon="chevron-left" disabled={page.page <= 0} onClick={() => onChange(page.page - 1)}>
        Trước
      </Button>
      <span className="ui-note">Trang {page.page + 1}/{page.totalPages} · {page.totalItems} kết quả</span>
      <Button variant="secondary" size="sm" disabled={page.page + 1 >= page.totalPages} onClick={() => onChange(page.page + 1)}>
        Sau<Icon name="chevron-right" size="sm" />
      </Button>
    </div>
  );
}

/**
 * Bộ nhớ của các danh sách cursor (bảng tin, bảng tin nhóm): bài đã tải, cursor và vị trí cuộn (postStore.js).
 * Quay lại danh sách (đóng bài, bấm Back…) thì khôi phục đúng chỗ đang xem thay vì tải lại từ đầu.
 */
const LIST_CACHE_TTL = 10 * 60 * 1000;

function freshCache(key) {
  const c = key ? listCache.get(key) : null;
  // An empty list is cached without items; it is loaded again.
  return c?.items && Date.now() - c.loadedAt < LIST_CACHE_TTL ? c : null;
}

export { invalidateLists };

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

  // A post changed elsewhere (overlay, another card): keep the mounted list in step.
  useEffect(() => subscribePosts((postId, patch) => setItems((old) => patchItems(old, postId, patch))), []);

  // Ghi nhớ dữ liệu mỗi khi danh sách thay đổi. Mục đã bị invalidateLists() bỏ thì không tạo lại.
  useEffect(() => {
    const c = cacheKey && listCache.get(cacheKey);
    if (!c || !items.length) return;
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

  // True until there is an answer to show: lists must not call themselves empty before that.
  const waiting = loading || (hasMore && !error);

  return { items, setItems, hasMore, loading, waiting, error, loadMore: () => load(false), reload: () => load(true) };
}

/**
 * Lướt vô hạn: một "điểm canh" ở cuối danh sách, khi cuộn tới gần (cách 800px) thì tự tải trang kế tiếp.
 * Nếu tải lỗi thì hiện nút thử lại.
 */
export function LoadMore({ list, endText = 'Bạn đã xem hết bài viết' }) {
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

  if (!list.hasMore) return list.items.length && endText ? <div className="ui-list-note">{endText}</div> : null;
  return (
    <div ref={sentinel} className="ui-pager ui-pager--more">
      {list.error
        ? <Button variant="secondary" size="sm" icon="refresh" onClick={list.loadMore}>Tải lỗi — thử lại</Button>
        : <span className="ui-note">Đang tải thêm…</span>}
    </div>
  );
}
