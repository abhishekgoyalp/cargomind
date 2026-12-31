"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  BarChart3,
  Bot,
  CheckSquare,
  LayoutDashboard,
  LogOut,
  Package,
  Settings,
  ShieldCheck,
} from "lucide-react";
import { getStoredPermissions, getStoredUser, setStoredSession } from "@/services/api";

const navItems = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard, perm: "analytics:read" },
  { href: "/shipments", label: "Shipments", icon: Package, perm: "shipments:read" },
  { href: "/assistant", label: "AI Assistant", icon: Bot, perm: "assistant:chat" },
  { href: "/analytics", label: "Analytics", icon: BarChart3, perm: "analytics:read" },
  { href: "/tasks", label: "Tasks", icon: CheckSquare, perm: "tasks:read" },
  { href: "/approvals", label: "Approvals", icon: ShieldCheck, perm: "notifications:read" },
  { href: "/settings", label: "Settings", icon: Settings, perm: null },
];

const ROLE_BADGE: Record<string, string> = {
  ADMIN: "bg-purple-100 text-purple-800 border-purple-200",
  MANAGER: "bg-blue-100 text-blue-800 border-blue-200",
  ANALYST: "bg-emerald-100 text-emerald-800 border-emerald-200",
  AUDITOR: "bg-slate-100 text-slate-700 border-slate-300",
};

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const [user, setUser] = useState<{ username: string; role: string } | null>(null);
  const [perms, setPerms] = useState<string[]>([]);

  useEffect(() => {
    const sync = () => {
      setUser(getStoredUser());
      setPerms(getStoredPermissions());
    };
    sync();
    window.addEventListener("cargomind-auth-changed", sync);
    return () => window.removeEventListener("cargomind-auth-changed", sync);
  }, []);

  const visibleNav = navItems.filter(
    (item) => item.perm === null || !user || perms.length === 0 || perms.includes(item.perm)
  );

  const handleSignOut = () => {
    setStoredSession(null, null, []);
    router.push("/settings");
  };

  return (
    <div className="min-h-screen flex bg-slate-50">
      <aside className="w-64 shrink-0 bg-slate-900 text-slate-100 flex flex-col">
        <div className="px-6 py-5 border-b border-slate-800">
          <div className="text-lg font-semibold tracking-tight text-white">CargoMind</div>
          <div className="text-xs text-slate-400 mt-0.5">Agentic Logistics Operations</div>
        </div>
        <nav className="flex-1 p-3 space-y-1">
          {visibleNav.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition ${
                  active
                    ? "bg-blue-600 text-white"
                    : "text-slate-300 hover:bg-slate-800 hover:text-white"
                }`}
              >
                <Icon className="w-4 h-4" />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>
        <div className="p-4 border-t border-slate-800 text-[11px] text-slate-400 leading-relaxed">
          Synthetic Prototype · All data marked <code className="text-slate-300">is_synthetic=true</code>.
          Snapshot UTC: <code className="text-slate-300">2026-12-30</code>
        </div>
      </aside>

      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-14 bg-white border-b border-slate-200 px-6 flex items-center justify-between">
          <div className="text-sm font-medium text-slate-700">
            Independent Logistics Operations Command Center
          </div>
          <div className="flex items-center gap-3">
            <span className="inline-flex items-center rounded-full bg-amber-50 px-2.5 py-0.5 text-xs font-medium text-amber-800 border border-amber-200">
              Synthetic Data Only
            </span>
            {user ? (
              <div className="flex items-center gap-2">
                <span className="text-xs font-medium text-slate-700">{user.username}</span>
                <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full border ${ROLE_BADGE[user.role] || ROLE_BADGE.AUDITOR}`}>
                  {user.role}
                </span>
                <button
                  onClick={handleSignOut}
                  title="Sign out"
                  className="inline-flex items-center gap-1 text-xs text-slate-500 hover:text-red-600 ml-1"
                >
                  <LogOut className="w-3.5 h-3.5" />
                </button>
              </div>
            ) : (
              <Link href="/settings" className="text-xs font-medium text-blue-600 hover:text-blue-700">
                Sign In
              </Link>
            )}
          </div>
        </header>
        <main className="flex-1 p-6 max-w-[1440px] w-full mx-auto">{children}</main>
      </div>
    </div>
  );
}
