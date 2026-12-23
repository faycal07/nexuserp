import { titleCase } from "@/lib/format";

const TONES: Record<string, string> = {
  paid: "bg-emerald-50 text-emerald-700 ring-emerald-200",
  approved: "bg-emerald-50 text-emerald-700 ring-emerald-200",
  active: "bg-emerald-50 text-emerald-700 ring-emerald-200",
  won: "bg-emerald-50 text-emerald-700 ring-emerald-200",
  received: "bg-emerald-50 text-emerald-700 ring-emerald-200",
  done: "bg-emerald-50 text-emerald-700 ring-emerald-200",
  completed: "bg-emerald-50 text-emerald-700 ring-emerald-200",
  invoiced: "bg-teal-50 text-teal-700 ring-teal-200",
  confirmed: "bg-sky-50 text-sky-700 ring-sky-200",
  sent: "bg-sky-50 text-sky-700 ring-sky-200",
  in_progress: "bg-sky-50 text-sky-700 ring-sky-200",
  qualified: "bg-sky-50 text-sky-700 ring-sky-200",
  proposal: "bg-blue-50 text-blue-700 ring-blue-200",
  negotiation: "bg-amber-50 text-amber-800 ring-amber-200",
  partial: "bg-amber-50 text-amber-800 ring-amber-200",
  pending: "bg-amber-50 text-amber-800 ring-amber-200",
  review: "bg-amber-50 text-amber-800 ring-amber-200",
  on_hold: "bg-amber-50 text-amber-800 ring-amber-200",
  high: "bg-orange-50 text-orange-700 ring-orange-200",
  urgent: "bg-rose-50 text-rose-700 ring-rose-200",
  rejected: "bg-rose-50 text-rose-700 ring-rose-200",
  cancelled: "bg-rose-50 text-rose-700 ring-rose-200",
  lost: "bg-rose-50 text-rose-700 ring-rose-200",
  overdue: "bg-rose-50 text-rose-700 ring-rose-200",
  out: "bg-rose-50 text-rose-700 ring-rose-200",
  in: "bg-emerald-50 text-emerald-700 ring-emerald-200",
  adjustment: "bg-slate-100 text-slate-700 ring-slate-200",
  draft: "bg-slate-100 text-slate-600 ring-slate-200",
  new: "bg-slate-100 text-slate-700 ring-slate-200",
  todo: "bg-slate-100 text-slate-700 ring-slate-200",
  low: "bg-slate-100 text-slate-600 ring-slate-200",
  medium: "bg-sky-50 text-sky-700 ring-sky-200",
};

export function StatusBadge({ status, label }: { status: string; label?: string }) {
  const tone = TONES[status.toLowerCase()] ?? "bg-slate-100 text-slate-700 ring-slate-200";
  return (
    <span
      className={`inline-flex items-center whitespace-nowrap rounded-md px-2 py-0.5 text-xs font-medium ring-1 ring-inset ${tone}`}
    >
      {label ?? titleCase(status)}
    </span>
  );
}
