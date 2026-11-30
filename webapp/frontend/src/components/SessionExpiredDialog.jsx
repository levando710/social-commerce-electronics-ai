import { useEffect, useRef, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { onSessionExpired } from '../api/client.js';
import { useAuth } from '../context/AuthContext.jsx';
import ConfirmDialog from './ui/ConfirmDialog.jsx';

/** Told when a refresh fails (or the token stops being accepted); AuthContext has already dropped the session. */
export default function SessionExpiredDialog() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const here = useRef(null);
  here.current = location.pathname + location.search;
  const [from, setFrom] = useState(null);

  // The path is read when the session ends, before a protected page redirects to the login screen.
  // On the login screen there is nothing to say: the visitor is already where the dialog would send them.
  useEffect(() => onSessionExpired(() => {
    if (!here.current.startsWith('/login')) setFrom((old) => old ?? here.current);
  }), []);
  useEffect(() => { if (user) setFrom(null); }, [user]);

  if (from === null) return null;
  const login = () => {
    setFrom(null);
    navigate('/login', { state: { from: from.startsWith('/login') ? '/' : from } });
  };
  return (
    <ConfirmDialog
      tone="warning" icon="clock" centered hideCancel
      title="Phiên đăng nhập đã hết hạn" text="Vui lòng đăng nhập lại để tiếp tục."
      confirmLabel="Đăng nhập lại" onConfirm={login} onCancel={() => setFrom(null)}
    />
  );
}
