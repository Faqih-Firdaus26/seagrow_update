import { useState, useCallback } from 'react';
import { apiLogin, setToken, clearToken, getToken } from '../config/api';

export function useAuth() {
  const [token, setTok]     = useState<string | null>(getToken);
  const [loading, setLoad]  = useState(false);
  const [error, setError]   = useState('');

  const login = useCallback(async (username: string, password: string) => {
    setLoad(true); setError('');
    try {
      const res = await apiLogin(username, password);
      setToken(res.data.token);
      setTok(res.data.token);
      return true;
    } catch (e: any) {
      setError(e.message || 'Login gagal');
      return false;
    } finally {
      setLoad(false);
    }
  }, []);

  const logout = useCallback(() => {
    clearToken();
    setTok(null);
  }, []);

  return { token, isLoggedIn: !!token, loading, error, login, logout };
}
