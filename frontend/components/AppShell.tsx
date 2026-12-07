"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  Bell,
  Bot,
  CreditCard,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  Package,
  ShieldCheck,
  ShoppingCart,
  Store,
  Sun,
  User as UserIcon,
  Users,
  X,
} from "lucide-react";
import { GroupBiteLogo } from "@/components/GroupBiteLogo";
import { useAuth } from "@/hooks/useAuth";
import { apiRequest } from "@/services/api";
import { cn } from "@/lib/utils";

interface NotificationItem {
  id: string;
  title: string;
  message: string;
  is_read: boolean;
  link_url?: string | null;
  created_at: string;
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { user, logout } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [darkMode, setDarkMode] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);

  useEffect(() => {
    const saved = localStorage.getItem("groupbite_dark_mode") === "true";
    setDarkMode(saved);
    document.documentElement.classList.toggle("dark", saved);
  }, []);

  const toggleDarkMode = () => {
    const next = !darkMode;
    setDarkMode(next);
    localStorage.setItem("groupbite_dark_mode", String(next));
    document.documentElement.classList.toggle("dark", next);
  };

  useEffect(() => {
    if (!user) return;
    apiRequest<{ unread_count: number; items: NotificationItem[] }>("/api/notifications")
      .then((res) => {
        setUnreadCount(res.unread_count);
        setNotifications(res.items.slice(0, 6));
      })
      .catch(() => {});
  }, [user, pathname]);

  const markRead = async (id: string, linkUrl?: string | null) => {
    try {
      await apiRequest(`/api/notifications/${id}/read`, { method: "PUT" });
      setNotifications((prev) => prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)));
      setUnreadCount((c) => Math.max(0, c - 1));
    } catch {
      // ignore
    }
    setNotifOpen(false);
    if (linkUrl) router.push(linkUrl);
  };

  const navLinks = [
    { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
    { href: "/restaurants", label: "Restaurants", icon: Store },
    { href: "/groups", label: "Group Orders", icon: Users },
    { href: "/cart", label: "Shared Cart", icon: ShoppingCart },
    { href: "/ai-assistant", label: "BiteBot AI", icon: Bot },
    { href: "/checkout", label: "Checkout", icon: CreditCard },
    { href: "/orders", label: "Order Tracking", icon: Package },
    { href: "/profile", label: "Profile", icon: UserIcon },
  ];

  if (user?.role === "platform_admin") {
    navLinks.push({ href: "/admin", label: "Admin Console", icon: ShieldCheck });
  }

  const handleLogout = () => {
    logout();
    router.push("/login");
  };

  const SidebarContent = () => (
    <div className="flex flex-col h-full bg-[#14213D] text-white">
      <div className="p-5 border-b border-white/10 flex items-center justify-between">
        <Link href="/dashboard" onClick={() => setMobileOpen(false)}>
          <GroupBiteLogo dark />
        </Link>
        <button
          onClick={() => setMobileOpen(false)}
          className="lg:hidden text-slate-300 hover:text-white"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <nav className="flex-1 p-3 space-y-1 overflow-y-auto">
        {navLinks.map((item) => {
          const Icon = item.icon;
          const active =
            pathname === item.href ||
            (item.href === "/groups" && pathname.startsWith("/group/"));
          return (
            <Link
              key={item.href}
              href={item.href}
              onClick={() => setMobileOpen(false)}
              className={cn(
                "flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all",
                active
                  ? "bg-[#FC8019] text-white shadow-sm"
                  : "text-slate-300 hover:bg-white/10 hover:text-white"
              )}
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span>{item.label}</span>
            </Link>
          );
        })}
      </nav>

      <div className="p-4 border-t border-white/10 space-y-3">
        {user && (
          <div className="rounded-xl bg-white/5 p-3">
            <p className="text-sm font-semibold truncate">{user.full_name}</p>
            <p className="text-xs text-slate-400 truncate">{user.email}</p>
            <span className="mt-1.5 inline-block rounded-full bg-[#FC8019]/20 text-[#FC8019] px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider">
              {user.role.replace("_", " ")}
            </span>
          </div>
        )}
        <button
          onClick={handleLogout}
          className="w-full flex items-center gap-2.5 px-3 py-2 rounded-xl text-sm font-medium text-slate-300 hover:bg-red-500/20 hover:text-red-200 transition-colors"
        >
          <LogOut className="h-4 w-4" />
          <span>Sign Out</span>
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-[#F8F9FC] dark:bg-slate-950">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:block w-64 shrink-0 sticky top-0 h-screen">
        <SidebarContent />
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="w-72 h-full shadow-2xl">
            <SidebarContent />
          </div>
          <div
            className="flex-1 bg-black/50"
            onClick={() => setMobileOpen(false)}
          />
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-30 h-16 bg-white/90 dark:bg-slate-900/90 backdrop-blur border-b border-slate-200/70 dark:border-slate-800 px-4 sm:px-6 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-2 rounded-xl text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800"
              aria-label="Open navigation menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="hidden sm:block">
              <p className="text-xs font-medium text-slate-400">
                Eat Together. Pay Separately. Order Smarter.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={toggleDarkMode}
              className="p-2 rounded-xl text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800"
              title="Toggle theme"
            >
              {darkMode ? <Sun className="h-5 w-5" /> : <Moon className="h-5 w-5" />}
            </button>

            <div className="relative">
              <button
                onClick={() => setNotifOpen((v) => !v)}
                className="relative p-2 rounded-xl text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800"
                title="Notifications"
              >
                <Bell className="h-5 w-5" />
                {unreadCount > 0 && (
                  <span className="absolute top-1 right-1 h-4 min-w-[16px] px-1 rounded-full bg-[#FC8019] text-white text-[10px] font-bold flex items-center justify-center">
                    {unreadCount}
                  </span>
                )}
              </button>

              {notifOpen && (
                <div className="absolute right-0 mt-2 w-80 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-card p-3 z-50">
                  <div className="flex items-center justify-between pb-2 mb-2 border-b border-slate-100 dark:border-slate-800">
                    <span className="text-sm font-bold text-[#14213D] dark:text-white">
                      Notifications
                    </span>
                    <span className="text-xs text-slate-400">{unreadCount} unread</span>
                  </div>
                  {notifications.length === 0 ? (
                    <p className="text-xs text-slate-500 py-4 text-center">No notifications yet.</p>
                  ) : (
                    <div className="space-y-1.5 max-h-72 overflow-y-auto">
                      {notifications.map((n) => (
                        <button
                          key={n.id}
                          onClick={() => markRead(n.id, n.link_url)}
                          className={cn(
                            "w-full text-left p-2.5 rounded-xl transition-colors",
                            n.is_read
                              ? "hover:bg-slate-50 dark:hover:bg-slate-800/50"
                              : "bg-orange-50/70 dark:bg-orange-950/20 hover:bg-orange-50"
                          )}
                        >
                          <p className="text-xs font-semibold text-[#14213D] dark:text-white">
                            {n.title}
                          </p>
                          <p className="text-xs text-slate-500 dark:text-slate-400 line-clamp-2 mt-0.5">
                            {n.message}
                          </p>
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>

            <Link
              href="/ai-assistant"
              className="hidden sm:inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-orange-50 dark:bg-orange-950/40 text-[#FC8019] text-xs font-semibold hover:bg-orange-100 transition-colors"
            >
              <Bot className="h-4 w-4" />
              Ask BiteBot
            </Link>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">
          {children}
        </main>
      </div>
    </div>
  );
}
