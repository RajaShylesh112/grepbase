import { useState, type FormEvent } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useAuth } from "../hooks/useAuth";
import { apiFetch } from "../lib/api";
import { ErrorBanner } from "../components/ErrorBanner";
import type { CronResponse, JobResponse } from "../types/api";

export function JobsPage() {
  const { activeProject } = useAuth();
  const projectId = activeProject?.id;
  const queryClient = useQueryClient();
  const [jobType, setJobType] = useState("noop");
  const [error, setError] = useState<unknown>(null);

  const { data: jobs = [] } = useQuery({
    queryKey: ["jobs", projectId],
    queryFn: () => apiFetch<JobResponse[]>(`/api/v1/projects/${projectId}/jobs`),
    enabled: Boolean(projectId),
  });

  const { data: crons = [] } = useQuery({
    queryKey: ["crons", projectId],
    queryFn: () => apiFetch<CronResponse[]>(`/api/v1/projects/${projectId}/cron`),
    enabled: Boolean(projectId),
  });

  async function handleEnqueue(e: FormEvent): Promise<void> {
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

  return (
    <div className="space-y-6">
      <h1 className="text-xl font-bold">Background Jobs & Cron</h1>
      <ErrorBanner error={error} />

      <form onSubmit={handleEnqueue} className="flex gap-2">
        <input
          type="text"
          value={jobType}
          onChange={(e) => setJobType(e.target.value)}
          className="rounded border border-zinc-700 bg-zinc-900 px-3 py-1.5 text-sm"
        />
        <button
          type="submit"
          disabled={!projectId}
          className="rounded bg-emerald-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-emerald-500"
        >
          Enqueue Job
        </button>
      </form>

      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-lg border border-zinc-800 bg-zinc-900/50 p-4">
          <h2 className="mb-2 text-sm font-semibold">Recent Jobs ({jobs.length})</h2>
          <pre className="max-h-72 overflow-y-auto text-xs text-zinc-300">
            {JSON.stringify(jobs, null, 2)}
          </pre>
        </div>
        <div className="rounded-lg border border-zinc-800 bg-zinc-900/50 p-4">
          <h2 className="mb-2 text-sm font-semibold">Cron Schedules ({crons.length})</h2>
          <pre className="max-h-72 overflow-y-auto text-xs text-zinc-300">
            {JSON.stringify(crons, null, 2)}
          </pre>
        </div>
      </div>
    </div>
  );
}
