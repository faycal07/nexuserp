"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  ArrowUpRight,
  Briefcase,
  DollarSign,
  FolderKanban,
  Receipt,
  Users,
  Wallet,
} from "lucide-react";
import { PageHeader } from "@/components/PageHeader";
import { StatCard } from "@/components/StatCard";
import { StatusBadge } from "@/components/StatusBadge";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { formatDate, formatMoney, relativeTime, titleCase } from "@/lib/format";
import type { DashboardSummary } from "@/lib/types";

export default function DashboardPage() {
  const { companyVersion, activeCompany } = useAuth();
  const [data, setData] = useState<DashboardSummary | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setError(null);
    apiFetch<DashboardSummary>("/dashboard/summary")
      .then((res) => {
        if (!cancelled) setData(res);
      })
      .catch((err) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load dashboard");
      });
    return () => {
      cancelled = true;
    };
  }, [companyVersion]);

  const currency = data?.company.currency ?? activeCompany?.currency ?? "USD";

  if (error) {
    return (
      <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">
        {error}
      </div>
    );
  }

  if (!data) {
    return (
      <div className="space-y-6">
        <div className="h-10 w-64 animate-pulse rounded-lg bg-slate-200/70" />
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {[...Array(4)].map((_, i) => (
            <div key={i} className="h-28 animate-pulse rounded-xl bg-slate-200/60" />
          ))}
        </div>
      </div>
    );
  }

  const { kpis } = data;
  const maxStageValue = Math.max(1, ...data.pipeline_breakdown.map((s) => s.value));
  const totalTasks = Math.max(1, data.task_breakdown.reduce((acc, t) => acc + t.count, 0));

  return (
    <div>
      <PageHeader
        title="Executive Dashboard"
        description={`Live operational snapshot for ${data.company.name} (${data.company.code})`}
      />

      {/* Top KPI Grid */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Revenue Collected"
          value={formatMoney(kpis.revenue_collected, currency)}
          sublabel={`${formatMoney(kpis.invoiced_total, currency)} total invoiced`}
          icon={DollarSign}
          tone="brand"
        />
        <StatCard
          label="Open Receivables"
          value={formatMoney(kpis.receivables, currency)}
          sublabel={`${formatMoney(kpis.expenses_approved, currency)} approved expenses`}
          icon={Wallet}
          tone="amber"
        />
        <StatCard
          label="CRM Pipeline"
          value={formatMoney(kpis.pipeline_value, currency)}
          sublabel={`${kpis.open_leads} active leads · ${kpis.customer_count} customers`}
          icon={Briefcase}
          tone="navy"
        />
        <StatCard
          label="Workforce & Delivery"
          value={`${kpis.employee_count} staff`}
          sublabel={`${kpis.active_projects} active projects · ${kpis.open_tasks} open tasks`}
          icon={Users}
          tone="navy"
        />
      </div>

      {/* Attention Strip */}
      {(kpis.low_stock_count > 0 || kpis.pending_leaves > 0 || kpis.pending_expenses > 0) && (
        <div className="mt-5 grid grid-cols-1 gap-3 sm:grid-cols-3">
          <Link
            href="/inventory"
            className="flex items-center justify-between rounded-xl border border-amber-200/80 bg-amber-50/70 px-4 py-3 text-sm transition-colors hover:bg-amber-50"
          >
            <span className="flex items-center gap-2 font-medium text-amber-900">
              <AlertTriangle className="h-4 w-4 text-amber-600" />
              {kpis.low_stock_count} low-stock SKU{kpis.low_stock_count === 1 ? "" : "s"}
            </span>
            <ArrowUpRight className="h-4 w-4 text-amber-700" />
          </Link>
          <Link
            href="/accounting"
            className="flex items-center justify-between rounded-xl border border-border bg-surface px-4 py-3 text-sm transition-colors hover:bg-surface-muted"
          >
            <span className="flex items-center gap-2 font-medium text-ink">
              <Receipt className="h-4 w-4 text-ink-subtle" />
              {kpis.pending_expenses} pending expense{kpis.pending_expenses === 1 ? "" : "s"}
            </span>
            <ArrowUpRight className="h-4 w-4 text-ink-subtle" />
          </Link>
          <Link
            href="/hr"
            className="flex items-center justify-between rounded-xl border border-border bg-surface px-4 py-3 text-sm transition-colors hover:bg-surface-muted"
          >
            <span className="flex items-center gap-2 font-medium text-ink">
              <Users className="h-4 w-4 text-ink-subtle" />
              {kpis.pending_leaves} pending leave request{kpis.pending_leaves === 1 ? "" : "s"}
            </span>
            <ArrowUpRight className="h-4 w-4 text-ink-subtle" />
          </Link>
        </div>
      )}

      {/* Charts Row */}
      <div className="mt-6 grid grid-cols-1 gap-5 lg:grid-cols-3">
        {/* CRM Pipeline Breakdown */}
        <div className="rounded-xl border border-border bg-surface p-5 lg:col-span-2">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h2 className="text-sm font-semibold text-ink">Sales Pipeline by Stage</h2>
              <p className="text-xs text-ink-subtle">Expected deal value across CRM stages</p>
            </div>
            <Link href="/crm" className="text-xs font-medium text-brand hover:underline">
              Open CRM
            </Link>
          </div>
          <div className="space-y-3">
            {data.pipeline_breakdown.map((row) => {
              const pct = Math.max(2, Math.round((row.value / maxStageValue) * 100));
              const isWon = row.stage === "won";
              const isLost = row.stage === "lost";
              return (
                <div key={row.stage} className="grid grid-cols-12 items-center gap-3 text-xs">
                  <span className="col-span-3 truncate font-medium text-ink-muted sm:col-span-2">
                    {titleCase(row.stage)}
                  </span>
                  <div className="col-span-5 h-2.5 overflow-hidden rounded-full bg-slate-100 sm:col-span-7">
                    <div
                      className={`h-full rounded-full transition-all duration-500 ${
                        isWon ? "bg-emerald-500" : isLost ? "bg-rose-400" : "bg-teal-600"
                      }`}
                      style={{ width: `${row.value > 0 ? pct : 0}%` }}
                    />
                  </div>
                  <span className="num col-span-4 text-right font-semibold text-ink sm:col-span-3">
                    {formatMoney(row.value, currency)}{" "}
                    <span className="font-normal text-ink-subtle">({row.count})</span>
                  </span>
                </div>
              );
            })}
          </div>
        </div>

        {/* Project Tasks Status */}
        <div className="rounded-xl border border-border bg-surface p-5">
          <div className="mb-4 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <FolderKanban className="h-4 w-4 text-brand" />
              <h2 className="text-sm font-semibold text-ink">Task Distribution</h2>
            </div>
            <Link href="/projects" className="text-xs font-medium text-brand hover:underline">
              Board
            </Link>
          </div>
          <div className="space-y-3.5">
            {data.task_breakdown.map((t) => {
              const pct = Math.round((t.count / totalTasks) * 100);
              return (
                <div key={t.status}>
                  <div className="mb-1 flex items-center justify-between text-xs">
                    <span className="font-medium text-ink-muted">{titleCase(t.status)}</span>
                    <span className="num font-semibold text-ink">
                      {t.count} <span className="font-normal text-ink-subtle">({pct}%)</span>
                    </span>
                  </div>
                  <div className="h-2 overflow-hidden rounded-full bg-slate-100">
                    <div
                      className="h-full rounded-full bg-navy transition-all duration-500"
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
          <div className="mt-5 border-t border-border pt-3 text-xs text-ink-muted">
            Open purchase commitments:{" "}
            <span className="num font-semibold text-ink">
              {formatMoney(kpis.purchase_commitments, currency)}
            </span>
          </div>
        </div>
      </div>

      {/* Bottom Row: Recent Invoices & Audit Log */}
      <div className="mt-6 grid grid-cols-1 gap-5 lg:grid-cols-2">
        <div className="rounded-xl border border-border bg-surface p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-ink">Recent Invoices</h2>
            <Link href="/accounting" className="text-xs font-medium text-brand hover:underline">
              View all
            </Link>
          </div>
          <div className="divide-y divide-border/70">
            {data.recent_invoices.length === 0 ? (
              <p className="py-6 text-center text-sm text-ink-subtle">No invoices issued yet.</p>
            ) : (
              data.recent_invoices.map((inv) => (
                <div key={inv.id} className="flex items-center justify-between gap-3 py-3 text-sm">
                  <div className="min-w-0">
                    <p className="truncate font-medium text-ink">{inv.invoice_number}</p>
                    <p className="truncate text-xs text-ink-subtle">
                      {inv.customer_name} · Due {formatDate(inv.due_date)}
                    </p>
                  </div>
                  <div className="flex shrink-0 items-center gap-3">
                    <span className="num text-sm font-semibold text-ink">
                      {formatMoney(inv.total_amount, currency)}
                    </span>
                    <StatusBadge status={inv.status} />
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        <div className="rounded-xl border border-border bg-surface p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-ink">Recent Audit Activity</h2>
            <Link href="/admin" className="text-xs font-medium text-brand hover:underline">
              Audit log
            </Link>
          </div>
          <div className="space-y-3">
            {data.recent_activity.map((log) => (
              <div key={log.id} className="flex items-start justify-between gap-3 text-xs">
                <div className="min-w-0">
                  <p className="font-medium text-ink">{log.summary}</p>
                  <p className="mt-0.5 text-ink-subtle">
                    {log.user_email ?? "system"} · {log.action}
                  </p>
                </div>
                <span className="shrink-0 text-ink-subtle">{relativeTime(log.created_at)}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
