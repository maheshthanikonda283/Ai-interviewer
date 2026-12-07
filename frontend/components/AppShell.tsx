"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  BarChart3,
  Bell,
  BookOpen,
  Briefcase,
  Code2,
  FileText,
  History,
  LayoutDashboard,
  LogOut,
  Menu,
  Mic,
  Moon,
  Settings,
  Sparkles,
  Sun,
  User as UserIcon,
  X,
} from "lucide-react";
import { useAuth } from "@/contexts/AuthContext";
import { apiFetch } from "@/services/api";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/interview/setup", label: "Mock Interview", icon: Mic },
  { href: "/coding", label: "Coding Interview", icon: Code2 },
  { href: "/resume", label: "Resume Analyzer", icon: FileText },
  { href: "/jobs", label: "Job Analyzer", icon: Briefcase },
  { href: "/star-builder", label: "STAR Builder", icon: Sparkles },
  { href: "/coach", label: "Learning Coach", icon: BookOpen },
  { href: "/analytics", label: "Analytics", icon: BarChart3 },
  { href: "/history", label: "History", icon: History },
  { href: "/profile", label: "Profile", icon: UserIcon },
  { href: "/settings", label: "Settings", icon: Settings },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const { user, loading, theme, toggleTheme, logout } = useAuth();
  const pathname = usePathname();
  const router = useRouter();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [notifications, setNotifications] = useState<any[]>([]);
  const [notifOpen, setNotifOpen] = useState(false);

  useEffect(() => {
    if (!loading && !user) {
      router.push("/login");
    } else if (user) {
      apiFetch<any[]>("/notifications").then(setNotifications).catch(() => {});
    }
  }, [loading, user, router]);

  const unreadCount = notifications.filter((n) => !n.is_read).length;
  const markRead = async (id: number) => {
    await apiFetch(`/notifications/${id}/read`, { method: "POST" }).catch(() => {});
    setNotifications((prev) => prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)));
  };

  if (loading || !user) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-950 text-slate-200">
        <div className="animate-pulse flex items-center gap-3 text-sm">
          <Sparkles className="w-5 h-5 text-indigo-400 animate-spin" />
          Loading InterviewGenius AI...
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex bg-slate-950 text-slate-100 light:bg-slate-50 light:text-slate-900">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:flex lg:w-64 lg:flex-col border-r border-white/10 bg-slate-900/60 backdrop-blur-xl p-4">
        <Link href="/dashboard" className="flex items-center gap-2.5 px-2 py-3 mb-4">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-indigo-500 to-violet-600 flex items-center justify-center font-bold text-white shadow-lg shadow-indigo-500/20">
            IG
          </div>
          <div>
            <div className="font-bold text-sm tracking-tight">InterviewGenius</div>
            <div className="text-[11px] text-indigo-400 font-medium">AI Prep Studio</div>
          </div>
        </Link>

        <nav className="flex-1 space-y-1 overflow-y-auto">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href || pathname.startsWith(item.href + "/");
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all ${
                  active
                    ? "bg-indigo-600/20 text-indigo-300 border border-indigo-500/30"
                    : "text-slate-400 hover:text-slate-100 hover:bg-white/5"
                }`}
              >
                <Icon className="w-4 h-4 shrink-0" />
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="pt-4 border-t border-white/10 space-y-2 relative">
          <button
            onClick={() => setNotifOpen(!notifOpen)}
            className="w-full flex items-center justify-between px-3 py-2 rounded-xl text-sm text-slate-400 hover:text-slate-100 hover:bg-white/5"
          >
            <span className="flex items-center gap-3">
              <Bell className="w-4 h-4" />
              Notifications
            </span>
            {unreadCount > 0 && (
              <span className="px-1.5 py-0.5 rounded-full bg-indigo-600 text-white text-[10px] font-bold">
                {unreadCount}
              </span>
            )}
          </button>
          {notifOpen && (
            <div className="absolute bottom-28 left-2 right-2 rounded-xl border border-white/15 bg-slate-900 p-3 shadow-2xl z-40 max-h-60 overflow-y-auto space-y-2">
              <div className="text-xs font-semibold text-slate-300">Recent Notifications</div>
              {notifications.length ? (
                notifications.slice(0, 5).map((n) => (
                  <button
                    key={n.id}
                    onClick={() => markRead(n.id)}
                    className={`w-full text-left p-2 rounded-lg text-xs transition ${
                      n.is_read ? "bg-white/5 text-slate-400" : "bg-indigo-500/15 text-slate-100"
                    }`}
                  >
                    <div className="font-semibold">{n.title}</div>
                    <div className="opacity-80">{n.message}</div>
                  </button>
                ))
              ) : (
                <div className="text-xs text-slate-400">No notifications yet.</div>
              )}
            </div>
          )}
          <button
            onClick={toggleTheme}
            className="w-full flex items-center gap-3 px-3 py-2 rounded-xl text-sm text-slate-400 hover:text-slate-100 hover:bg-white/5"
          >
            {theme === "dark" ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
            {theme === "dark" ? "Light Theme" : "Dark Theme"}
          </button>
          <button
            onClick={() => {
              logout();
              router.push("/login");
            }}
            className="w-full flex items-center gap-3 px-3 py-2 rounded-xl text-sm text-rose-400 hover:bg-rose-500/10"
          >
            <LogOut className="w-4 h-4" />
            Sign Out
          </button>
        </div>
      </aside>

      {/* Mobile Header + Drawer */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="lg:hidden flex items-center justify-between px-4 py-3 border-b border-white/10 bg-slate-900/80 backdrop-blur-md">
          <Link href="/dashboard" className="font-bold text-sm flex items-center gap-2">
            <span className="w-7 h-7 rounded-lg bg-indigo-600 flex items-center justify-center text-white text-xs">IG</span>
            InterviewGenius AI
          </Link>
          <button onClick={() => setMobileOpen(!mobileOpen)} className="p-2 rounded-lg hover:bg-white/10">
            {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        </header>

        {mobileOpen && (
          <div className="lg:hidden border-b border-white/10 bg-slate-900 p-3 space-y-1">
            {NAV_ITEMS.map((item) => {
              const Icon = item.icon;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={() => setMobileOpen(false)}
                  className="flex items-center gap-3 px-3 py-2 rounded-xl text-sm text-slate-300 hover:bg-white/5"
                >
                  <Icon className="w-4 h-4" />
                  {item.label}
                </Link>
              );
            })}
          </div>
        )}

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">{children}</main>
      </div>
    </div>
  );
}
