import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";

import {
  TOKEN_STORAGE_KEY,
  UNAUTHORIZED_EVENT,
  api,
} from "../api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem(TOKEN_STORAGE_KEY));
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(Boolean(token));

  const applySession = useCallback((payload) => {
    localStorage.setItem(TOKEN_STORAGE_KEY, payload.access_token);
    setToken(payload.access_token);
    setUser(payload.user);
    setLoading(false);
  }, []);

  const logout = useCallback(() => {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    setToken(null);
    setUser(null);
    setLoading(false);
  }, []);

  // Restore a persisted session exactly once on mount.
  useEffect(() => {
    const stored = localStorage.getItem(TOKEN_STORAGE_KEY);
    if (!stored) {
      setLoading(false);
      return undefined;
    }

    let active = true;
    setLoading(true);
    api
      .get("/api/auth/me", { token: stored })
      .then((profile) => {
        if (active) {
          setUser(profile);
          setToken(stored);
        }
      })
      .catch(() => {
        if (active) {
          localStorage.removeItem(TOKEN_STORAGE_KEY);
          setToken(null);
          setUser(null);
        }
      })
      .finally(() => {
        if (active) {
          setLoading(false);
        }
      });

    return () => {
      active = false;
    };
    // Mount-only: later token changes come from login/register/logout.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Any 401 from the API client ends the current session.
  useEffect(() => {
    const handleUnauthorized = () => logout();
    window.addEventListener(UNAUTHORIZED_EVENT, handleUnauthorized);
    return () => window.removeEventListener(UNAUTHORIZED_EVENT, handleUnauthorized);
  }, [logout]);

  const login = useCallback(
    async (email, password) => {
      const payload = await api.post("/api/auth/login", { email, password });
      applySession(payload);
      return payload.user;
    },
    [applySession],
  );

  const register = useCallback(
    async ({ full_name, email, password }) => {
      const payload = await api.post("/api/auth/register", {
        full_name,
        email,
        password,
      });
      applySession(payload);
      return payload.user;
    },
    [applySession],
  );

  const value = useMemo(
    () => ({ token, user, loading, login, register, logout }),
    [token, user, loading, login, register, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used inside an AuthProvider");
  }
  return context;
}
