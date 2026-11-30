// Client gọi BE /api/v1. Tự gắn Bearer token, tự làm mới khi gặp 401 TOKEN_EXPIRED,
// ném ApiError { status, code, message, details, extra } theo format lỗi chung của BE.

const BASE = '/api/v1';
const ACCESS_KEY = 'tm_access';
const REFRESH_KEY = 'tm_refresh';

export class ApiError extends Error {
  constructor(status, error) {
    super(error?.message || `Lỗi HTTP ${status}`);
    this.status = status;
    this.code = error?.code || 'HTTP_' + status;
    this.details = error?.details || [];
    this.extra = error || {};
  }
}

const listeners = new Set();
/** Đăng ký nhận sự kiện khi phiên kết thúc (refresh thất bại). */
export function onSessionExpired(fn) {
  listeners.add(fn);
  return () => listeners.delete(fn);
}

export const tokens = {
  get access() { return localStorage.getItem(ACCESS_KEY); },
  get refresh() { return localStorage.getItem(REFRESH_KEY); },
  set(access, refresh) {
    if (access) localStorage.setItem(ACCESS_KEY, access); else localStorage.removeItem(ACCESS_KEY);
    if (refresh !== undefined) {
      if (refresh) localStorage.setItem(REFRESH_KEY, refresh); else localStorage.removeItem(REFRESH_KEY);
    }
  },
  clear() { this.set(null, null); },
};

/** Thời điểm hết hạn của access token (ms) — đọc từ payload JWT. */
export function accessExpiresAt() {
  const t = tokens.access;
  if (!t) return 0;
  try {
    const payload = JSON.parse(atob(t.split('.')[1].replace(/-/g, '+').replace(/_/g, '/')));
    return payload.exp * 1000;
  } catch {
    return 0;
  }
}

let refreshing = null;

/** Làm mới token (dùng chung một promise khi nhiều request cùng hết hạn). */
export function refreshTokens() {
  if (!refreshing) {
    refreshing = (async () => {
      let status = 0; // stays 0 when the server could not be reached
      try {
        const res = await fetch(BASE + '/auth/refresh', {
          method: 'POST',
          credentials: 'include',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ refreshToken: tokens.refresh }),
        });
        status = res.status;
        const json = await res.json().catch(() => null);
        if (!res.ok || !json?.success) throw new ApiError(res.status, json?.error);
        tokens.set(json.data.accessToken, json.data.refreshToken);
        return true;
      } catch {
        // only a refusal ends the session; a restart or lost network is tried again later
        if (status >= 400 && status < 500 && status !== 429) {
          tokens.clear();
          listeners.forEach((fn) => fn());
        }
        return false;
      } finally {
        setTimeout(() => { refreshing = null; }, 0);
      }
    })();
  }
  return refreshing;
}

async function request(method, url, body, opts = {}) {
  const headers = {};
  const isForm = body instanceof FormData;
  if (body !== undefined && !isForm) headers['Content-Type'] = 'application/json';
  if (tokens.access && !opts.anonymous) headers.Authorization = 'Bearer ' + tokens.access;
  if (opts.stream) headers.Accept = 'text/event-stream, application/json';

  const res = await fetch(BASE + url, {
    method,
    headers,
    credentials: 'include',
    signal: opts.signal,
    body: body === undefined ? undefined : isForm ? body : JSON.stringify(body),
  });

  if (res.status === 401 && !opts.retried && !url.startsWith('/auth/refresh')) {
    const err = await res.clone().json().catch(() => null);
    const code = err?.error?.code;
    if (code === 'TOKEN_EXPIRED' && (await refreshTokens())) {
      return request(method, url, body, { ...opts, retried: true });
    }
    if (code === 'UNAUTHORIZED' && tokens.access && method === 'GET') {
      // token không còn hợp lệ (vd DB bị reset) → bỏ token, thử lại như khách
      tokens.clear();
      listeners.forEach((fn) => fn());
      return request(method, url, body, { ...opts, retried: true });
    }
  }

  if (opts.stream && res.ok && res.headers.get('Content-Type')?.includes('text/event-stream')) return res;
  if (res.status === 204 && !opts.stream) return null;
  const json = await res.json().catch(() => null);
  if (opts.stream || !res.ok || !json || json.success === false) throw new ApiError(res.status, json?.error);
  return json.data;
}

export const api = {
  get: (url, params, opts) => request('GET', url + query(params), undefined, opts),
  post: (url, body, opts) => request('POST', url, body ?? {}, opts),
  put: (url, body) => request('PUT', url, body ?? {}),
  patch: (url, body) => request('PATCH', url, body ?? {}),
  del: (url) => request('DELETE', url),
  upload: (purpose, files) => {
    const fd = new FormData();
    fd.append('purpose', purpose);
    [...files].forEach((f) => fd.append('files', f));
    return request('POST', '/uploads/images', fd);
  },
};

export function query(params) {
  if (!params) return '';
  const q = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v === undefined || v === null || v === '') return;
    if (Array.isArray(v)) v.forEach((x) => q.append(k, x));
    else q.append(k, v);
  });
  const s = q.toString();
  return s ? '?' + s : '';
}
