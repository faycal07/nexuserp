"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Check, Plus, X } from "lucide-react";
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
import type { Department, Employee, LeaveRequest } from "@/lib/types";

export default function HrPage() {
  const { activeCompany, companyVersion, can } = useAuth();
  const currency = activeCompany?.currency ?? "USD";
  const [tab, setTab] = useState<"employees" | "departments" | "leaves">("employees");
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [leaves, setLeaves] = useState<LeaveRequest[]>([]);
  const [error, setError] = useState<string | null>(null);

  const [empModal, setEmpModal] = useState(false);
  const [deptModal, setDeptModal] = useState(false);
  const [leaveModal, setLeaveModal] = useState(false);

  const load = useCallback(async () => {
    setError(null);
    try {
      const [e, d, l] = await Promise.all([
        apiFetch<Employee[]>("/hr/employees"),
        apiFetch<Department[]>("/hr/departments"),
        apiFetch<LeaveRequest[]>("/hr/leave-requests"),
      ]);
      setEmployees(e);
      setDepartments(d);
      setLeaves(l);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load HR data");
    }
  }, []);

  useEffect(() => {
    load();
  }, [load, companyVersion]);

  const createEmployee = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    try {
      await apiFetch("/hr/employees", {
        method: "POST",
        body: JSON.stringify({
          employee_code: fd.get("employee_code"),
          full_name: fd.get("full_name"),
          email: fd.get("email"),
          job_title: fd.get("job_title"),
          department_id: fd.get("department_id") ? Number(fd.get("department_id")) : null,
          salary: Number(fd.get("salary") || 0),
        }),
      });
      setEmpModal(false);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add employee");
    }
  };

  const createDept = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    try {
      await apiFetch("/hr/departments", {
        method: "POST",
        body: JSON.stringify({
          name: fd.get("name"),
          code: fd.get("code") || null,
          budget: Number(fd.get("budget") || 0),
        }),
      });
      setDeptModal(false);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create department");
    }
  };

  const createLeave = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    try {
      await apiFetch("/hr/leave-requests", {
        method: "POST",
        body: JSON.stringify({
          employee_id: Number(fd.get("employee_id")),
          leave_type: fd.get("leave_type"),
          start_date: fd.get("start_date"),
          end_date: fd.get("end_date"),
          reason: fd.get("reason") || null,
        }),
      });
      setLeaveModal(false);
      setTab("leaves");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit leave request");
    }
  };

  const decideLeave = async (id: number, decision: "approve" | "reject") => {
    try {
      await apiFetch(`/hr/leave-requests/${id}/${decision}`, { method: "POST" });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Action failed");
    }
  };

  return (
    <div>
      <PageHeader
        title="HR & People"
        description="Manage employee directory, department budgets, and time-off approval workflows."
        actions={
          can("hr:write") && (
            <>
              <button type="button" className={btnSecondary} onClick={() => setDeptModal(true)}>
                <Plus className="h-4 w-4" /> Department
              </button>
              <button type="button" className={btnSecondary} onClick={() => setLeaveModal(true)}>
                <Plus className="h-4 w-4" /> Leave Request
              </button>
              <button type="button" className={btnPrimary} onClick={() => setEmpModal(true)}>
                <Plus className="h-4 w-4" /> Add Employee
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
          { id: "employees", label: "Employees", count: employees.length },
          { id: "departments", label: "Departments", count: departments.length },
          { id: "leaves", label: "Leave Requests", count: leaves.length },
        ]}
      />

      {tab === "employees" && (
        <DataTable
          headers={["Code", "Employee", "Job Title", "Department", "Hire Date", "Compensation", "Status"]}
          isEmpty={employees.length === 0}
          emptyMessage="No employees registered."
        >
          {employees.map((emp) => (
            <tr key={emp.id} className="hover:bg-slate-50/70">
              <td className="px-4 py-3 font-mono text-xs font-semibold text-ink">{emp.employee_code}</td>
              <td className="px-4 py-3">
                <p className="font-medium text-ink">{emp.full_name}</p>
                <p className="text-xs text-ink-subtle">{emp.email}</p>
              </td>
              <td className="px-4 py-3 text-ink-muted">{emp.job_title}</td>
              <td className="px-4 py-3 text-ink-muted">{emp.department_name ?? "—"}</td>
              <td className="px-4 py-3 text-ink-muted">{formatDate(emp.hire_date)}</td>
              <td className="num px-4 py-3 font-medium text-ink">{formatMoney(emp.salary, currency)}</td>
              <td className="px-4 py-3"><StatusBadge status={emp.status} /></td>
            </tr>
          ))}
        </DataTable>
      )}

      {tab === "departments" && (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {departments.map((d) => (
            <div key={d.id} className="rounded-xl border border-border bg-surface p-5">
              <span className="rounded-md bg-slate-100 px-2 py-0.5 font-mono text-xs font-semibold text-ink-muted">
                {d.code ?? "DEPT"}
              </span>
              <h3 className="mt-3 text-base font-semibold text-ink">{d.name}</h3>
              <p className="num mt-2 text-xl font-semibold text-brand">{formatMoney(d.budget, currency)}</p>
              <p className="mt-1 text-xs text-ink-subtle">{d.employee_count} team members</p>
            </div>
          ))}
        </div>
      )}

      {tab === "leaves" && (
        <DataTable
          headers={["Employee", "Type", "Dates", "Days", "Reason", "Status", "Actions"]}
          isEmpty={leaves.length === 0}
          emptyMessage="No leave requests submitted."
        >
          {leaves.map((lr) => (
            <tr key={lr.id} className="hover:bg-slate-50/70">
              <td className="px-4 py-3 font-medium text-ink">{lr.employee_name}</td>
              <td className="px-4 py-3 text-ink-muted">{titleCase(lr.leave_type)}</td>
              <td className="px-4 py-3 text-xs text-ink-muted">
                {formatDate(lr.start_date)} → {formatDate(lr.end_date)}
              </td>
              <td className="num px-4 py-3 font-semibold text-ink">{lr.days_count}</td>
              <td className="px-4 py-3 text-xs text-ink-muted">{lr.reason ?? "—"}</td>
              <td className="px-4 py-3"><StatusBadge status={lr.status} /></td>
              <td className="px-4 py-3">
                {lr.status === "pending" && can("hr:approve") && (
                  <div className="flex gap-1.5">
                    <button
                      type="button"
                      onClick={() => decideLeave(lr.id, "approve")}
                      className="rounded-md bg-emerald-50 p-1.5 text-emerald-700 hover:bg-emerald-100"
                      title="Approve"
                    >
                      <Check className="h-3.5 w-3.5" />
                    </button>
                    <button
                      type="button"
                      onClick={() => decideLeave(lr.id, "reject")}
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

      <Modal open={empModal} onClose={() => setEmpModal(false)} title="Add Employee">
        <form onSubmit={createEmployee} className="space-y-4">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className={labelCls}>Employee Code</label>
              <input name="employee_code" required className={inputCls} placeholder="EMP-200" />
            </div>
            <div>
              <label className={labelCls}>Department</label>
              <select name="department_id" className={inputCls}>
                <option value="">Unassigned</option>
                {departments.map((d) => (
                  <option key={d.id} value={d.id}>{d.name}</option>
                ))}
              </select>
            </div>
            <div>
              <label className={labelCls}>Full Name</label>
              <input name="full_name" required className={inputCls} />
            </div>
            <div>
              <label className={labelCls}>Work Email</label>
              <input name="email" type="email" required className={inputCls} />
            </div>
            <div>
              <label className={labelCls}>Job Title</label>
              <input name="job_title" required className={inputCls} />
            </div>
            <div>
              <label className={labelCls}>Annual Salary ({currency})</label>
              <input name="salary" type="number" step="0.01" className={inputCls} defaultValue="80000" />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" className={btnSecondary} onClick={() => setEmpModal(false)}>Cancel</button>
            <button type="submit" className={btnPrimary}>Save Employee</button>
          </div>
        </form>
      </Modal>

      <Modal open={deptModal} onClose={() => setDeptModal(false)} title="Create Department" maxWidth="md">
        <form onSubmit={createDept} className="space-y-4">
          <div>
            <label className={labelCls}>Department Name</label>
            <input name="name" required className={inputCls} />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className={labelCls}>Code</label>
              <input name="code" className={inputCls} placeholder="MKT" />
            </div>
            <div>
              <label className={labelCls}>Annual Budget</label>
              <input name="budget" type="number" step="0.01" className={inputCls} defaultValue="150000" />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" className={btnSecondary} onClick={() => setDeptModal(false)}>Cancel</button>
            <button type="submit" className={btnPrimary}>Create</button>
          </div>
        </form>
      </Modal>

      <Modal open={leaveModal} onClose={() => setLeaveModal(false)} title="Request Leave" maxWidth="md">
        <form onSubmit={createLeave} className="space-y-4">
          <div>
            <label className={labelCls}>Employee</label>
            <select name="employee_id" required className={inputCls}>
              {employees.map((e) => (
                <option key={e.id} value={e.id}>{e.full_name} ({e.employee_code})</option>
              ))}
            </select>
          </div>
          <div>
            <label className={labelCls}>Leave Type</label>
            <select name="leave_type" className={inputCls}>
              <option value="annual">Annual Leave</option>
              <option value="sick">Sick Leave</option>
              <option value="unpaid">Unpaid Leave</option>
              <option value="parental">Parental Leave</option>
            </select>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className={labelCls}>Start Date</label>
              <input name="start_date" type="date" required className={inputCls} />
            </div>
            <div>
              <label className={labelCls}>End Date</label>
              <input name="end_date" type="date" required className={inputCls} />
            </div>
          </div>
          <div>
            <label className={labelCls}>Reason</label>
            <input name="reason" className={inputCls} />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" className={btnSecondary} onClick={() => setLeaveModal(false)}>Cancel</button>
            <button type="submit" className={btnPrimary}>Submit Request</button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
