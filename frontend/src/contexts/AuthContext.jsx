// src/contexts/AuthContext.jsx
import React, { createContext, useContext, useState, useEffect, useCallback } from "react";
import { api } from "../lib/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser]       = useState(null);
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    try   { setUser(await api.me()); }
    catch { setUser(null); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => { refresh(); }, [refresh]);

  const login  = async (email, password) => {
    const { user: u } = await api.login({ email, password });
    setUser(u); return u;
  };
  const logout = async () => { await api.logout().catch(() => {}); setUser(null); };

  return (
    <AuthContext.Provider value={{
      user, loading, login, logout, refresh,
      isAdmin:    user?.role === "admin",
      isOperador: ["admin","operador"].includes(user?.role),
    }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
