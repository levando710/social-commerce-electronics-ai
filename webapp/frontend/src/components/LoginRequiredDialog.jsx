import { createContext, useCallback, useContext, useId, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import Button from './ui/Button.jsx';
import Modal from './ui/Modal.jsx';
import './LoginRequiredDialog.css';

const LoginRequiredContext = createContext(() => {});

/** "Đăng nhập để tiếp tục" (flow 02, state 1). `useRequireLogin()` returns the function that opens it. */
export function LoginRequiredProvider({ children }) {
  const [open, setOpen] = useState(false);
  const show = useCallback(() => setOpen(true), []);
  return (
    <LoginRequiredContext.Provider value={show}>
      {children}
      {open && <LoginRequiredDialog onClose={() => setOpen(false)} />}
    </LoginRequiredContext.Provider>
  );
}

export const useRequireLogin = () => useContext(LoginRequiredContext);

function LoginRequiredDialog({ onClose }) {
  const titleId = useId();
  const location = useLocation();
  const from = location.pathname + location.search;
  return (
    <Modal onClose={onClose} hideClose labelledBy={titleId} className="ui-login-required">
      <span className="ui-login-required__icon" aria-hidden="true">?</span>
      <h2 className="ui-login-required__title" id={titleId}>Đăng nhập để tiếp tục</h2>
      <p className="ui-login-required__text">Bạn cần đăng nhập để bình luận, lưu bài hoặc nhắn tin với người bán.</p>
      <div className="ui-login-required__actions">
        <Button as={Link} to="/login" state={{ from }} onClick={onClose}>Đăng nhập</Button>
        <Button as={Link} to="/register" variant="secondary" onClick={onClose}>Tạo tài khoản</Button>
      </div>
    </Modal>
  );
}
