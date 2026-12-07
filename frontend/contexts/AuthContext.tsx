"use client";

import React, { createContext, useContext, useEffect, useState } from "react";
import { apiFetch, clearTokens, getToken, setTokens } from "@/services/api";
import type { User } from "@/types";

interface Toast {
  id: number;
  message: string;
  type: "success" | "error" | "info";
}

interface AuthContextType {
  user: User | null;
  loading: boolean;
  theme: "dark" | "light";
  toggleTheme: () => void;
  login: (email: string, password: string) => Promise<void>;
  register: (full_name: string, email: string, password: string) => Promise<void>;
  logout: () => void;
  refreshUser: () => Promise<void>;
  notify: (message: string, type?: "success" | "error" | "info") => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [theme, setTheme] = useState<"dark" | "light">("dark");
  const [toasts, setToasts] = useState<Toast[]>([]);

  const notify = (message: string, type: "success" | "error" | "info" = "info") => {
    const id = Date.now();
    setToasts((prev) => [...prev, { id, message, type }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 4000);
  };

  const refreshUser = async () => {
    const token = getToken();
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const data = await apiFetch<User>("/profile");
      setUser(data);
      if (data.preferences?.theme === "light") {
        setTheme("light");
        document.documentElement.classList.add("light");
      } else {
        setTheme("dark");
        document.documentElement.classList.remove("light");
      }
    } catch {
      clearTokens();
      setUser(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshUser();
  }, []);

  const toggleTheme = () => {
    const next = theme === "dark" ? "light" : "dark";
    setTheme(next);
    if (next === "light") {
      document.documentElement.classList.add("light");
    } else {
      document.documentElement.classList.remove("light");
    }
    if (user) {
      apiFetch("/preferences", {
        method: "PUT",
        body: JSON.stringify({ theme: next }),
      }).catch(() => {});
    }
  };

  const login = async (email: string, password: string) => {
    const res = await apiFetch("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    setTokens(res.access_token, res.refresh_token);
    setUser(res.user);
    notify("Welcome back!", "success");
  };

  const register = async (full_name: string, email: string, password: string) => {
    const res = await apiFetch("/auth/register", {
      method: "POST",
      body: JSON.stringify({ full_name, email, password }),
    });
    setTokens(res.access_token, res.refresh_token);
    setUser(res.user);
    notify("Account created successfully!", "success");
  };

  const logout = () => {
    apiFetch("/auth/logout", { method: "POST" }).catch(() => {});
    clearTokens();
    setUser(null);
    notify("Signed out.", "info");
  };

  return (
    <AuthContext.Provider
      value={{ user, loading, theme, toggleTheme, login, register, logout, refreshUser, notify }}
    >
      {children}
      <div className="fixed bottom-4 right-4 z-50 flex flex-col gap-2">
        {toasts.map((t) => (
          <div
            key={t.id}
            className={`rounded-xl px-4 py-3 text-sm font-medium shadow-lg border backdrop-blur-md transition-all ${
              t.type === "error"
                ? "bg-rose-950/90 border-rose-500/40 text-rose-100"
                : t.type === "success"
                ? "bg-emerald-950/90 border-emerald-500/40 text-emerald-100"
                : "bg-slate-900/90 border-indigo-500/40 text-slate-100"
            }`}
          >
            {t.message}
          </div>
        ))}
      </div>
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
