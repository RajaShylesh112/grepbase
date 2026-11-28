import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Activity } from "lucide-react";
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
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-lg font-semibold text-sb-text">Activity Logs</h1>
          <p className="text-xs text-sb-muted">
            Inspect SQL, Edge Function, and background job execution logs.
          </p>
        </div>

        <select
          aria-label="Log category"
          value={category}
          onChange={(e) => setCategory(e.target.value)}
          className="sb-input text-xs"
        >
          <option value="">All Categories</option>
          <option value="sql">SQL</option>
          <option value="function">Functions</option>
          <option value="job">Jobs</option>
        </select>
      </div>

      <div className="sb-card overflow-hidden">
        <div className="flex items-center gap-2 border-b border-sb-border bg-sb-surface-2/50 px-4 py-2.5 text-xs font-semibold text-sb-text">
          <Activity className="h-3.5 w-3.5 text-sb-brand" />
          Events ({logs.length})
        </div>
        <table className="w-full text-left text-xs">
          <thead className="border-b border-sb-border text-sb-muted">
            <tr>
              <th className="px-4 py-2 font-medium">Category</th>
              <th className="px-4 py-2 font-medium">Status</th>
              <th className="px-4 py-2 font-medium">Message</th>
              <th className="px-4 py-2 font-medium">Timestamp</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-sb-border">
            {logs.map((log) => (
              <tr key={log.id} className="hover:bg-sb-surface-2/40">
                <td className="px-4 py-2 font-mono text-sb-brand">{log.category}</td>
                <td className="px-4 py-2 font-mono text-sb-text">{log.status}</td>
                <td className="px-4 py-2 text-sb-text">{log.message}</td>
                <td className="px-4 py-2 font-mono text-sb-muted">{log.created_at}</td>
              </tr>
            ))}
            {logs.length === 0 && (
              <tr>
                <td colSpan={4} className="px-4 py-8 text-center text-sb-muted">
                  No logs recorded yet.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
