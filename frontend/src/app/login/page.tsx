"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { AlertCircle, ArrowRight, ShieldCheck } from "lucide-react";
import { useAuth } from "@/lib/auth-context";

const DEMO_ACCOUNTS = [
  { role: "Super Admin", email: "admin@nexuserp.io", desc: "All companies & full RBAC" },
  { role: "Sales Manager", email: "sales@nexuserp.io", desc: "CRM, orders & invoicing" },
  { role: "Inventory Manager", email: "inventory@nexuserp.io", desc: "Stock, warehouses & POs" },
  { role: "Finance Manager", email: "finance@nexuserp.io", desc: "Invoices, payments & expenses" },
  { role: "HR Manager", email: "hr@nexuserp.io", desc: "Employees, depts & leaves" },
  { role: "Project Manager", email: "projects@nexuserp.io", desc: "Kanban boards & timesheets" },
];

export default function LoginPage() {
  const { login } = useAuth();
  const router = useRouter();
  const [email, setEmail] = useState("admin@nexuserp.io");
  const [password, setPassword] = useState("Nexus@2026");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await login(email.trim(), password);
      router.replace("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to sign in");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen flex-col bg-canvas lg:flex-row">
      {/* Brand panel */}
      <div className="flex flex-col justify-between bg-sidebar px-6 py-10 text-slate-200 sm:px-12 lg:w-[44%] lg:py-14">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-teal-500 text-lg font-bold text-slate-950">
            N
          </div>
          <div>
            <p className="text-base font-semibold leading-none text-white">NexusERP</p>
            <p className="mt-1 text-[11px] font-medium uppercase tracking-widest text-slate-400">
              Enterprise Suite
            </p>
          </div>
        </div>

        <div className="my-10 max-w-md lg:my-0">
          <h1 className="text-2xl font-semibold tracking-tight text-white sm:text-3xl">
            Run every subsidiary from one secure command center.
          </h1>
          <p className="mt-4 text-sm leading-relaxed text-slate-300">
            Multi-company enterprise resource planning built with Next.js, FastAPI, PostgreSQL, and
            Tailwind CSS v4. Granular role-based access control, rate limiting, and immutable audit
            trails across every module.
          </p>

          <div className="mt-8 grid grid-cols-2 gap-3 text-xs">
            {[
              "Multi-Company Switcher",
              "Fine-Grained RBAC Matrix",
              "CRM to Invoice Automation",
              "Warehouse Stock Ledger",
            ].map((item) => (
              <div
                key={item}
                className="flex items-center gap-2 rounded-lg border border-white/10 bg-white/5 px-3 py-2 text-slate-200"
              >
                <ShieldCheck className="h-3.5 w-3.5 shrink-0 text-teal-400" />
                <span>{item}</span>
              </div>
            ))}
          </div>
        </div>

        <p className="text-xs text-slate-500">
          Protected with JWT rotation, bcrypt hashing, HTTP security headers &amp; API rate limiting.
        </p>
      </div>

      {/* Login form panel */}
      <div className="flex flex-1 items-center justify-center px-5 py-10 sm:px-10">
        <div className="w-full max-w-md">
          <div className="rounded-2xl border border-border bg-surface p-6 shadow-sm sm:p-8">
            <h2 className="text-xl font-semibold tracking-tight text-ink">Sign in to NexusERP</h2>
            <p className="mt-1 text-sm text-ink-muted">Enter your enterprise workspace credentials</p>

            {error && (
              <div className="mt-4 flex items-start gap-2 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2.5 text-sm text-rose-700">
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                <span>{error}</span>
              </div>
            )}

            <form onSubmit={handleSubmit} className="mt-6 space-y-4">
              <div>
                <label htmlFor="email" className="mb-1 block text-xs font-medium text-ink-muted">
                  Work Email
                </label>
                <input
                  id="email"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full rounded-lg border border-border bg-surface px-3.5 py-2.5 text-sm text-ink focus:border-brand focus:outline-none focus:ring-2 focus:ring-brand/15"
                  placeholder="name@nexuserp.io"
                />
              </div>

              <div>
                <label htmlFor="password" className="mb-1 block text-xs font-medium text-ink-muted">
                  Password
                </label>
                <input
                  id="password"
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full rounded-lg border border-border bg-surface px-3.5 py-2.5 text-sm text-ink focus:border-brand focus:outline-none focus:ring-2 focus:ring-brand/15"
                  placeholder="••••••••"
                />
              </div>

              <button
                type="submit"
                disabled={submitting}
                className="flex w-full items-center justify-center gap-2 rounded-lg bg-brand px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-brand-hover disabled:opacity-60"
              >
                {submitting ? "Signing in..." : "Sign in"}
                <ArrowRight className="h-4 w-4" />
              </button>
            </form>
          </div>

          {/* Quick Role Switcher for Testing RBAC */}
          <div className="mt-6">
            <p className="mb-2.5 text-xs font-semibold uppercase tracking-wide text-ink-subtle">
              Quick Demo Roles (Password: Nexus@2026)
            </p>
            <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
              {DEMO_ACCOUNTS.map((acct) => (
                <button
                  key={acct.email}
                  type="button"
                  onClick={() => {
                    setEmail(acct.email);
                    setPassword("Nexus@2026");
                    setError(null);
                  }}
                  className={`rounded-lg border px-3 py-2 text-left transition-colors ${
                    email === acct.email
                      ? "border-brand bg-teal-50/70"
                      : "border-border bg-surface hover:border-slate-300"
                  }`}
                >
                  <p className="text-xs font-semibold text-ink">{acct.role}</p>
                  <p className="truncate text-[11px] text-ink-subtle">{acct.desc}</p>
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
