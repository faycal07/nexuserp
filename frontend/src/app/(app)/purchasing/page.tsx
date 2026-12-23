"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Check, PackageCheck, Plus } from "lucide-react";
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
import type { Product, PurchaseOrder, Vendor } from "@/lib/types";

export default function PurchasingPage() {
  const { activeCompany, companyVersion, can } = useAuth();
  const currency = activeCompany?.currency ?? "USD";
  const [tab, setTab] = useState<"orders" | "vendors">("orders");
  const [orders, setOrders] = useState<PurchaseOrder[]>([]);
  const [vendors, setVendors] = useState<Vendor[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [poModal, setPoModal] = useState(false);
  const [vendorModal, setVendorModal] = useState(false);

  const load = useCallback(async () => {
    setError(null);
    try {
      const [o, v] = await Promise.all([
        apiFetch<PurchaseOrder[]>("/purchasing/orders"),
        apiFetch<Vendor[]>("/purchasing/vendors"),
      ]);
      setOrders(o);
      setVendors(v);
      if (can("inventory:view")) {
        apiFetch<Product[]>("/inventory/products").then(setProducts).catch(() => {});
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load purchasing data");
    }
  }, [can]);

  useEffect(() => {
    load();
  }, [load, companyVersion]);

  const actPO = async (po: PurchaseOrder, action: "approve" | "receive") => {
    try {
      await apiFetch(`/purchasing/orders/${po.id}/${action}`, { method: "POST" });
      setNotice(
        action === "approve"
          ? `${po.po_number} approved.`
          : `${po.po_number} received — stock updated automatically.`
      );
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Action failed");
    }
  };

  const createVendor = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    try {
      await apiFetch("/purchasing/vendors", {
        method: "POST",
        body: JSON.stringify({
          name: fd.get("name"),
          contact_name: fd.get("contact_name") || null,
          email: fd.get("email") || null,
          category: fd.get("category") || null,
          country: fd.get("country") || null,
          payment_terms: fd.get("payment_terms") || "Net 30",
        }),
      });
      setVendorModal(false);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create vendor");
    }
  };

  const createPO = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    const prodId = fd.get("product_id") ? Number(fd.get("product_id")) : null;
    const prod = products.find((p) => p.id === prodId);
    try {
      await apiFetch("/purchasing/orders", {
        method: "POST",
        body: JSON.stringify({
          vendor_id: Number(fd.get("vendor_id")),
          notes: fd.get("notes") || null,
          lines: [
            {
              product_id: prodId,
              description: String(fd.get("description") || prod?.name || "Supply Order"),
              quantity: Number(fd.get("quantity") || 1),
              unit_cost: Number(fd.get("unit_cost") || prod?.cost_price || 0),
            },
          ],
        }),
      });
      setPoModal(false);
      setTab("orders");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create PO");
    }
  };

  return (
    <div>
      <PageHeader
        title="Purchasing & Vendors"
        description="Manage supplier contracts, approvals, and automated warehouse receiving."
        actions={
          can("purchasing:write") && (
            <>
              <button type="button" className={btnSecondary} onClick={() => setVendorModal(true)}>
                <Plus className="h-4 w-4" /> Vendor
              </button>
              <button type="button" className={btnPrimary} onClick={() => setPoModal(true)}>
                <Plus className="h-4 w-4" /> Purchase Order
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
          { id: "orders", label: "Purchase Orders", count: orders.length },
          { id: "vendors", label: "Vendors", count: vendors.length },
        ]}
      />

      {tab === "orders" && (
        <DataTable
          headers={["PO #", "Vendor", "Order Date", "Expected", "Total", "Status", "Actions"]}
          isEmpty={orders.length === 0}
          emptyMessage="No purchase orders found."
        >
          {orders.map((po) => (
            <tr key={po.id} className="hover:bg-slate-50/70">
              <td className="px-4 py-3 font-mono text-xs font-semibold text-ink">{po.po_number}</td>
              <td className="px-4 py-3 font-medium text-ink">{po.vendor_name}</td>
              <td className="px-4 py-3 text-ink-muted">{formatDate(po.order_date)}</td>
              <td className="px-4 py-3 text-ink-muted">{formatDate(po.expected_date)}</td>
              <td className="num px-4 py-3 font-semibold text-ink">
                {formatMoney(po.total_amount, currency)}
              </td>
              <td className="px-4 py-3">
                <StatusBadge status={po.status} />
              </td>
              <td className="px-4 py-3">
                <div className="flex flex-wrap gap-2">
                  {po.status === "draft" && can("purchasing:approve") && (
                    <button
                      type="button"
                      onClick={() => actPO(po, "approve")}
                      className="inline-flex items-center gap-1 rounded-md bg-sky-50 px-2.5 py-1 text-xs font-medium text-sky-700 hover:bg-sky-100"
                    >
                      <Check className="h-3 w-3" /> Approve
                    </button>
                  )}
                  {po.status === "approved" && can("purchasing:approve") && (
                    <button
                      type="button"
                      onClick={() => actPO(po, "receive")}
                      className="inline-flex items-center gap-1 rounded-md bg-emerald-50 px-2.5 py-1 text-xs font-medium text-emerald-700 hover:bg-emerald-100"
                    >
                      <PackageCheck className="h-3 w-3" /> Receive Stock
                    </button>
                  )}
                </div>
              </td>
            </tr>
          ))}
        </DataTable>
      )}

      {tab === "vendors" && (
        <DataTable
          headers={["Vendor", "Contact", "Category", "Country", "Payment Terms", "Status"]}
          isEmpty={vendors.length === 0}
          emptyMessage="No vendors added yet."
        >
          {vendors.map((v) => (
            <tr key={v.id} className="hover:bg-slate-50/70">
              <td className="px-4 py-3 font-medium text-ink">{v.name}</td>
              <td className="px-4 py-3 text-ink-muted">
                <div>{v.contact_name ?? "—"}</div>
                <div className="text-xs text-ink-subtle">{v.email ?? ""}</div>
              </td>
              <td className="px-4 py-3 text-ink-muted">{v.category ?? "—"}</td>
              <td className="px-4 py-3 text-ink-muted">{v.country ?? "—"}</td>
              <td className="px-4 py-3 text-ink-muted">{v.payment_terms}</td>
              <td className="px-4 py-3"><StatusBadge status={v.status} /></td>
            </tr>
          ))}
        </DataTable>
      )}

      <Modal open={vendorModal} onClose={() => setVendorModal(false)} title="Add Supplier / Vendor">
        <form onSubmit={createVendor} className="space-y-4">
          <div>
            <label className={labelCls}>Vendor Name</label>
            <input name="name" required className={inputCls} />
          </div>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className={labelCls}>Contact Name</label>
              <input name="contact_name" className={inputCls} />
            </div>
            <div>
              <label className={labelCls}>Email</label>
              <input name="email" type="email" className={inputCls} />
            </div>
            <div>
              <label className={labelCls}>Category</label>
              <input name="category" className={inputCls} defaultValue="Hardware" />
            </div>
            <div>
              <label className={labelCls}>Payment Terms</label>
              <input name="payment_terms" className={inputCls} defaultValue="Net 30" />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" className={btnSecondary} onClick={() => setVendorModal(false)}>Cancel</button>
            <button type="submit" className={btnPrimary}>Save Vendor</button>
          </div>
        </form>
      </Modal>

      <Modal open={poModal} onClose={() => setPoModal(false)} title="Create Purchase Order">
        <form onSubmit={createPO} className="space-y-4">
          <div>
            <label className={labelCls}>Vendor</label>
            <select name="vendor_id" required className={inputCls}>
              {vendors.map((v) => (
                <option key={v.id} value={v.id}>{v.name}</option>
              ))}
            </select>
          </div>
          <div>
            <label className={labelCls}>Product (auto-increases stock on receive)</label>
            <select name="product_id" className={inputCls}>
              <option value="">Custom item</option>
              {products.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.sku} — {p.name} ({formatMoney(p.cost_price, currency)})
                </option>
              ))}
            </select>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className={labelCls}>Quantity</label>
              <input name="quantity" type="number" step="1" min="1" defaultValue="10" className={inputCls} />
            </div>
            <div>
              <label className={labelCls}>Unit Cost</label>
              <input name="unit_cost" type="number" step="0.01" placeholder="Auto" className={inputCls} />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" className={btnSecondary} onClick={() => setPoModal(false)}>Cancel</button>
            <button type="submit" className={btnPrimary}>Create PO</button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
