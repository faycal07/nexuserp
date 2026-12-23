"use client";

import React, { useCallback, useEffect, useState } from "react";
import { AlertTriangle, ArrowLeftRight, Plus } from "lucide-react";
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
import { formatDate, formatMoney, formatNumber } from "@/lib/format";
import type { Product, StockMove, Warehouse } from "@/lib/types";

export default function InventoryPage() {
  const { activeCompany, companyVersion, can } = useAuth();
  const currency = activeCompany?.currency ?? "USD";
  const [tab, setTab] = useState<"products" | "warehouses" | "moves">("products");
  const [products, setProducts] = useState<Product[]>([]);
  const [warehouses, setWarehouses] = useState<Warehouse[]>([]);
  const [moves, setMoves] = useState<StockMove[]>([]);
  const [error, setError] = useState<string | null>(null);

  const [prodModal, setProdModal] = useState(false);
  const [whModal, setWhModal] = useState(false);
  const [moveModal, setMoveModal] = useState(false);

  const load = useCallback(async () => {
    setError(null);
    try {
      const [p, w, m] = await Promise.all([
        apiFetch<Product[]>("/inventory/products"),
        apiFetch<Warehouse[]>("/inventory/warehouses"),
        apiFetch<StockMove[]>("/inventory/moves"),
      ]);
      setProducts(p);
      setWarehouses(w);
      setMoves(m);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load inventory");
    }
  }, []);

  useEffect(() => {
    load();
  }, [load, companyVersion]);

  const createProduct = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    try {
      await apiFetch("/inventory/products", {
        method: "POST",
        body: JSON.stringify({
          sku: fd.get("sku"),
          name: fd.get("name"),
          category: fd.get("category") || "General",
          cost_price: Number(fd.get("cost_price") || 0),
          sale_price: Number(fd.get("sale_price") || 0),
          reorder_point: Number(fd.get("reorder_point") || 10),
          initial_stock: Number(fd.get("initial_stock") || 0),
          product_type: fd.get("product_type") || "storable",
        }),
      });
      setProdModal(false);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create product");
    }
  };

  const createWarehouse = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    try {
      await apiFetch("/inventory/warehouses", {
        method: "POST",
        body: JSON.stringify({
          code: fd.get("code"),
          name: fd.get("name"),
          location: fd.get("location") || null,
        }),
      });
      setWhModal(false);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create warehouse");
    }
  };

  const createMove = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    try {
      await apiFetch("/inventory/moves", {
        method: "POST",
        body: JSON.stringify({
          product_id: Number(fd.get("product_id")),
          warehouse_id: Number(fd.get("warehouse_id")),
          move_type: fd.get("move_type"),
          quantity: Number(fd.get("quantity")),
          notes: fd.get("notes") || null,
        }),
      });
      setMoveModal(false);
      setTab("moves");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to record stock move");
    }
  };

  return (
    <div>
      <PageHeader
        title="Inventory & Warehouses"
        description="Track SKUs, reorder thresholds, multi-warehouse stock levels, and ledger movements."
        actions={
          can("inventory:write") && (
            <>
              <button type="button" className={btnSecondary} onClick={() => setWhModal(true)}>
                <Plus className="h-4 w-4" /> Warehouse
              </button>
              <button type="button" className={btnSecondary} onClick={() => setMoveModal(true)}>
                <ArrowLeftRight className="h-4 w-4" /> Stock Move
              </button>
              <button type="button" className={btnPrimary} onClick={() => setProdModal(true)}>
                <Plus className="h-4 w-4" /> New Product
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
          { id: "products", label: "Products & SKUs", count: products.length },
          { id: "warehouses", label: "Warehouses", count: warehouses.length },
          { id: "moves", label: "Stock Ledger", count: moves.length },
        ]}
      />

      {tab === "products" && (
        <DataTable
          headers={["SKU", "Product", "Category", "Cost", "Sale Price", "On Hand", "Status"]}
          isEmpty={products.length === 0}
          emptyMessage="No products cataloged yet."
        >
          {products.map((p) => (
            <tr key={p.id} className="hover:bg-slate-50/70">
              <td className="px-4 py-3 font-mono text-xs font-semibold text-ink">{p.sku}</td>
              <td className="px-4 py-3">
                <p className="font-medium text-ink">{p.name}</p>
                <p className="text-xs text-ink-subtle capitalize">{p.product_type}</p>
              </td>
              <td className="px-4 py-3 text-ink-muted">{p.category}</td>
              <td className="num px-4 py-3 text-ink-muted">{formatMoney(p.cost_price, currency)}</td>
              <td className="num px-4 py-3 font-medium text-ink">{formatMoney(p.sale_price, currency)}</td>
              <td className="num px-4 py-3 font-semibold text-ink">
                {formatNumber(p.total_on_hand)} {p.unit_of_measure}
              </td>
              <td className="px-4 py-3">
                {p.is_low_stock ? (
                  <span className="inline-flex items-center gap-1 rounded-md bg-amber-50 px-2 py-0.5 text-xs font-medium text-amber-800 ring-1 ring-inset ring-amber-200">
                    <AlertTriangle className="h-3 w-3" /> Low Stock
                  </span>
                ) : (
                  <StatusBadge status="active" label="Healthy" />
                )}
              </td>
            </tr>
          ))}
        </DataTable>
      )}

      {tab === "warehouses" && (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {warehouses.map((w) => (
            <div key={w.id} className="rounded-xl border border-border bg-surface p-5">
              <div className="flex items-start justify-between">
                <span className="rounded-md bg-slate-100 px-2 py-0.5 font-mono text-xs font-semibold text-ink">
                  {w.code}
                </span>
                <StatusBadge status={w.is_active ? "active" : "cancelled"} label={w.is_active ? "Active" : "Inactive"} />
              </div>
              <h3 className="mt-3 text-base font-semibold text-ink">{w.name}</h3>
              <p className="mt-1 text-sm text-ink-muted">{w.location ?? "No location set"}</p>
            </div>
          ))}
        </div>
      )}

      {tab === "moves" && (
        <DataTable
          headers={["Reference", "Product", "Warehouse", "Type", "Qty", "Notes", "Date"]}
          isEmpty={moves.length === 0}
          emptyMessage="No stock moves recorded."
        >
          {moves.map((m) => (
            <tr key={m.id} className="hover:bg-slate-50/70">
              <td className="px-4 py-3 font-mono text-xs font-semibold text-ink">{m.reference}</td>
              <td className="px-4 py-3">
                <p className="font-medium text-ink">{m.product_name}</p>
                <p className="text-xs text-ink-subtle">{m.product_sku}</p>
              </td>
              <td className="px-4 py-3 text-ink-muted">{m.warehouse_name}</td>
              <td className="px-4 py-3">
                <StatusBadge status={m.move_type} />
              </td>
              <td className="num px-4 py-3 font-semibold text-ink">{formatNumber(m.quantity)}</td>
              <td className="px-4 py-3 text-xs text-ink-muted">{m.notes ?? "—"}</td>
              <td className="px-4 py-3 text-xs text-ink-subtle">{formatDate(m.created_at)}</td>
            </tr>
          ))}
        </DataTable>
      )}

      <Modal open={prodModal} onClose={() => setProdModal(false)} title="Create Product / SKU">
        <form onSubmit={createProduct} className="space-y-4">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className={labelCls}>SKU Code</label>
              <input name="sku" required className={inputCls} placeholder="NX-HW-100" />
            </div>
            <div>
              <label className={labelCls}>Category</label>
              <input name="category" className={inputCls} defaultValue="Hardware" />
            </div>
          </div>
          <div>
            <label className={labelCls}>Product Name</label>
            <input name="name" required className={inputCls} />
          </div>
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
            <div>
              <label className={labelCls}>Cost</label>
              <input name="cost_price" type="number" step="0.01" className={inputCls} defaultValue="0" />
            </div>
            <div>
              <label className={labelCls}>Sale Price</label>
              <input name="sale_price" type="number" step="0.01" className={inputCls} defaultValue="0" />
            </div>
            <div>
              <label className={labelCls}>Reorder Pt</label>
              <input name="reorder_point" type="number" step="1" className={inputCls} defaultValue="10" />
            </div>
            <div>
              <label className={labelCls}>Initial Stock</label>
              <input name="initial_stock" type="number" step="1" className={inputCls} defaultValue="0" />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" className={btnSecondary} onClick={() => setProdModal(false)}>Cancel</button>
            <button type="submit" className={btnPrimary}>Save Product</button>
          </div>
        </form>
      </Modal>

      <Modal open={whModal} onClose={() => setWhModal(false)} title="Add Warehouse" maxWidth="md">
        <form onSubmit={createWarehouse} className="space-y-4">
          <div>
            <label className={labelCls}>Warehouse Code</label>
            <input name="code" required className={inputCls} placeholder="WH-CHI" />
          </div>
          <div>
            <label className={labelCls}>Name</label>
            <input name="name" required className={inputCls} />
          </div>
          <div>
            <label className={labelCls}>Location</label>
            <input name="location" className={inputCls} placeholder="City, Country" />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" className={btnSecondary} onClick={() => setWhModal(false)}>Cancel</button>
            <button type="submit" className={btnPrimary}>Create</button>
          </div>
        </form>
      </Modal>

      <Modal open={moveModal} onClose={() => setMoveModal(false)} title="Record Stock Move" maxWidth="md">
        <form onSubmit={createMove} className="space-y-4">
          <div>
            <label className={labelCls}>Product</label>
            <select name="product_id" required className={inputCls}>
              {products.map((p) => (
                <option key={p.id} value={p.id}>{p.sku} — {p.name}</option>
              ))}
            </select>
          </div>
          <div>
            <label className={labelCls}>Warehouse</label>
            <select name="warehouse_id" required className={inputCls}>
              {warehouses.map((w) => (
                <option key={w.id} value={w.id}>{w.code} — {w.name}</option>
              ))}
            </select>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className={labelCls}>Move Type</label>
              <select name="move_type" className={inputCls}>
                <option value="in">Inbound (+)</option>
                <option value="out">Outbound (-)</option>
                <option value="adjustment">Set Exact Qty</option>
              </select>
            </div>
            <div>
              <label className={labelCls}>Quantity</label>
              <input name="quantity" type="number" step="1" min="1" required defaultValue="10" className={inputCls} />
            </div>
          </div>
          <div>
            <label className={labelCls}>Notes</label>
            <input name="notes" className={inputCls} placeholder="Reason or reference" />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" className={btnSecondary} onClick={() => setMoveModal(false)}>Cancel</button>
            <button type="submit" className={btnPrimary}>Apply Move</button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
