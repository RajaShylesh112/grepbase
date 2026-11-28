import { useState, type FormEvent } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Blocks, Clock, Layers, Play } from "lucide-react";
import { useAuth } from "../hooks/useAuth";
import { apiFetch } from "../lib/api";
import { ErrorBanner } from "../components/ErrorBanner";
import type { CronResponse, JobResponse } from "../types/api";

export function IntegrationsPage() {
  const { activeProject } = useAuth();
  const projectId = activeProject?.id;
  const queryClient = useQueryClient();

  const [activeTab, setActiveTab] = useState<"cron" | "queues">("cron");
  const [cronName, setCronName] = useState("");
  const [cronSchedule, setCronSchedule] = useState("*/5 * * * *");
  const [cronJobType, setCronJobType] = useState("noop");
  const [jobType, setJobType] = useState("noop");
  const [error, setError] = useState<unknown>(null);

  const { data: crons = [] } = useQuery({
    queryKey: ["crons", projectId],
    queryFn: () => apiFetch<CronResponse[]>(`/api/v1/projects/${projectId}/cron`),
    enabled: Boolean(projectId),
  });

  const { data: jobs = [] } = useQuery({
    queryKey: ["jobs", projectId],
    queryFn: () => apiFetch<JobResponse[]>(`/api/v1/projects/${projectId}/jobs`),
    enabled: Boolean(projectId),
  });

  async function handleCreateCron(e: FormEvent): Promise<void> {
    e.preventDefault();
    if (!projectId) return;
    setError(null);
    try {
      await apiFetch(`/api/v1/projects/${projectId}/cron`, {
        method: "POST",
        body: JSON.stringify({
          name: cronName.trim(),
          schedule: cronSchedule.trim(),
          job_type: cronJobType.trim(),
          payload: { source: "studio" },
        }),
      });
      setCronName("");
      await queryClient.invalidateQueries({ queryKey: ["crons", projectId] });
    } catch (err) {
      setError(err);
    }
  }

  async function handleEnqueueJob(e: FormEvent): Promise<void> {
    e.preventDefault();
    if (!projectId) return;
    setError(null);
    try {
      await apiFetch(`/api/v1/projects/${projectId}/jobs`, {
        method: "POST",
        body: JSON.stringify({ job_type: jobType, payload: { source: "studio" } }),
      });
      await queryClient.invalidateQueries({ queryKey: ["jobs", projectId] });
    } catch (err) {
      setError(err);
    }
  }

  if (!projectId) {
    return (
      <div className="sb-card p-6 text-sm text-sb-muted">
        Select or create a project first to manage Cron &amp; Queues.
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <Blocks className="h-4 w-4 text-sb-brand" />
            <h1 className="text-lg font-semibold text-sb-text">Integrations — Cron &amp; Queues</h1>
          </div>
          <p className="mt-1 text-xs text-sb-muted">
            Schedule recurring tasks and enqueue durable Redis-backed background jobs.
          </p>
        </div>

        <div className="inline-flex rounded-lg border border-sb-border bg-sb-surface p-1">
          <button
            type="button"
            onClick={() => setActiveTab("cron")}
            className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium transition ${
              activeTab === "cron"
                ? "bg-sb-surface-2 text-sb-text"
                : "text-sb-muted hover:text-sb-text"
            }`}
          >
            <Clock className="h-3.5 w-3.5 text-sb-brand" />
            Cron Jobs ({crons.length})
          </button>
          <button
            type="button"
            onClick={() => setActiveTab("queues")}
            className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium transition ${
              activeTab === "queues"
                ? "bg-sb-surface-2 text-sb-text"
                : "text-sb-muted hover:text-sb-text"
            }`}
          >
            <Layers className="h-3.5 w-3.5 text-sb-brand" />
            Queues &amp; Jobs ({jobs.length})
          </button>
        </div>
      </div>

      <ErrorBanner error={error} />

      {activeTab === "cron" ? (
        <div className="space-y-4">
          <form onSubmit={handleCreateCron} className="sb-card flex flex-wrap items-end gap-3 p-4">
            <div className="min-w-[160px] flex-1">
              <label className="mb-1 block text-[11px] font-medium text-sb-muted">Job Name</label>
              <input
                type="text"
                required
                placeholder="nightly-vacuum"
                value={cronName}
                onChange={(e) => setCronName(e.target.value)}
                className="sb-input w-full text-xs"
              />
            </div>
            <div className="w-40">
              <label className="mb-1 block text-[11px] font-medium text-sb-muted">
                Cron Expression
              </label>
              <input
                type="text"
                required
                value={cronSchedule}
                onChange={(e) => setCronSchedule(e.target.value)}
                className="sb-input w-full font-mono text-xs"
              />
            </div>
            <div className="w-36">
              <label className="mb-1 block text-[11px] font-medium text-sb-muted">Job Type</label>
              <input
                type="text"
                required
                value={cronJobType}
                onChange={(e) => setCronJobType(e.target.value)}
                className="sb-input w-full font-mono text-xs"
              />
            </div>
            <button type="submit" className="sb-btn-primary py-1.5 text-xs">
              Create Cron Job
            </button>
          </form>

          <div className="sb-card overflow-hidden">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-sb-border bg-sb-surface-2/50 text-sb-muted">
                <tr>
                  <th className="px-4 py-2.5 font-medium">Name</th>
                  <th className="px-4 py-2.5 font-medium">Schedule</th>
                  <th className="px-4 py-2.5 font-medium">Type</th>
                  <th className="px-4 py-2.5 font-medium">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-sb-border">
                {crons.map((c) => (
                  <tr key={c.id} className="hover:bg-sb-surface-2/40">
                    <td className="px-4 py-2.5 font-medium text-sb-text">{c.name}</td>
                    <td className="px-4 py-2.5 font-mono text-sb-brand">{c.schedule}</td>
                    <td className="px-4 py-2.5 font-mono text-sb-muted">{c.job_type}</td>
                    <td className="px-4 py-2.5">
                      <span
                        className={`rounded-full px-2 py-0.5 text-[10px] font-medium ${
                          c.enabled
                            ? "bg-sb-brand/15 text-sb-brand"
                            : "bg-sb-surface-2 text-sb-muted"
                        }`}
                      >
                        {c.enabled ? "active" : "paused"}
                      </span>
                    </td>
                  </tr>
                ))}
                {crons.length === 0 && (
                  <tr>
                    <td colSpan={4} className="px-4 py-8 text-center text-sb-muted">
                      No cron schedules configured yet.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      ) : (
        <div className="space-y-4">
          <form onSubmit={handleEnqueueJob} className="sb-card flex flex-wrap items-end gap-3 p-4">
            <div className="w-56">
              <label className="mb-1 block text-[11px] font-medium text-sb-muted">Job Type</label>
              <input
                type="text"
                required
                value={jobType}
                onChange={(e) => setJobType(e.target.value)}
                className="sb-input w-full font-mono text-xs"
              />
            </div>
            <button type="submit" className="sb-btn-primary py-1.5 text-xs">
              <Play className="h-3.5 w-3.5" />
              Enqueue Job
            </button>
          </form>

          <div className="sb-card overflow-hidden">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-sb-border bg-sb-surface-2/50 text-sb-muted">
                <tr>
                  <th className="px-4 py-2.5 font-medium">ID</th>
                  <th className="px-4 py-2.5 font-medium">Job Type</th>
                  <th className="px-4 py-2.5 font-medium">Status</th>
                  <th className="px-4 py-2.5 font-medium">Attempts</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-sb-border">
                {jobs.map((j) => (
                  <tr key={j.id} className="hover:bg-sb-surface-2/40">
                    <td className="px-4 py-2.5 font-mono text-sb-muted">{j.id.slice(0, 8)}</td>
                    <td className="px-4 py-2.5 font-mono text-sb-text">{j.job_type}</td>
                    <td className="px-4 py-2.5">
                      <span className="rounded-full bg-sb-brand/15 px-2 py-0.5 font-mono text-[10px] text-sb-brand">
                        {j.status}
                      </span>
                    </td>
                    <td className="px-4 py-2.5 font-mono text-sb-muted">
                      {j.attempts}/{j.max_attempts}
                    </td>
                  </tr>
                ))}
                {jobs.length === 0 && (
                  <tr>
                    <td colSpan={4} className="px-4 py-8 text-center text-sb-muted">
                      No background jobs queued yet.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
