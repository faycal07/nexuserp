import type { LucideIcon } from "lucide-react";

interface StatCardProps {
  label: string;
  value: string;
  sublabel?: string;
  icon: LucideIcon;
  tone?: "brand" | "navy" | "amber" | "rose";
}

const ICON_TONE = {
  brand: "bg-teal-50 text-teal-700",
  navy: "bg-slate-100 text-slate-700",
  amber: "bg-amber-50 text-amber-700",
  rose: "bg-rose-50 text-rose-700",
};

export function StatCard({ label, value, sublabel, icon: Icon, tone = "navy" }: StatCardProps) {
  return (
    <div className="rounded-xl border border-border bg-surface p-5 shadow-[0_1px_2px_rgba(15,23,42,0.03)] transition-colors hover:border-slate-300">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-xs font-medium uppercase tracking-wide text-ink-subtle">{label}</p>
          <p className="num mt-2 truncate text-2xl font-semibold tracking-tight text-ink">
            {value}
          </p>
        </div>
        <div className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg ${ICON_TONE[tone]}`}>
          <Icon className="h-4 w-4" strokeWidth={2} />
        </div>
      </div>
      {sublabel && <p className="mt-2 truncate text-xs text-ink-muted">{sublabel}</p>}
    </div>
  );
}
