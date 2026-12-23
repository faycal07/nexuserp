"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Check, CreditCard, Plus, Send, X } from "lucide-react";
import {
  btnPrimary,
  btnSecondary,
  DataTable,
  inputCls,
  labelCls,
  TabBar,
} from "@/components/DataTable";
import { Modal } from "@/components/Modal";
import { PageHeader } from "@/components/PageHeader";
import { StatusBadge } from "@/components/StatusBadge";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { formatDate, formatMoney } from "@/lib/format";
import type { Customer, Expense, Invoice } from "@/lib/types";

export default function AccountingPage() {
  const { activeCompany, companyVersion, can } = useAuth();
  const currency = activeCompany?.currency ?? "USD";
  const [tab, setTab] = useState<"invoices" | "expenses">("invoices");
  const [invoices, setInvoices] = useState<Invoice[]>([]);
  const [expenses, setExpenses] = useState<Expense[]>([]);
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [error, setError] = useState<string | null>(null);

  const [invModal, setInvModal] = useState(false);
  const [expModal, setExpModal] = useState(false);
  const [payInvoice, setPayInvoice] = useState<Invoice | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const [i, e] = await Promise.all([
        apiFetch<Invoice[]>("/accounting/invoices"),
        apiFetch<Expense[]>("/accounting/expenses"),
      ]);
      setInvoices(i);
      setExpenses(e);
      if (can("crm:view")) {
        apiFetch<Customer[]>("/crm/customers").then(setCustomers).catch(() => {});
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load accounting data");
    }
  }, [can]);

  useEffect(() => {
    load();
  }, [load, companyVersion]);

  const sendInv = async (id: number) => {
    try {
      await apiFetch(`/accounting/invoices/${id}/send`, { method: "POST" });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to send invoice");
    }
  };

  const recordPayment = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (!payInvoice) return;
    const fd = new FormData(e.currentTarget);
    try {
      await apiFetch(`/accounting/invoices/${payInvoice.id}/payments`, {
        method: "POST",
        body: JSON.stringify({
          amount: Number(fd.get("amount")),
          method: fd.get("method"),
          reference: fd.get("reference") || null,
        }),
      });
      setPayInvoice(null);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to record payment");
    }
  };

  const createInvoice = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    try {
      await apiFetch("/accounting/invoices", {
        method: "POST",
        body: JSON.stringify({
          customer_id: Number(fd.get("customer_id")),
          lines: [
            {
              description: fd.get("description"),
              quantity: Number(fd.get("quantity") || 1),
              unit_price: Number(fd.get("unit_price")),
              tax_rate: Number(fd.get("tax_rate") || 10),
            },
          ],
        }),
      });
      setInvModal(false);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create invoice");
    }
  };

  const createExpense = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    try {
      await apiFetch("/accounting/expenses", {
        method: "POST",
        body: JSON.stringify({
          title: fd.get("title"),
          category: fd.get("category") || "Operations",
          amount: Number(fd.get("amount")),
          vendor_name: fd.get("vendor_name") || null,
        }),
      });
      setExpModal(false);
      setTab("expenses");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit expense");
    }
  };

  const decideExpense = async (id: number, decision: "approve" | "reject") => {
    try {
      await apiFetch(`/accounting/expenses/${id}/${decision}`, { method: "POST" });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to update expense");
    }
  };

  return (
    <div>
      <PageHeader
        title="Invoicing & Accounting"
        description="Issue customer invoices, track receivables, record payments, and approve expenses."
        actions={
          can("accounting:write") && (
            <>
              <button type="button" className={btnSecondary} onClick={() => setExpModal(true)}>
                <Plus className="h-4 w-4" /> Expense
              </button>
              <button type="button" className={btnPrimary} onClick={() => setInvModal(true)}>
                <Plus className="h-4 w-4" /> New Invoice
              </button>
            </>
          )
        }
      />

      {error && (
        <div className="mb-4 rounded-lg border border-rose-200 bg-rose-50 px-4 py-2.5 text-sm text-rose-700">
          {error}
        </div>
      )}

      <TabBar
        active={tab}
        onChange={setTab}
        tabs={[
          { id: "invoices", label: "Invoices", count: invoices.length },
          { id: "expenses", label: "Expenses", count: expenses.length },
        ]}
      />

      {tab === "invoices" && (
        <DataTable
          headers={["Invoice #", "Customer", "Due Date", "Total", "Paid", "Balance", "Status", "Actions"]}
          isEmpty={invoices.length === 0}
          emptyMessage="No invoices issued yet."
        >
          {invoices.map((inv) => (
            <tr key={inv.id} className="hover:bg-slate-50/70">
              <td className="px-4 py-3 font-mono text-xs font-semibold text-ink">{inv.invoice_number}</td>
              <td className="px-4 py-3 font-medium text-ink">{inv.customer_name}</td>
              <td className="px-4 py-3 text-ink-muted">{formatDate(inv.due_date)}</td>
              <td className="num px-4 py-3 font-semibold text-ink">{formatMoney(inv.total_amount, currency)}</td>
              <td className="num px-4 py-3 text-emerald-700">{formatMoney(inv.amount_paid, currency)}</td>
              <td className="num px-4 py-3 font-medium text-ink">{formatMoney(inv.balance_due, currency)}</td>
              <td className="px-4 py-3"><StatusBadge status={inv.status} /></td>
              <td className="px-4 py-3">
                <div className="flex flex-wrap gap-2">
                  {inv.status === "draft" && can("accounting:write") && (
                    <button
                      type="button"
                      onClick={() => sendInv(inv.id)}
                      className="inline-flex items-center gap-1 rounded-md bg-sky-50 px-2.5 py-1 text-xs font-medium text-sky-700 hover:bg-sky-100"
                    >
                      <Send className="h-3 w-3" /> Send
                    </button>
                  )}
                  {["sent", "partial", "overdue"].includes(inv.status) && can("accounting:write") && (
                    <button
                      type="button"
                      onClick={() => setPayInvoice(inv)}
                      className="inline-flex items-center gap-1 rounded-md bg-teal-50 px-2.5 py-1 text-xs font-medium text-teal-700 hover:bg-teal-100"
                    >
                      <CreditCard className="h-3 w-3" /> Pay
                    </button>
                  )}
                </div>
              </td>
            </tr>
          ))}
        </DataTable>
      )}

      {tab === "expenses" && (
        <DataTable
          headers={["Expense", "Category", "Vendor", "Date", "Amount", "Status", "Actions"]}
          isEmpty={expenses.length === 0}
          emptyMessage="No expenses submitted."
        >
          {expenses.map((ex) => (
            <tr key={ex.id} className="hover:bg-slate-50/70">
              <td className="px-4 py-3 font-medium text-ink">{ex.title}</td>
              <td className="px-4 py-3 text-ink-muted">{ex.category}</td>
              <td className="px-4 py-3 text-ink-muted">{ex.vendor_name ?? "—"}</td>
              <td className="px-4 py-3 text-ink-muted">{formatDate(ex.expense_date)}</td>
              <td className="num px-4 py-3 font-semibold text-ink">{formatMoney(ex.amount, currency)}</td>
              <td className="px-4 py-3"><StatusBadge status={ex.status} /></td>
              <td className="px-4 py-3">
                {ex.status === "pending" && can("accounting:approve") && (
                  <div className="flex gap-1.5">
                    <button
                      type="button"
                      onClick={() => decideExpense(ex.id, "approve")}
                      className="rounded-md bg-emerald-50 p-1.5 text-emerald-700 hover:bg-emerald-100"
                      title="Approve"
                    >
                      <Check className="h-3.5 w-3.5" />
                    </button>
                    <button
                      type="button"
                      onClick={() => decideExpense(ex.id, "reject")}
                      className="rounded-md bg-rose-50 p-1.5 text-rose-700 hover:bg-rose-100"
                      title="Reject"
                    >
                      <X className="h-3.5 w-3.5" />
                    </button>
                  </div>
                )}
              </td>
            </tr>
          ))}
        </DataTable>
      )}

      <Modal open={invModal} onClose={() => setInvModal(false)} title="Create Customer Invoice">
        <form onSubmit={createInvoice} className="space-y-4">
          <div>
            <label className={labelCls}>Customer</label>
            <select name="customer_id" required className={inputCls}>
              {customers.map((c) => (
                <option key={c.id} value={c.id}>{c.name}</option>
              ))}
            </select>
          </div>
          <div>
            <label className={labelCls}>Description</label>
            <input name="description" required className={inputCls} placeholder="Annual license / services" />
          </div>
          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className={labelCls}>Qty</label>
              <input name="quantity" type="number" min="1" defaultValue="1" className={inputCls} />
            </div>
            <div>
              <label className={labelCls}>Unit Price</label>
              <input name="unit_price" type="number" step="0.01" required className={inputCls} />
            </div>
            <div>
              <label className={labelCls}>Tax %</label>
              <input name="tax_rate" type="number" step="0.1" defaultValue="10" className={inputCls} />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" className={btnSecondary} onClick={() => setInvModal(false)}>Cancel</button>
            <button type="submit" className={btnPrimary}>Create Invoice</button>
          </div>
        </form>
      </Modal>

      <Modal open={expModal} onClose={() => setExpModal(false)} title="Submit Expense" maxWidth="md">
        <form onSubmit={createExpense} className="space-y-4">
          <div>
            <label className={labelCls}>Title</label>
            <input name="title" required className={inputCls} placeholder="Cloud Hosting / Travel" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className={labelCls}>Category</label>
              <input name="category" className={inputCls} defaultValue="Operations" />
            </div>
            <div>
              <label className={labelCls}>Amount ({currency})</label>
              <input name="amount" type="number" step="0.01" required className={inputCls} />
            </div>
          </div>
          <div>
            <label className={labelCls}>Vendor Name</label>
            <input name="vendor_name" className={inputCls} />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" className={btnSecondary} onClick={() => setExpModal(false)}>Cancel</button>
            <button type="submit" className={btnPrimary}>Submit</button>
          </div>
        </form>
      </Modal>

      <Modal
        open={Boolean(payInvoice)}
        onClose={() => setPayInvoice(null)}
        title={`Record Payment — ${payInvoice?.invoice_number ?? ""}`}
        description={payInvoice ? `Remaining balance: ${formatMoney(payInvoice.balance_due, currency)}` : undefined}
        maxWidth="md"
      >
        <form onSubmit={recordPayment} className="space-y-4">
          <div>
            <label className={labelCls}>Amount ({currency})</label>
            <input
              name="amount"
              type="number"
              step="0.01"
              required
              defaultValue={payInvoice ? Number(payInvoice.balance_due) : 0}
              className={inputCls}
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className={labelCls}>Payment Method</label>
              <select name="method" className={inputCls}>
                <option value="bank_transfer">Bank Transfer</option>
                <option value="card">Card</option>
                <option value="check">Check</option>
                <option value="cash">Cash</option>
              </select>
            </div>
            <div>
              <label className={labelCls}>Reference</label>
              <input name="reference" className={inputCls} placeholder="WIRE-1029" />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" className={btnSecondary} onClick={() => setPayInvoice(null)}>Cancel</button>
            <button type="submit" className={btnPrimary}>Record Payment</button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
