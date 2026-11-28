import { useQuery } from "@tanstack/react-query";
import { useAuth } from "../hooks/useAuth";
import { apiFetch } from "../lib/api";
import type { BucketResponse, FunctionResponse, JobResponse, TableMetadata } from "../types/api";

export function OverviewPage() {
  const { activeProject } = useAuth();
  const projectId = activeProject?.id;

  const { data: tables = [] } = useQuery({
    queryKey: ["tables", projectId],
    queryFn: () => apiFetch<TableMetadata[]>(`/api/v1/projects/${projectId}/tables`),
    enabled: Boolean(projectId),
  });

  const { data: buckets = [] } = useQuery({
    queryKey: ["buckets", projectId],
    queryFn: () => apiFetch<BucketResponse[]>(`/api/v1/projects/${projectId}/storage/buckets`),
    enabled: Boolean(projectId),
  });

  const { data: functions = [] } = useQuery({
    queryKey: ["functions", projectId],
    queryFn: () => apiFetch<FunctionResponse[]>(`/api/v1/projects/${projectId}/functions`),
    enabled: Boolean(projectId),
  });

  const { data: jobs = [] } = useQuery({
    queryKey: ["jobs", projectId],
    queryFn: () => apiFetch<JobResponse[]>(`/api/v1/projects/${projectId}/jobs`),
    enabled: Boolean(projectId),
  });

  if (!activeProject) {
    return (
      <div className="rounded-xl border border-zinc-800 bg-zinc-900/50 p-6 text-sm text-zinc-400">
        Create your first project in the sidebar to get started.
      </div>
    );
  }

  const stats = [
    { label: "Tables", value: tables.length },
    { label: "Storage Buckets", value: buckets.length },
    { label: "Functions", value: functions.length },
    { label: "Jobs", value: jobs.length },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">{activeProject.name}</h1>
        <p className="text-sm text-zinc-400">
          Schema: <code className="text-emerald-400">{activeProject.schema_name}</code>
        </p>
      </div>

      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        {stats.map((stat) => (
          <div key={stat.label} className="rounded-xl border border-zinc-800 bg-zinc-900/60 p-4">
            <div className="text-xs uppercase text-zinc-500">{stat.label}</div>
            <div className="mt-1 text-3xl font-semibold text-zinc-100">{stat.value}</div>
          </div>
        ))}
      </div>
    </div>
  );
}
