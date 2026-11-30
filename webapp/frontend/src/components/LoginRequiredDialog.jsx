import { createContext, useCallback, useContext, useId, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import Alert from './ui/Alert.jsx';
import Button from './ui/Button.jsx';
import Modal from './ui/Modal.jsx';
import './LoginRequiredDialog.css';

const LoginRequiredContext = createContext(() => {});

/**
 * "Đăng nhập để tiếp tục" (flow 02, state 1). `useRequireLogin()` returns the function that opens it;
 * called with 'message' it shows the messaging variant (flow 06, state 1b).
 */
export function LoginRequiredProvider({ children }) {
  const [open, setOpen] = useState(null); // 'any' | 'message'
  // Also used directly as a click handler, so anything but 'message' means the general dialog.
  const show = useCallback((reason) => setOpen(reason === 'message' ? 'message' : 'any'), []);
  return (
    <LoginRequiredContext.Provider value={show}>
      {children}
      {open && <LoginRequiredDialog reason={open} onClose={() => setOpen(null)} />}
    </LoginRequiredContext.Provider>
  );
}

export const useRequireLogin = () => useContext(LoginRequiredContext);

function LoginRequiredDialog({ reason, onClose }) {
  const titleId = useId();
  const location = useLocation();
  const from = location.pathname + location.search;
  if (reason === 'message') {
    return (
      <Modal title="Nhắn tin với người bán" onClose={onClose}>
        <Alert tone="info" icon="lock" title="Đăng nhập để nhắn tin">
          Bạn cần có tài khoản để trò chuyện với người bán.
        </Alert>
        <div className="ui-modal__footer">
          <Button as={Link} to="/login" state={{ from }} block onClick={onClose}>Đăng nhập</Button>
        </div>
      </Modal>
    );
  }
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
