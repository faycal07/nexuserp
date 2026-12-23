"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  Briefcase,
  Building2,
  ChevronDown,
  FolderKanban,
  LayoutDashboard,
  LogOut,
  Menu,
  Package,
  Receipt,
  ShieldCheck,
  ShoppingCart,
  Users,
  X,
} from "lucide-react";
import { useAuth } from "@/lib/auth-context";

interface NavItem {
  label: string;
  href: string;
  icon: React.ElementType;
  perm: string;
}

const NAV_GROUPS: { title: string; items: NavItem[] }[] = [
  {
    title: "Overview",
    items: [
      { label: "Dashboard", href: "/dashboard", icon: LayoutDashboard, perm: "dashboard:view" },
    ],
  },
  {
    title: "Operations",
    items: [
      { label: "CRM & Sales", href: "/crm", icon: Briefcase, perm: "crm:view" },
      { label: "Inventory", href: "/inventory", icon: Package, perm: "inventory:view" },
      { label: "Purchasing", href: "/purchasing", icon: ShoppingCart, perm: "purchasing:view" },
      { label: "Projects", href: "/projects", icon: FolderKanban, perm: "projects:view" },
    ],
  },
  {
    title: "Finance & People",
    items: [
      { label: "Accounting", href: "/accounting", icon: Receipt, perm: "accounting:view" },
      { label: "HR & People", href: "/hr", icon: Users, perm: "hr:view" },
    ],
  },
  {
    title: "Governance",
    items: [
      { label: "Admin & RBAC", href: "/admin", icon: ShieldCheck, perm: "admin:view" },
    ],
  },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const { user, activeCompany, companies, roles, can, logout, switchCompany } = useAuth();
  const pathname = usePathname();
  const router = useRouter();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [switching, setSwitching] = useState(false);

  const handleCompanyChange = async (e: React.ChangeEvent<HTMLSelectElement>) => {
    const id = Number(e.target.value);
    if (!id || id === activeCompany?.id) return;
    setSwitching(true);
    try {
      await switchCompany(id);
    } finally {
      setSwitching(false);
    }
  };

  const handleLogout = () => {
    logout();
    router.replace("/login");
  };

  const initials = (user?.full_name || "U")
    .split(" ")
    .map((p) => p[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

  const SidebarContent = (
    <div className="flex h-full flex-col bg-sidebar text-slate-200">
      {/* Brand */}
      <div className="flex h-16 shrink-0 items-center justify-between border-b border-white/10 px-5">
        <Link href="/dashboard" className="flex items-center gap-2.5" onClick={() => setMobileOpen(false)}>
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-teal-500 font-bold text-slate-950">
            N
          </div>
          <div>
            <p className="text-sm font-semibold leading-none text-white">NexusERP</p>
            <p className="mt-1 text-[10px] font-medium uppercase tracking-widest text-slate-400">
              Enterprise Suite
            </p>
          </div>
        </Link>
        <button
          type="button"
          className="rounded-lg p-1.5 text-slate-400 hover:bg-white/10 hover:text-white lg:hidden"
          onClick={() => setMobileOpen(false)}
          aria-label="Close navigation"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      {/* Navigation groups */}
      <nav className="scroll-slim flex-1 space-y-6 overflow-y-auto px-3 py-5" aria-label="Primary">
        {NAV_GROUPS.map((group) => {
          const visibleItems = group.items.filter((item) => can(item.perm));
          if (visibleItems.length === 0) return null;
          return (
            <div key={group.title}>
              <p className="mb-2 px-2.5 text-[10px] font-semibold uppercase tracking-widest text-slate-400/80">
                {group.title}
              </p>
              <div className="space-y-0.5">
                {visibleItems.map((item) => {
                  const Icon = item.icon;
                  const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
                  return (
                    <Link
                      key={item.href}
                      href={item.href}
                      onClick={() => setMobileOpen(false)}
                      className={`flex items-center gap-3 rounded-lg px-2.5 py-2 text-sm font-medium transition-colors ${
                        active
                          ? "bg-teal-600/20 text-teal-300"
                          : "text-slate-300 hover:bg-sidebar-hover hover:text-white"
                      }`}
                    >
                      <Icon className={`h-4 w-4 shrink-0 ${active ? "text-teal-300" : "text-slate-400"}`} />
                      <span className="truncate">{item.label}</span>
                    </Link>
                  );
                })}
              </div>
            </div>
          );
        })}
      </nav>

      {/* User profile footer */}
      <div className="shrink-0 border-t border-white/10 p-3">
        <div className="flex items-center gap-3 rounded-lg bg-white/5 p-2.5">
          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-teal-600/30 text-xs font-semibold text-teal-200">
            {initials}
          </div>
          <div className="min-w-0 flex-1">
            <p className="truncate text-xs font-semibold text-white">{user?.full_name}</p>
            <p className="truncate text-[11px] text-slate-400">
              {roles[0] ?? (user?.is_superuser ? "Super Admin" : "Member")}
            </p>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            className="rounded-md p-1.5 text-slate-400 transition-colors hover:bg-white/10 hover:text-white"
            title="Sign out"
            aria-label="Sign out"
          >
            <LogOut className="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-canvas">
      {/* Desktop fixed sidebar */}
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-60 lg:block">{SidebarContent}</aside>

      {/* Mobile slide-over drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-slate-900/50 backdrop-blur-[1px]"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative z-10 h-full w-64 max-w-[82vw] shadow-2xl">
            {SidebarContent}
          </aside>
        </div>
      )}

      {/* Main content area */}
      <div className="flex min-w-0 flex-1 flex-col lg:pl-60">
        {/* Top bar */}
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between gap-3 border-b border-border bg-surface/95 px-4 backdrop-blur sm:px-6">
          <div className="flex min-w-0 items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="rounded-lg border border-border p-2 text-ink-muted hover:bg-surface-muted lg:hidden"
              aria-label="Open menu"
            >
              <Menu className="h-4 w-4" />
            </button>

            {/* Active Company Switcher */}
            <div className="relative flex min-w-0 items-center">
              <Building2 className="pointer-events-none absolute left-2.5 h-4 w-4 text-ink-subtle" />
              <select
                value={activeCompany?.id ?? ""}
                onChange={handleCompanyChange}
                disabled={switching || companies.length <= 1}
                aria-label="Active company"
                className="max-w-[210px] appearance-none truncate rounded-lg border border-border bg-surface py-1.5 pl-8 pr-7 text-xs font-semibold text-ink transition-colors hover:border-slate-300 focus:border-brand focus:outline-none sm:max-w-xs sm:text-sm"
              >
                {companies.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name} ({c.code} · {c.currency})
                  </option>
                ))}
              </select>
              <ChevronDown className="pointer-events-none absolute right-2 h-3.5 w-3.5 text-ink-subtle" />
            </div>
          </div>

          <div className="flex shrink-0 items-center gap-2.5">
            {roles.slice(0, 2).map((r) => (
              <span
                key={r}
                className="hidden rounded-md bg-slate-100 px-2 py-1 text-xs font-medium text-ink-muted md:inline-block"
              >
                {r}
              </span>
            ))}
            <span className="inline-flex h-2 w-2 rounded-full bg-emerald-500" title="API connected" />
          </div>
        </header>

        {/* Page body */}
        <main className="mx-auto w-full max-w-[1440px] flex-1 p-4 sm:p-6 lg:p-8">{children}</main>
      </div>
    </div>
  );
}
