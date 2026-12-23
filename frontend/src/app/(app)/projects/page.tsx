"use client";

import React, { useCallback, useEffect, useState } from "react";
import { ArrowRight, Clock, Plus } from "lucide-react";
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
import type { Project, Task, Timesheet } from "@/lib/types";

const TASK_COLS = ["todo", "in_progress", "review", "done"];

export default function ProjectsPage() {
  const { activeCompany, companyVersion, can } = useAuth();
  const currency = activeCompany?.currency ?? "USD";
  const [tab, setTab] = useState<"board" | "projects" | "timesheets">("board");
  const [projects, setProjects] = useState<Project[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [timesheets, setTimesheets] = useState<Timesheet[]>([]);
  const [error, setError] = useState<string | null>(null);

  const [projModal, setProjModal] = useState(false);
  const [taskModal, setTaskModal] = useState(false);
  const [tsModal, setTsModal] = useState(false);

  const load = useCallback(async () => {
    setError(null);
    try {
      const [p, t, ts] = await Promise.all([
        apiFetch<Project[]>("/projects"),
        apiFetch<Task[]>("/projects/tasks"),
        apiFetch<Timesheet[]>("/projects/timesheets"),
      ]);
      setProjects(p);
      setTasks(t);
      setTimesheets(ts);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load projects");
    }
  }, []);

  useEffect(() => {
    load();
  }, [load, companyVersion]);

  const moveTask = async (taskId: number, status: string) => {
    try {
      await apiFetch(`/projects/tasks/${taskId}`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
      });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to move task");
    }
  };

  const createProject = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    try {
      await apiFetch("/projects", {
        method: "POST",
        body: JSON.stringify({
          code: fd.get("code"),
          name: fd.get("name"),
          description: fd.get("description") || null,
          budget: Number(fd.get("budget") || 0),
          due_date: fd.get("due_date") || null,
        }),
      });
      setProjModal(false);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create project");
    }
  };

  const createTask = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    try {
      await apiFetch("/projects/tasks", {
        method: "POST",
        body: JSON.stringify({
          project_id: Number(fd.get("project_id")),
          title: fd.get("title"),
          priority: fd.get("priority") || "medium",
          status: fd.get("status") || "todo",
          estimated_hours: Number(fd.get("estimated_hours") || 4),
        }),
      });
      setTaskModal(false);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create task");
    }
  };

  const logTimesheet = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    try {
      await apiFetch("/projects/timesheets", {
        method: "POST",
        body: JSON.stringify({
          task_id: Number(fd.get("task_id")),
          hours: Number(fd.get("hours")),
          description: fd.get("description") || null,
        }),
      });
      setTsModal(false);
      setTab("timesheets");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to log hours");
    }
  };

  return (
    <div>
      <PageHeader
        title="Projects & Tasks"
        description="Coordinate enterprise initiatives with Kanban boards and time tracking."
        actions={
          can("projects:write") && (
            <>
              <button type="button" className={btnSecondary} onClick={() => setTsModal(true)}>
                <Clock className="h-4 w-4" /> Log Time
              </button>
              <button type="button" className={btnSecondary} onClick={() => setProjModal(true)}>
                <Plus className="h-4 w-4" /> Project
              </button>
              <button type="button" className={btnPrimary} onClick={() => setTaskModal(true)}>
                <Plus className="h-4 w-4" /> New Task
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
          { id: "board", label: "Kanban Board", count: tasks.length },
          { id: "projects", label: "Projects", count: projects.length },
          { id: "timesheets", label: "Timesheets", count: timesheets.length },
        ]}
      />

      {tab === "board" && (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
          {TASK_COLS.map((col) => {
            const colTasks = tasks.filter((t) => t.status === col);
            const nextCol = TASK_COLS[TASK_COLS.indexOf(col) + 1];
            return (
              <div key={col} className="flex flex-col rounded-xl border border-border bg-slate-100/70 p-3">
                <div className="mb-3 flex items-center justify-between px-1">
                  <span className="text-xs font-semibold uppercase tracking-wide text-ink">
                    {titleCase(col)}
                  </span>
                  <span className="num rounded-full bg-white px-2 py-0.5 text-[11px] font-semibold text-ink-subtle">
                    {colTasks.length}
                  </span>
                </div>
                <div className="space-y-2.5">
                  {colTasks.map((task) => (
                    <div
                      key={task.id}
                      className="rounded-lg border border-border bg-surface p-3.5 shadow-[0_1px_2px_rgba(15,23,42,0.03)]"
                    >
                      <div className="flex items-start justify-between gap-2">
                        <StatusBadge status={task.priority} />
                        <span className="num text-[11px] text-ink-subtle">{task.estimated_hours}h</span>
                      </div>
                      <p className="mt-2 text-sm font-semibold text-ink">{task.title}</p>
                      <p className="mt-0.5 truncate text-xs text-ink-subtle">{task.project_name}</p>
                      {nextCol && can("projects:write") && (
                        <button
                          type="button"
                          onClick={() => moveTask(task.id, nextCol)}
                          className="mt-3 inline-flex items-center gap-1 rounded-md bg-slate-100 px-2.5 py-1 text-[11px] font-medium text-ink hover:bg-slate-200"
                        >
                          Move to {titleCase(nextCol)} <ArrowRight className="h-3 w-3" />
                        </button>
                      )}
                    </div>
                  ))}
                  {colTasks.length === 0 && (
                    <p className="rounded-lg border border-dashed border-slate-300 py-6 text-center text-xs text-ink-subtle">
                      Empty
                    </p>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {tab === "projects" && (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
          {projects.map((p) => {
            const pct = p.task_count > 0 ? Math.round((p.done_count / p.task_count) * 100) : 0;
            return (
              <div key={p.id} className="rounded-xl border border-border bg-surface p-5">
                <div className="flex items-start justify-between">
                  <span className="rounded-md bg-slate-100 px-2 py-0.5 font-mono text-xs font-semibold text-ink-muted">
                    {p.code}
                  </span>
                  <StatusBadge status={p.status} />
                </div>
                <h3 className="mt-3 text-base font-semibold text-ink">{p.name}</h3>
                {p.description && <p className="mt-1 text-xs text-ink-muted">{p.description}</p>}
                <div className="mt-4">
                  <div className="mb-1 flex justify-between text-xs">
                    <span className="text-ink-muted">
                      {p.done_count}/{p.task_count} tasks complete
                    </span>
                    <span className="num font-semibold text-ink">{pct}%</span>
                  </div>
                  <div className="h-2 overflow-hidden rounded-full bg-slate-100">
                    <div className="h-full rounded-full bg-brand" style={{ width: `${pct}%` }} />
                  </div>
                </div>
                <div className="mt-4 flex justify-between border-t border-border pt-3 text-xs text-ink-muted">
                  <span className="num font-medium text-ink">{formatMoney(p.budget, currency)}</span>
                  <span>Due {formatDate(p.due_date)}</span>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {tab === "timesheets" && (
        <DataTable
          headers={["Date", "Task", "Hours", "Notes"]}
          isEmpty={timesheets.length === 0}
          emptyMessage="No timesheet entries logged."
        >
          {timesheets.map((ts) => (
            <tr key={ts.id} className="hover:bg-slate-50/70">
              <td className="px-4 py-3 text-ink-muted">{formatDate(ts.work_date)}</td>
              <td className="px-4 py-3 font-medium text-ink">{ts.task_title}</td>
              <td className="num px-4 py-3 font-semibold text-brand">{ts.hours} h</td>
              <td className="px-4 py-3 text-ink-muted">{ts.description ?? "—"}</td>
            </tr>
          ))}
        </DataTable>
      )}

      <Modal open={projModal} onClose={() => setProjModal(false)} title="Create Project" maxWidth="md">
        <form onSubmit={createProject} className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className={labelCls}>Code</label>
              <input name="code" required className={inputCls} placeholder="PRJ-NEW" />
            </div>
            <div>
              <label className={labelCls}>Budget ({currency})</label>
              <input name="budget" type="number" step="0.01" className={inputCls} defaultValue="50000" />
            </div>
          </div>
          <div>
            <label className={labelCls}>Project Name</label>
            <input name="name" required className={inputCls} />
          </div>
          <div>
            <label className={labelCls}>Description</label>
            <textarea name="description" rows={2} className={inputCls} />
          </div>
          <div>
            <label className={labelCls}>Due Date</label>
            <input name="due_date" type="date" className={inputCls} />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" className={btnSecondary} onClick={() => setProjModal(false)}>Cancel</button>
            <button type="submit" className={btnPrimary}>Create</button>
          </div>
        </form>
      </Modal>

      <Modal open={taskModal} onClose={() => setTaskModal(false)} title="New Task" maxWidth="md">
        <form onSubmit={createTask} className="space-y-4">
          <div>
            <label className={labelCls}>Project</label>
            <select name="project_id" required className={inputCls}>
              {projects.map((p) => (
                <option key={p.id} value={p.id}>{p.name}</option>
              ))}
            </select>
          </div>
          <div>
            <label className={labelCls}>Title</label>
            <input name="title" required className={inputCls} />
          </div>
          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className={labelCls}>Column</label>
              <select name="status" className={inputCls}>
                {TASK_COLS.map((c) => (
                  <option key={c} value={c}>{titleCase(c)}</option>
                ))}
              </select>
            </div>
            <div>
              <label className={labelCls}>Priority</label>
              <select name="priority" className={inputCls} defaultValue="medium">
                <option value="low">Low</option>
                <option value="medium">Medium</option>
                <option value="high">High</option>
                <option value="urgent">Urgent</option>
              </select>
            </div>
            <div>
              <label className={labelCls}>Est. Hours</label>
              <input name="estimated_hours" type="number" step="0.5" defaultValue="4" className={inputCls} />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" className={btnSecondary} onClick={() => setTaskModal(false)}>Cancel</button>
            <button type="submit" className={btnPrimary}>Add Task</button>
          </div>
        </form>
      </Modal>

      <Modal open={tsModal} onClose={() => setTsModal(false)} title="Log Timesheet" maxWidth="md">
        <form onSubmit={logTimesheet} className="space-y-4">
          <div>
            <label className={labelCls}>Task</label>
            <select name="task_id" required className={inputCls}>
              {tasks.map((t) => (
                <option key={t.id} value={t.id}>{t.title}</option>
              ))}
            </select>
          </div>
          <div>
            <label className={labelCls}>Hours Worked</label>
            <input name="hours" type="number" step="0.5" min="0.5" max="24" required defaultValue="2" className={inputCls} />
          </div>
          <div>
            <label className={labelCls}>Notes</label>
            <input name="description" className={inputCls} placeholder="What did you accomplish?" />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" className={btnSecondary} onClick={() => setTsModal(false)}>Cancel</button>
            <button type="submit" className={btnPrimary}>Log Hours</button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
