import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { api, onSessionExpired, tokens } from '../api/client.js';
import { invalidateLists } from '../postStore.js';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [ready, setReady] = useState(false);

  const loadMe = useCallback(async () => {
    if (!tokens.access) {
      setUser(null);
      return null;
    }
    try {
      const me = await api.get('/auth/me');
      setUser(me);
      return me;
    } catch {
      setUser(null);
      return null;
    }
  }, []);

  useEffect(() => {
    loadMe().finally(() => setReady(true));
    return onSessionExpired(() => { invalidateLists(); setUser(null); });
  }, [loadMe]);

  /** Lưu cặp token trả về từ AUTH-02 / AUTH-04. */
  const acceptTokens = useCallback(async (data) => {
    tokens.set(data.accessToken, data.refreshToken);
    invalidateLists(); // cached lists hold the previous viewer's flags
    return loadMe();
  }, [loadMe]);

  const logout = useCallback(async (allDevices = false) => {
    try {
      await api.post('/auth/logout', { refreshToken: tokens.refresh, allDevices });
    } catch {
      /* logout luôn idempotent */
    }
    tokens.clear();
    invalidateLists();
    setUser(null);
  }, []);

  return (
    <AuthContext.Provider value={{ user, ready, isAdmin: user?.role === 'ADMIN', acceptTokens, logout, reload: loadMe }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
