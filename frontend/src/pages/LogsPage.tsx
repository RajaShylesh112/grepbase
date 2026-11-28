import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useAuth } from "../hooks/useAuth";
import { apiFetch } from "../lib/api";
import type { ActivityLogResponse } from "../types/api";

export function LogsPage() {
  const { activeProject } = useAuth();
  const projectId = activeProject?.id;
  const [category, setCategory] = useState("");

  const { data: logs = [] } = useQuery({
    queryKey: ["logs", projectId, category],
    queryFn: () => {
      const qs = category ? `?category=${encodeURIComponent(category)}` : "";
      return apiFetch<ActivityLogResponse[]>(`/api/v1/projects/${projectId}/logs${qs}`);
    },
    enabled: Boolean(projectId),
  });

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-bold">Activity Logs</h1>
        <select
          aria-label="Log category"
          value={category}
          onChange={(e) => setCategory(e.target.value)}
          className="rounded border border-zinc-700 bg-zinc-900 px-3 py-1.5 text-sm"
        >
          <option value="">All Categories</option>
          <option value="sql">SQL</option>
          <option value="function">Functions</option>
          <option value="job">Jobs</option>
        </select>
      </div>

      <div className="rounded-lg border border-zinc-800 bg-zinc-900/50 p-4">
        <pre className="max-h-96 overflow-y-auto text-xs text-zinc-300">
          {JSON.stringify(logs, null, 2)}
        </pre>
      </div>
    </div>
  );
}
