import { useState, type FormEvent } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Database, Shield } from "lucide-react";
import { useAuth } from "../hooks/useAuth";
import { apiFetch } from "../lib/api";
import { ErrorBanner } from "../components/ErrorBanner";
import type { RlsPolicyResponse, TableMetadata } from "../types/api";

export function DatabasePage() {
  const { activeProject } = useAuth();
  const projectId = activeProject?.id;
  const queryClient = useQueryClient();
  const [selectedTable, setSelectedTable] = useState<string>("");
  const [policyName, setPolicyName] = useState("");
  const [command, setCommand] = useState("ALL");
  const [usingExpr, setUsingExpr] = useState("true");
  const [error, setError] = useState<unknown>(null);

  const { data: tables = [] } = useQuery({
    queryKey: ["tables", projectId],
    queryFn: () => apiFetch<TableMetadata[]>(`/api/v1/projects/${projectId}/tables`),
    enabled: Boolean(projectId),
  });

  const activeMeta = tables.find((t) => t.name === selectedTable) ?? tables[0];
  const activeTable = activeMeta?.name ?? "";

  const { data: policies = [] } = useQuery({
    queryKey: ["policies", projectId, activeTable],
    queryFn: () =>
      apiFetch<RlsPolicyResponse[]>(`/api/v1/projects/${projectId}/tables/${activeTable}/policies`),
    enabled: Boolean(projectId && activeTable),
  });

  async function handleCreatePolicy(e: FormEvent): Promise<void> {
    e.preventDefault();
    if (!projectId || !activeTable) return;
    setError(null);
    try {
      await apiFetch(`/api/v1/projects/${projectId}/tables/${activeTable}/policies`, {
        method: "POST",
        body: JSON.stringify({ name: policyName, command, using_expr: usingExpr }),
      });
      setPolicyName("");
      await queryClient.invalidateQueries({ queryKey: ["policies", projectId, activeTable] });
    } catch (err) {
      setError(err);
    }
  }

  if (!projectId) {
    return (
      <div className="sb-card p-6 text-sm text-sb-muted">
        Select or create a project first to inspect schemas and RLS policies.
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-lg font-semibold text-sb-text">Database &amp; RLS Policies</h1>
        <p className="text-xs text-sb-muted">
          Inspect table columns and manage Postgres Row-Level Security policies for{" "}
          <span className="font-mono text-sb-brand">{activeProject.schema_name}</span>.
        </p>
      </div>

      <ErrorBanner error={error} />

      <div className="flex flex-wrap gap-2">
        {tables.map((t) => (
          <button
            key={t.name}
            type="button"
            onClick={() => setSelectedTable(t.name)}
            className={`inline-flex items-center gap-2 rounded-md border px-3 py-1.5 text-xs font-medium transition ${
              activeTable === t.name
                ? "border-sb-brand/50 bg-sb-brand/10 text-sb-brand"
                : "border-sb-border bg-sb-surface text-sb-muted hover:text-sb-text"
            }`}
          >
            <Database className="h-3.5 w-3.5" />
            {t.name}
            <span className="font-mono text-[10px] opacity-75">({t.columns.length})</span>
          </button>
        ))}
        {tables.length === 0 && (
          <p className="text-xs text-sb-muted">
            No tables yet. Create one in SQL Editor or AI Assistant.
          </p>
        )}
      </div>

      {activeMeta && (
        <div className="grid gap-6 lg:grid-cols-12">
          {/* Schema Columns Table */}
          <div className="sb-card overflow-hidden lg:col-span-6">
            <div className="border-b border-sb-border bg-sb-surface-2/50 px-4 py-2.5 text-xs font-semibold text-sb-text">
              Columns in <span className="font-mono text-sb-brand">{activeMeta.name}</span>
            </div>
            <table className="w-full text-left font-mono text-xs">
              <thead className="border-b border-sb-border text-sb-muted">
                <tr>
                  <th className="px-4 py-2 font-medium">Column</th>
                  <th className="px-4 py-2 font-medium">Type</th>
                  <th className="px-4 py-2 font-medium">Nullable</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-sb-border">
                {activeMeta.columns.map((col) => (
                  <tr key={col.name} className="hover:bg-sb-surface-2/40">
                    <td className="px-4 py-2 text-sb-text">{col.name}</td>
                    <td className="px-4 py-2 text-sb-brand">{col.data_type}</td>
                    <td className="px-4 py-2 text-sb-muted">{col.is_nullable ? "YES" : "NO"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* RLS Policy Manager */}
          <div className="sb-card space-y-4 p-4 lg:col-span-6">
            <div className="flex items-center gap-2 text-xs font-semibold text-sb-text">
              <Shield className="h-4 w-4 text-sb-brand" />
              RLS Policies ({policies.length})
            </div>

            <div className="space-y-2">
              {policies.map((p) => (
                <div
                  key={p.policyname}
                  className="flex items-center justify-between rounded-md border border-sb-border bg-sb-bg px-3 py-2 text-xs"
                >
                  <div>
                    <span className="font-mono font-semibold text-sb-brand">{p.policyname}</span>
                    <span className="ml-2 rounded bg-sb-surface-2 px-1.5 py-0.5 font-mono text-[10px] text-sb-muted">
                      {p.cmd}
                    </span>
                  </div>
                  <code className="font-mono text-sb-text">{p.qual ?? p.with_check}</code>
                </div>
              ))}
              {policies.length === 0 && (
                <p className="text-xs text-sb-muted">No RLS policies defined on this table yet.</p>
              )}
            </div>

            <form onSubmit={handleCreatePolicy} className="space-y-2 border-t border-sb-border pt-3">
              <div className="grid gap-2 sm:grid-cols-3">
                <input
                  type="text"
                  required
                  placeholder="policy_name"
                  value={policyName}
                  onChange={(e) => setPolicyName(e.target.value)}
                  className="sb-input text-xs sm:col-span-2"
                />
                <select
                  value={command}
                  onChange={(e) => setCommand(e.target.value)}
                  className="sb-input text-xs"
                >
                  <option value="ALL">ALL</option>
                  <option value="SELECT">SELECT</option>
                  <option value="INSERT">INSERT</option>
                  <option value="UPDATE">UPDATE</option>
                  <option value="DELETE">DELETE</option>
                </select>
              </div>
              <div className="flex gap-2">
                <input
                  type="text"
                  required
                  placeholder="USING expression (e.g. true)"
                  value={usingExpr}
                  onChange={(e) => setUsingExpr(e.target.value)}
                  className="sb-input flex-1 font-mono text-xs"
                />
                <button type="submit" className="sb-btn-primary py-1.5 text-xs">
                  Add Policy
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
