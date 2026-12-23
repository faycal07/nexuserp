"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Building2, Plus, ShieldCheck } from "lucide-react";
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
import { relativeTime, titleCase } from "@/lib/format";
import type { AuditLog, Company, Permission, Role, User } from "@/lib/types";

export default function AdminPage() {
  const { can, refreshProfile } = useAuth();
  const [tab, setTab] = useState<"users" | "roles" | "companies" | "audit">("users");
  const [users, setUsers] = useState<User[]>([]);
  const [roles, setRoles] = useState<Role[]>([]);
  const [perms, setPerms] = useState<Permission[]>([]);
  const [companies, setCompanies] = useState<Company[]>([]);
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [userModal, setUserModal] = useState(false);
  const [companyModal, setCompanyModal] = useState(false);
  const [assignModal, setAssignModal] = useState<User | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const [u, r, p, c, a] = await Promise.all([
        apiFetch<User[]>("/admin/users"),
        apiFetch<Role[]>("/admin/roles"),
        apiFetch<Permission[]>("/admin/permissions"),
        apiFetch<Company[]>("/admin/companies"),
        apiFetch<AuditLog[]>("/admin/audit-logs?limit=100"),
      ]);
      setUsers(u);
      setRoles(r);
      setPerms(p);
      setCompanies(c);
      setLogs(a);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load administration data");
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const togglePermission = async (role: Role, code: string) => {
    if (!can("admin:write")) return;
    const has = role.permissions.some((p) => p.code === code);
    const nextCodes = has
      ? role.permissions.filter((p) => p.code !== code).map((p) => p.code)
      : [...role.permissions.map((p) => p.code), code];
    try {
      await apiFetch(`/admin/roles/${role.id}`, {
        method: "PATCH",
        body: JSON.stringify({ permission_codes: nextCodes }),
      });
      setNotice(`Updated permissions for ${role.name}.`);
      await load();
      await refreshProfile();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to update role");
    }
  };

  const createUser = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    try {
      await apiFetch("/admin/users", {
        method: "POST",
        body: JSON.stringify({
          full_name: fd.get("full_name"),
          email: fd.get("email"),
          job_title: fd.get("job_title") || null,
          password: fd.get("password"),
          company_id: Number(fd.get("company_id")),
          role_id: Number(fd.get("role_id")),
        }),
      });
      setUserModal(false);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create user");
    }
  };

  const createCompany = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    try {
      await apiFetch("/admin/companies", {
        method: "POST",
        body: JSON.stringify({
          name: fd.get("name"),
          code: fd.get("code"),
          currency: fd.get("currency") || "USD",
          country: fd.get("country") || "United States",
          email: fd.get("email") || null,
        }),
      });
      setCompanyModal(false);
      await load();
      await refreshProfile();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create company");
    }
  };

  const assignRole = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (!assignModal) return;
    const fd = new FormData(e.currentTarget);
    try {
      await apiFetch(`/admin/users/${assignModal.id}/memberships`, {
        method: "POST",
        body: JSON.stringify({
          company_id: Number(fd.get("company_id")),
          role_id: Number(fd.get("role_id")),
        }),
      });
      setAssignModal(null);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to assign role");
    }
  };

  const permModules = Array.from(new Set(perms.map((p) => p.module)));

  return (
    <div>
      <PageHeader
        title="Administration & RBAC"
        description="Manage subsidiary companies, user accounts, role permission matrix, and security audit logs."
        actions={
          can("admin:write") && (
            <>
              <button type="button" className={btnSecondary} onClick={() => setCompanyModal(true)}>
                <Building2 className="h-4 w-4" /> Company
              </button>
              <button type="button" className={btnPrimary} onClick={() => setUserModal(true)}>
                <Plus className="h-4 w-4" /> Invite User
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
          { id: "users", label: "Users & Access", count: users.length },
          { id: "roles", label: "RBAC Matrix", count: roles.length },
          { id: "companies", label: "Companies", count: companies.length },
          { id: "audit", label: "Audit Log", count: logs.length },
        ]}
      />

      {tab === "users" && (
        <DataTable
          headers={["User", "Title", "Company Role Assignments", "Status", "Actions"]}
          isEmpty={users.length === 0}
        >
          {users.map((u) => (
            <tr key={u.id} className="hover:bg-slate-50/70">
              <td className="px-4 py-3">
                <p className="font-medium text-ink">{u.full_name}</p>
                <p className="text-xs text-ink-subtle">{u.email}</p>
              </td>
              <td className="px-4 py-3 text-ink-muted">{u.job_title ?? "—"}</td>
              <td className="px-4 py-3">
                <div className="flex flex-wrap gap-1.5">
                  {u.is_superuser && (
                    <span className="inline-flex items-center gap-1 rounded-md bg-teal-50 px-2 py-0.5 text-[11px] font-semibold text-teal-800 ring-1 ring-inset ring-teal-200">
                      <ShieldCheck className="h-3 w-3" /> Global Superuser
                    </span>
                  )}
                  {u.memberships.map((m) => (
                    <span
                      key={m.id}
                      className="rounded-md bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-ink-muted"
                    >
                      {m.company_code}: {m.role_name}
                    </span>
                  ))}
                </div>
              </td>
              <td className="px-4 py-3">
                <StatusBadge status={u.is_active ? "active" : "cancelled"} label={u.is_active ? "Active" : "Disabled"} />
              </td>
              <td className="px-4 py-3">
                {can("admin:write") && (
                  <button
                    type="button"
                    onClick={() => setAssignModal(u)}
                    className="rounded-md bg-slate-100 px-2.5 py-1 text-xs font-medium text-ink hover:bg-slate-200"
                  >
                    + Assign Role
                  </button>
                )}
              </td>
            </tr>
          ))}
        </DataTable>
      )}

      {tab === "roles" && (
        <div className="overflow-hidden rounded-xl border border-border bg-surface">
          <div className="scroll-slim overflow-x-auto">
            <table className="w-full min-w-[820px] border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-border bg-slate-50">
                  <th className="sticky left-0 z-10 bg-slate-50 px-4 py-3 font-semibold uppercase tracking-wide text-ink-subtle">
                    Permission
                  </th>
                  {roles.map((r) => (
                    <th key={r.id} className="px-3 py-3 text-center font-semibold text-ink">
                      {r.name}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-border/70">
                {permModules.map((mod) => (
                  <React.Fragment key={mod}>
                    <tr className="bg-slate-50/60">
                      <td
                        colSpan={roles.length + 1}
                        className="px-4 py-1.5 text-[10px] font-bold uppercase tracking-widest text-ink-subtle"
                      >
                        {titleCase(mod)}
                      </td>
                    </tr>
                    {perms
                      .filter((p) => p.module === mod)
                      .map((p) => (
                        <tr key={p.id} className="hover:bg-slate-50/50">
                          <td className="sticky left-0 z-10 bg-surface px-4 py-2.5">
                            <p className="font-mono text-[11px] font-semibold text-ink">{p.code}</p>
                            <p className="text-[11px] text-ink-subtle">{p.description}</p>
                          </td>
                          {roles.map((r) => {
                            const checked = r.permissions.some((rp) => rp.code === p.code);
                            const isSuper = r.name === "Super Admin";
                            return (
                              <td key={r.id} className="px-3 py-2 text-center">
                                <input
                                  type="checkbox"
                                  checked={checked}
                                  disabled={!can("admin:write") || isSuper}
                                  onChange={() => togglePermission(r, p.code)}
                                  className="h-4 w-4 cursor-pointer rounded border-slate-300 text-brand accent-teal-700 disabled:cursor-not-allowed"
                                  aria-label={`${r.name} ${p.code}`}
                                />
                              </td>
                            );
                          })}
                        </tr>
                      ))}
                  </React.Fragment>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === "companies" && (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {companies.map((c) => (
            <div key={c.id} className="rounded-xl border border-border bg-surface p-5">
              <div className="flex items-start justify-between">
                <span className="rounded-md bg-teal-50 px-2 py-0.5 font-mono text-xs font-semibold text-teal-800">
                  {c.code} · {c.currency}
                </span>
                <StatusBadge status={c.is_active ? "active" : "cancelled"} label={c.is_active ? "Active" : "Inactive"} />
              </div>
              <h3 className="mt-3 text-base font-semibold text-ink">{c.name}</h3>
              <p className="mt-1 text-xs text-ink-muted">{c.country}</p>
              <p className="mt-1 text-xs text-ink-subtle">{c.email ?? c.address ?? "—"}</p>
            </div>
          ))}
        </div>
      )}

      {tab === "audit" && (
        <DataTable
          headers={["Action", "Summary", "Actor", "Entity", "When"]}
          isEmpty={logs.length === 0}
          emptyMessage="No audit entries yet."
        >
          {logs.map((l) => (
            <tr key={l.id} className="hover:bg-slate-50/70">
              <td className="px-4 py-3 font-mono text-xs font-semibold text-ink">{l.action}</td>
              <td className="px-4 py-3 text-ink">{l.summary}</td>
              <td className="px-4 py-3 text-xs text-ink-muted">{l.user_email ?? "system"}</td>
              <td className="px-4 py-3 text-xs text-ink-subtle">{l.entity_type}</td>
              <td className="px-4 py-3 text-xs text-ink-subtle">{relativeTime(l.created_at)}</td>
            </tr>
          ))}
        </DataTable>
      )}

      <Modal open={userModal} onClose={() => setUserModal(false)} title="Invite Enterprise User">
        <form onSubmit={createUser} className="space-y-4">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className={labelCls}>Full Name</label>
              <input name="full_name" required className={inputCls} />
            </div>
            <div>
              <label className={labelCls}>Job Title</label>
              <input name="job_title" className={inputCls} />
            </div>
            <div>
              <label className={labelCls}>Work Email</label>
              <input name="email" type="email" required className={inputCls} />
            </div>
            <div>
              <label className={labelCls}>Temporary Password (min 8 chars)</label>
              <input name="password" type="password" minLength={8} required className={inputCls} />
            </div>
            <div>
              <label className={labelCls}>Primary Company</label>
              <select name="company_id" required className={inputCls}>
                {companies.map((c) => (
                  <option key={c.id} value={c.id}>{c.name}</option>
                ))}
              </select>
            </div>
            <div>
              <label className={labelCls}>Role</label>
              <select name="role_id" required className={inputCls}>
                {roles.map((r) => (
                  <option key={r.id} value={r.id}>{r.name}</option>
                ))}
              </select>
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" className={btnSecondary} onClick={() => setUserModal(false)}>Cancel</button>
            <button type="submit" className={btnPrimary}>Create Account</button>
          </div>
        </form>
      </Modal>

      <Modal open={companyModal} onClose={() => setCompanyModal(false)} title="Add Subsidiary Company" maxWidth="md">
        <form onSubmit={createCompany} className="space-y-4">
          <div>
            <label className={labelCls}>Company Name</label>
            <input name="name" required className={inputCls} placeholder="Nexus APAC Pte Ltd" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className={labelCls}>Short Code</label>
              <input name="code" required className={inputCls} placeholder="APAC" />
            </div>
            <div>
              <label className={labelCls}>Currency</label>
              <input name="currency" defaultValue="USD" className={inputCls} />
            </div>
          </div>
          <div>
            <label className={labelCls}>Country</label>
            <input name="country" defaultValue="Singapore" className={inputCls} />
          </div>
          <div>
            <label className={labelCls}>Email</label>
            <input name="email" type="email" className={inputCls} />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" className={btnSecondary} onClick={() => setCompanyModal(false)}>Cancel</button>
            <button type="submit" className={btnPrimary}>Create Company</button>
          </div>
        </form>
      </Modal>

      <Modal
        open={Boolean(assignModal)}
        onClose={() => setAssignModal(null)}
        title={`Assign Role — ${assignModal?.full_name ?? ""}`}
        maxWidth="md"
      >
        <form onSubmit={assignRole} className="space-y-4">
          <div>
            <label className={labelCls}>Company</label>
            <select name="company_id" required className={inputCls}>
              {companies.map((c) => (
                <option key={c.id} value={c.id}>{c.name} ({c.code})</option>
              ))}
            </select>
          </div>
          <div>
            <label className={labelCls}>Role</label>
            <select name="role_id" required className={inputCls}>
              {roles.map((r) => (
                <option key={r.id} value={r.id}>{r.name}</option>
              ))}
            </select>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" className={btnSecondary} onClick={() => setAssignModal(null)}>Cancel</button>
            <button type="submit" className={btnPrimary}>Assign Role</button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
