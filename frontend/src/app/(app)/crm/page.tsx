"use client";

import React, { useCallback, useEffect, useState } from "react";
import { ArrowRight, CheckCircle2, FileText, Plus } from "lucide-react";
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
import { formatDate, formatMoney, titleCase } from "@/lib/format";
import type { Customer, Lead, Product, SalesOrder } from "@/lib/types";

const STAGES = ["new", "qualified", "proposal", "negotiation", "won"];

export default function CrmPage() {
  const { activeCompany, companyVersion, can } = useAuth();
  const currency = activeCompany?.currency ?? "USD";
  const [tab, setTab] = useState<"pipeline" | "customers" | "orders">("pipeline");
  const [leads, setLeads] = useState<Lead[]>([]);
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [orders, setOrders] = useState<SalesOrder[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [leadModal, setLeadModal] = useState(false);
  const [custModal, setCustModal] = useState(false);
  const [orderModal, setOrderModal] = useState(false);

  const load = useCallback(async () => {
    setError(null);
    try {
      const [l, c, o] = await Promise.all([
        apiFetch<Lead[]>("/crm/leads"),
        apiFetch<Customer[]>("/crm/customers"),
        apiFetch<SalesOrder[]>("/crm/orders"),
      ]);
      setLeads(l);
      setCustomers(c);
      setOrders(o);
      if (can("inventory:view")) {
        apiFetch<Product[]>("/inventory/products").then(setProducts).catch(() => {});
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load CRM data");
    }
  }, [can]);

  useEffect(() => {
    load();
  }, [load, companyVersion]);

  const moveStage = async (leadId: number, stage: string) => {
    try {
      await apiFetch(`/crm/leads/${leadId}`, {
        method: "PATCH",
        body: JSON.stringify({ stage }),
      });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to update lead");
    }
  };

  const convertLead = async (lead: Lead) => {
    try {
      await apiFetch(`/crm/leads/${lead.id}/convert`, { method: "POST" });
      setNotice(`Converted "${lead.company_name}" to an active customer.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to convert lead");
    }
  };

  const confirmOrder = async (order: SalesOrder) => {
    try {
      await apiFetch(`/crm/orders/${order.id}/confirm`, { method: "POST" });
      setNotice(`Order ${order.order_number} confirmed and stock deducted.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to confirm order");
    }
  };

  const invoiceOrder = async (order: SalesOrder) => {
    try {
      const res = await apiFetch<{ invoice_number: string }>(`/crm/orders/${order.id}/invoice`, {
        method: "POST",
      });
      setNotice(`Invoice ${res.invoice_number} created from ${order.order_number}.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to create invoice");
    }
  };

  const handleCreateLead = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    try {
      await apiFetch("/crm/leads", {
        method: "POST",
        body: JSON.stringify({
          title: fd.get("title"),
          company_name: fd.get("company_name"),
          contact_name: fd.get("contact_name") || null,
          email: fd.get("email") || null,
          expected_value: Number(fd.get("expected_value") || 0),
          stage: fd.get("stage") || "new",
          source: fd.get("source") || "Direct",
        }),
      });
      setLeadModal(false);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create lead");
    }
  };

  const handleCreateCustomer = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    try {
      await apiFetch("/crm/customers", {
        method: "POST",
        body: JSON.stringify({
          name: fd.get("name"),
          contact_name: fd.get("contact_name") || null,
          email: fd.get("email") || null,
          phone: fd.get("phone") || null,
          industry: fd.get("industry") || null,
          country: fd.get("country") || null,
          credit_limit: Number(fd.get("credit_limit") || 0),
        }),
      });
      setCustModal(false);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create customer");
    }
  };

  const handleCreateOrder = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    const prodId = fd.get("product_id") ? Number(fd.get("product_id")) : null;
    const prod = products.find((p) => p.id === prodId);
    try {
      await apiFetch("/crm/orders", {
        method: "POST",
        body: JSON.stringify({
          customer_id: Number(fd.get("customer_id")),
          notes: fd.get("notes") || null,
          lines: [
            {
              product_id: prodId,
              description: String(fd.get("description") || prod?.name || "Enterprise Order Item"),
              quantity: Number(fd.get("quantity") || 1),
              unit_price: Number(fd.get("unit_price") || prod?.sale_price || 0),
              tax_rate: Number(fd.get("tax_rate") || 10),
            },
          ],
        }),
      });
      setOrderModal(false);
      setTab("orders");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create sales order");
    }
  };

  return (
    <div>
      <PageHeader
        title="CRM & Sales"
        description="Manage your sales pipeline, enterprise accounts, and order-to-invoice workflows."
        actions={
          can("crm:write") && (
            <>
              <button type="button" className={btnSecondary} onClick={() => setCustModal(true)}>
                <Plus className="h-4 w-4" /> Customer
              </button>
              <button type="button" className={btnSecondary} onClick={() => setOrderModal(true)}>
                <Plus className="h-4 w-4" /> Sales Order
              </button>
              <button type="button" className={btnPrimary} onClick={() => setLeadModal(true)}>
                <Plus className="h-4 w-4" /> New Lead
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
      {notice && (
        <div className="mb-4 flex items-center justify-between rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-sm text-emerald-800">
          <span>{notice}</span>
          <button type="button" className="text-xs font-semibold underline" onClick={() => setNotice(null)}>
            Dismiss
          </button>
        </div>
      )}

      <TabBar
        active={tab}
        onChange={setTab}
        tabs={[
          { id: "pipeline", label: "Deal Pipeline", count: leads.length },
          { id: "customers", label: "Customers", count: customers.length },
          { id: "orders", label: "Sales Orders", count: orders.length },
        ]}
      />

      {tab === "pipeline" && (
        <div className="scroll-slim flex gap-4 overflow-x-auto pb-4">
          {STAGES.map((stage) => {
            const stageLeads = leads.filter((l) => l.stage === stage);
            const total = stageLeads.reduce((sum, l) => sum + Number(l.expected_value), 0);
            const nextStage = STAGES[STAGES.indexOf(stage) + 1];
            return (
              <div
                key={stage}
                className="flex w-[270px] shrink-0 flex-col rounded-xl border border-border bg-slate-100/70 p-3"
              >
                <div className="mb-3 flex items-center justify-between px-1">
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-semibold uppercase tracking-wide text-ink">
                      {titleCase(stage)}
                    </span>
                    <span className="num rounded-full bg-white px-1.5 py-0.5 text-[11px] font-semibold text-ink-subtle">
                      {stageLeads.length}
                    </span>
                  </div>
                  <span className="num text-xs font-semibold text-ink-muted">
                    {formatMoney(total, currency)}
                  </span>
                </div>
                <div className="space-y-2.5">
                  {stageLeads.map((lead) => (
                    <div
                      key={lead.id}
                      className="rounded-lg border border-border bg-surface p-3.5 shadow-[0_1px_2px_rgba(15,23,42,0.03)]"
                    >
                      <p className="text-sm font-semibold text-ink">{lead.title}</p>
                      <p className="mt-0.5 text-xs text-ink-muted">{lead.company_name}</p>
                      <p className="num mt-2 text-sm font-semibold text-brand">
                        {formatMoney(lead.expected_value, currency)}
                      </p>
                      {can("crm:write") && (
                        <div className="mt-3 flex flex-wrap items-center gap-1.5 border-t border-border/70 pt-2.5">
                          {nextStage && (
                            <button
                              type="button"
                              onClick={() => moveStage(lead.id, nextStage)}
                              className="inline-flex items-center gap-1 rounded-md bg-slate-100 px-2 py-1 text-[11px] font-medium text-ink hover:bg-slate-200"
                            >
                              {titleCase(nextStage)} <ArrowRight className="h-3 w-3" />
                            </button>
                          )}
                          {!lead.customer_id && (
                            <button
                              type="button"
                              onClick={() => convertLead(lead)}
                              className="inline-flex items-center gap-1 rounded-md bg-teal-50 px-2 py-1 text-[11px] font-medium text-teal-700 hover:bg-teal-100"
                            >
                              <CheckCircle2 className="h-3 w-3" /> Convert
                            </button>
                          )}
                        </div>
                      )}
                    </div>
                  ))}
                  {stageLeads.length === 0 && (
                    <p className="rounded-lg border border-dashed border-slate-300 px-3 py-6 text-center text-xs text-ink-subtle">
                      No deals
                    </p>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {tab === "customers" && (
        <DataTable
          headers={["Company", "Contact", "Industry", "Country", "Credit Limit", "Status"]}
          isEmpty={customers.length === 0}
          emptyMessage="No customers added yet."
        >
          {customers.map((c) => (
            <tr key={c.id} className="hover:bg-slate-50/70">
              <td className="px-4 py-3 font-medium text-ink">{c.name}</td>
              <td className="px-4 py-3 text-ink-muted">
                <div>{c.contact_name ?? "—"}</div>
                <div className="text-xs text-ink-subtle">{c.email ?? ""}</div>
              </td>
              <td className="px-4 py-3 text-ink-muted">{c.industry ?? "—"}</td>
              <td className="px-4 py-3 text-ink-muted">{c.country ?? "—"}</td>
              <td className="num px-4 py-3 font-medium text-ink">
                {formatMoney(c.credit_limit, currency)}
              </td>
              <td className="px-4 py-3">
                <StatusBadge status={c.status} />
              </td>
            </tr>
          ))}
        </DataTable>
      )}

      {tab === "orders" && (
        <DataTable
          headers={["Order #", "Customer", "Order Date", "Total", "Status", "Actions"]}
          isEmpty={orders.length === 0}
          emptyMessage="No sales orders yet."
        >
          {orders.map((o) => (
            <tr key={o.id} className="hover:bg-slate-50/70">
              <td className="px-4 py-3 font-mono text-xs font-semibold text-ink">{o.order_number}</td>
              <td className="px-4 py-3 font-medium text-ink">{o.customer_name}</td>
              <td className="px-4 py-3 text-ink-muted">{formatDate(o.order_date)}</td>
              <td className="num px-4 py-3 font-semibold text-ink">
                {formatMoney(o.total_amount, currency)}
              </td>
              <td className="px-4 py-3">
                <StatusBadge status={o.status} />
              </td>
              <td className="px-4 py-3">
                <div className="flex flex-wrap gap-2">
                  {o.status === "draft" && can("crm:write") && (
                    <button
                      type="button"
                      onClick={() => confirmOrder(o)}
                      className="rounded-md bg-sky-50 px-2.5 py-1 text-xs font-medium text-sky-700 hover:bg-sky-100"
                    >
                      Confirm
                    </button>
                  )}
                  {o.status === "confirmed" && can("accounting:write") && (
                    <button
                      type="button"
                      onClick={() => invoiceOrder(o)}
                      className="inline-flex items-center gap-1 rounded-md bg-teal-50 px-2.5 py-1 text-xs font-medium text-teal-700 hover:bg-teal-100"
                    >
                      <FileText className="h-3 w-3" /> Invoice
                    </button>
                  )}
                </div>
              </td>
            </tr>
          ))}
        </DataTable>
      )}

      {/* New Lead Modal */}
      <Modal open={leadModal} onClose={() => setLeadModal(false)} title="Create CRM Lead">
        <form onSubmit={handleCreateLead} className="space-y-4">
          <div>
            <label className={labelCls}>Opportunity Title</label>
            <input name="title" required className={inputCls} placeholder="e.g. Cloud ERP Rollout" />
          </div>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className={labelCls}>Company Name</label>
              <input name="company_name" required className={inputCls} />
            </div>
            <div>
              <label className={labelCls}>Expected Value ({currency})</label>
              <input name="expected_value" type="number" step="0.01" className={inputCls} defaultValue="25000" />
            </div>
            <div>
              <label className={labelCls}>Contact Name</label>
              <input name="contact_name" className={inputCls} />
            </div>
            <div>
              <label className={labelCls}>Email</label>
              <input name="email" type="email" className={inputCls} />
            </div>
            <div>
              <label className={labelCls}>Stage</label>
              <select name="stage" className={inputCls} defaultValue="new">
                {STAGES.map((s) => (
                  <option key={s} value={s}>{titleCase(s)}</option>
                ))}
              </select>
            </div>
            <div>
              <label className={labelCls}>Source</label>
              <input name="source" className={inputCls} defaultValue="Inbound" />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" className={btnSecondary} onClick={() => setLeadModal(false)}>Cancel</button>
            <button type="submit" className={btnPrimary}>Save Lead</button>
          </div>
        </form>
      </Modal>

      {/* New Customer Modal */}
      <Modal open={custModal} onClose={() => setCustModal(false)} title="Add Customer Account">
        <form onSubmit={handleCreateCustomer} className="space-y-4">
          <div>
            <label className={labelCls}>Company Name</label>
            <input name="name" required className={inputCls} />
          </div>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className={labelCls}>Contact Person</label>
              <input name="contact_name" className={inputCls} />
            </div>
            <div>
              <label className={labelCls}>Email</label>
              <input name="email" type="email" className={inputCls} />
            </div>
            <div>
              <label className={labelCls}>Phone</label>
              <input name="phone" className={inputCls} />
            </div>
            <div>
              <label className={labelCls}>Industry</label>
              <input name="industry" className={inputCls} />
            </div>
            <div>
              <label className={labelCls}>Country</label>
              <input name="country" className={inputCls} />
            </div>
            <div>
              <label className={labelCls}>Credit Limit ({currency})</label>
              <input name="credit_limit" type="number" step="0.01" className={inputCls} defaultValue="50000" />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" className={btnSecondary} onClick={() => setCustModal(false)}>Cancel</button>
            <button type="submit" className={btnPrimary}>Create Customer</button>
          </div>
        </form>
      </Modal>

      {/* New Sales Order Modal */}
      <Modal open={orderModal} onClose={() => setOrderModal(false)} title="Create Sales Order">
        <form onSubmit={handleCreateOrder} className="space-y-4">
          <div>
            <label className={labelCls}>Customer</label>
            <select name="customer_id" required className={inputCls}>
              {customers.map((c) => (
                <option key={c.id} value={c.id}>{c.name}</option>
              ))}
            </select>
          </div>
          <div>
            <label className={labelCls}>Product (optional — auto-deducts stock on confirm)</label>
            <select name="product_id" className={inputCls}>
              <option value="">Custom line item</option>
              {products.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.sku} — {p.name} ({formatMoney(p.sale_price, currency)})
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className={labelCls}>Line Description</label>
            <input name="description" className={inputCls} placeholder="Leave blank to use product name" />
          </div>
          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className={labelCls}>Quantity</label>
              <input name="quantity" type="number" step="1" min="1" defaultValue="1" className={inputCls} />
            </div>
            <div>
              <label className={labelCls}>Unit Price</label>
              <input name="unit_price" type="number" step="0.01" placeholder="Auto" className={inputCls} />
            </div>
            <div>
              <label className={labelCls}>Tax %</label>
              <input name="tax_rate" type="number" step="0.1" defaultValue="10" className={inputCls} />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" className={btnSecondary} onClick={() => setOrderModal(false)}>Cancel</button>
            <button type="submit" className={btnPrimary}>Create Order</button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
