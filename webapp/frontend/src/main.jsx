import React from 'react';
import ReactDOM from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext.jsx';
import { RealtimeProvider } from './context/RealtimeContext.jsx';
import { ToastProvider } from './context/ToastContext.jsx';
// Stylesheet order matters: tokens, base, legacy CSS, then App (so component CSS comes after the legacy files).
import './styles/tokens.css';
import './styles/base.css';
import './styles.css';
import './social.css';
import './ai.css';
import './styles/shared.css';
import App from './App.jsx';

// Ứng dụng tự khôi phục vị trí cuộn của bảng tin (xem useCursorList), không để trình duyệt tự cuộn khi Back.
if ('scrollRestoration' in window.history) window.history.scrollRestoration = 'manual';

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <BrowserRouter>
      <ToastProvider>
        <AuthProvider>
          <RealtimeProvider>
            <App />
          </RealtimeProvider>
        </AuthProvider>
      </ToastProvider>
    </BrowserRouter>
  </React.StrictMode>,
);
