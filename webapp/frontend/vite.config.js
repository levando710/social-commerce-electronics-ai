import { createLogger, defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// Backend chạy ở 8080. Proxy để FE và BE cùng origin (localhost:3000) → cookie refresh_token
// (Path=/api/v1/auth, SameSite=Strict) hoạt động mà không cần cấu hình CORS credentials.
const BACKEND = process.env.BACKEND_URL || 'http://localhost:8080';

// Khi trình duyệt đóng WebSocket đột ngột (tải lại trang, hot reload, server đóng phiên lúc token hết hạn),
// proxy ghi "ws proxy socket error: ECONNABORTED/ECONNRESET/EPIPE" — vô hại, client tự kết nối lại.
// Chỉ ẩn đúng loại log này, mọi lỗi proxy khác vẫn in ra.
const logger = createLogger();
const logError = logger.error;
logger.error = (msg, options) => {
  const text = String(msg) + String(options?.error?.stack ?? '');
  if (text.includes('ws proxy socket error') && /ECONNABORTED|ECONNRESET|EPIPE/.test(text)) return;
  logError(msg, options);
};

export default defineConfig({
  customLogger: logger,
  plugins: [react()],
  server: {
    port: 3000,
    strictPort: true,
    proxy: {
      '/api': { target: BACKEND, changeOrigin: false },
      '/files': { target: BACKEND, changeOrigin: false },
      '/ws': { target: BACKEND.replace(/^http/, 'ws'), ws: true, changeOrigin: false },
    },
  },
});
