"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

import { apiClient, setUnauthorizedHandler } from "@/lib/api-client";
import type { AuthUser } from "@/lib/api-client";
import { refreshSession } from "@/lib/session";

export type { AuthUser };

export interface AuthContextValue {
  user: AuthUser | null;
  isLoading: boolean;
  login: (username: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
}

/** Menor que la vida del access (30 min) para que su cookie no llegue a caducar. */
const RENEW_MS = 20 * 60 * 1000;

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  // Cualquier 401 de la API limpia la sesión (el guard redirige).
  useEffect(() => {
    setUnauthorizedHandler(() => setUser(null));
    return () => setUnauthorizedHandler(null);
  }, []);

  // Resuelve la sesión al montar a partir de la cookie httpOnly.
  useEffect(() => {
    let active = true;

    async function resolveSession() {
      setIsLoading(true);
      try {
        const { data } = await apiClient.GET("/auth/me");
        if (active) {
          setUser(data ?? null);
        }
      } catch {
        if (active) {
          setUser(null);
        }
      } finally {
        if (active) {
          setIsLoading(false);
        }
      }
    }

    void resolveSession();
    return () => {
      active = false;
    };
  }, []);

  // Con sesión activa se renueva el access: los enlaces de descarga y las
  // imágenes usan la cookie directamente y no pueden reintentar (RN-19.11).
  const hasSession = user !== null;
  useEffect(() => {
    if (!hasSession) return;
    void refreshSession();
    const timer = setInterval(() => void refreshSession(), RENEW_MS);
    return () => clearInterval(timer);
  }, [hasSession]);

  const login = useCallback(async (username: string, password: string) => {
    await apiClient.POST("/auth/login", {
      body: { username, password },
    });
    const { data } = await apiClient.GET("/auth/me");
    setUser(data ?? null);
  }, []);

  const logout = useCallback(async () => {
    try {
      await apiClient.POST("/auth/logout");
    } finally {
      setUser(null);
    }
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({ user, isLoading, login, logout }),
    [user, isLoading, login, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (context === null) {
    throw new Error("useAuth debe usarse dentro de <AuthProvider>.");
  }
  return context;
}
