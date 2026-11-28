import { createContext, useCallback, useContext, useState } from 'react';

const ToastContext = createContext(null);

export function ToastProvider({ children }) {
  const [items, setItems] = useState([]);

  const push = useCallback((message, opts = {}) => {
    const id = Math.random().toString(36).slice(2);
    setItems((list) => [...list, { id, message, ...opts }]);
    setTimeout(() => setItems((list) => list.filter((t) => t.id !== id)), opts.error ? 6000 : 3500);
  }, []);

  /** Hiển thị lỗi từ ApiError (message tiếng Việt + mã lỗi của BE). */
  const error = useCallback((err) => {
    const details = err?.details?.length ? ' — ' + err.details.map((d) => `${d.field}: ${d.message}`).join('; ') : '';
    const retry = err?.extra?.retryAfter ? ` (thử lại sau ${err.extra.retryAfter}s)` : '';
    push((err?.message || String(err)) + details + retry, { error: true, code: err?.code });
  }, [push]);

  return (
    <ToastContext.Provider value={{ push, error }}>
      {children}
      <div className="toasts">
        {items.map((t) => (
          <div key={t.id} className={'toast' + (t.error ? ' error' : '')}>
            {t.code && <span className="code">{t.code}</span>}
            {t.message}
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export const useToast = () => useContext(ToastContext);
