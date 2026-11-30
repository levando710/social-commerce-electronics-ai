import { createContext, useCallback, useContext, useMemo, useState } from 'react';
import Alert from '../components/ui/Alert.jsx';
import '../components/ui/Toast.css';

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

  // Stable: effects list the toast as a dependency, and a new object each render would run them again.
  const value = useMemo(() => ({ push, error }), [push, error]);

  return (
    <ToastContext.Provider value={value}>
      {children}
      <div className="ui-toasts">
        {items.map((t) => (
          <Alert key={t.id} tone={t.error ? 'danger' : 'info'} icon={t.error ? 'alert-triangle' : 'check'}>
            {t.code && <span className="ui-toasts__code">{t.code}</span>}
            {t.message}
          </Alert>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export const useToast = () => useContext(ToastContext);
