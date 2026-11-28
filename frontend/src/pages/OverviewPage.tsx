import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Blocks, Code2, Database, FolderArchive, Table2, Terminal } from "lucide-react";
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
      <div className="sb-card p-6 text-sm text-sb-muted">
        Create your first project in the top bar to get started.
      </div>
    );
  }

  const stats = [
    { label: "Tables", value: tables.length, icon: Table2, to: "/dashboard/editor" },
    { label: "Storage Buckets", value: buckets.length, icon: FolderArchive, to: "/dashboard/storage" },
    { label: "Edge Functions", value: functions.length, icon: Code2, to: "/dashboard/functions" },
    { label: "Background Jobs", value: jobs.length, icon: Blocks, to: "/dashboard/integrations" },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold text-sb-text">{activeProject.name}</h1>
          <p className="mt-1 text-xs text-sb-muted">
            Schema:{" "}
            <code className="rounded border border-sb-border bg-sb-surface px-1.5 py-0.5 font-mono text-sb-brand">
              {activeProject.schema_name}
            </code>
          </p>
        </div>

        <div className="flex gap-2">
          <Link to="/dashboard/editor" className="sb-btn-secondary py-1.5 text-xs">
            <Table2 className="h-3.5 w-3.5 text-sb-brand" />
            Table Editor
          </Link>
          <Link to="/dashboard/sql" className="sb-btn-primary py-1.5 text-xs">
            <Terminal className="h-3.5 w-3.5" />
            SQL Editor
          </Link>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        {stats.map(({ label, value, icon: Icon, to }) => (
          <Link
            key={label}
            to={to}
            className="sb-card p-4 transition hover:border-sb-brand/40"
          >
            <div className="flex items-center justify-between text-xs text-sb-muted">
              <span>{label}</span>
              <Icon className="h-3.5 w-3.5 text-sb-brand" />
            </div>
            <div className="mt-2 font-mono text-2xl font-semibold text-sb-text">{value}</div>
          </Link>
        ))}
      </div>

      <div className="sb-card p-5">
        <div className="flex items-center gap-2 text-xs font-semibold text-sb-text">
          <Database className="h-4 w-4 text-sb-brand" />
          Quick Actions
        </div>
        <div className="mt-3 grid gap-3 sm:grid-cols-3">
          <Link
            to="/dashboard/database"
            className="rounded-md border border-sb-border bg-sb-bg p-3 text-xs transition hover:border-sb-brand/40"
          >
            <div className="font-medium text-sb-text">Manage RLS Policies</div>
            <div className="mt-1 text-sb-muted">Inspect columns and enforce row-level security.</div>
          </Link>
          <Link
            to="/dashboard/integrations"
            className="rounded-md border border-sb-border bg-sb-bg p-3 text-xs transition hover:border-sb-brand/40"
          >
            <div className="font-medium text-sb-text">Cron &amp; Queues</div>
            <div className="mt-1 text-sb-muted">Schedule recurring jobs and enqueue tasks.</div>
          </Link>
          <Link
            to="/dashboard/ai"
            className="rounded-md border border-sb-border bg-sb-bg p-3 text-xs transition hover:border-sb-brand/40"
          >
            <div className="font-medium text-sb-text">AI Schema Assistant</div>
            <div className="mt-1 text-sb-muted">Generate validated Postgres DDL from English.</div>
          </Link>
        </div>
      </div>
    </div>
  );
}
