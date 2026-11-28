import { useState, type FormEvent } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useAuth } from "../hooks/useAuth";
import { apiFetch } from "../lib/api";
import { ErrorBanner } from "../components/ErrorBanner";
import type { RestListResponse, RlsPolicyResponse, TableMetadata } from "../types/api";

export function DatabasePage() {
  const { activeProject } = useAuth();
  const projectId = activeProject?.id;
  const queryClient = useQueryClient();
  const [selectedTable, setSelectedTable] = useState<string>("");
  const [policyName, setPolicyName] = useState("");
  const [usingExpr, setUsingExpr] = useState("true");
  const [error, setError] = useState<unknown>(null);

  const { data: tables = [] } = useQuery({
    queryKey: ["tables", projectId],
    queryFn: () => apiFetch<TableMetadata[]>(`/api/v1/projects/${projectId}/tables`),
    enabled: Boolean(projectId),
  });

  const activeTable = selectedTable || tables[0]?.name || "";

  const { data: rowsData } = useQuery({
    queryKey: ["rest-rows", projectId, activeTable],
    queryFn: () =>
      apiFetch<RestListResponse>(`/api/v1/projects/${projectId}/rest/${activeTable}?limit=50`),
    enabled: Boolean(projectId && activeTable),
  });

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
        body: JSON.stringify({ name: policyName, command: "ALL", using_expr: usingExpr }),
      });
      setPolicyName("");
      await queryClient.invalidateQueries({ queryKey: ["policies", projectId, activeTable] });
    } catch (err) {
      setError(err);
    }
  }

  if (!projectId) return <p className="text-sm text-zinc-400">Select a project first.</p>;

  return (
    <div className="space-y-6">
      <h1 className="text-xl font-bold">Database & RLS</h1>
      <ErrorBanner error={error} />

      <div className="flex flex-wrap gap-2">
        {tables.map((t) => (
          <button
            key={t.name}
            type="button"
            onClick={() => setSelectedTable(t.name)}
            className={`rounded-md border px-3 py-1.5 text-sm ${
              activeTable === t.name
                ? "border-emerald-500 bg-emerald-500/15 text-emerald-300"
                : "border-zinc-800 bg-zinc-900 text-zinc-300"
            }`}
          >
            {t.name} ({t.columns.length} cols)
          </button>
        ))}
        {tables.length === 0 && (
          <p className="text-sm text-zinc-400">No tables yet. Create one in SQL Editor or AI Assistant.</p>
        )}
      </div>

      {activeTable && (
        <>
          <div className="overflow-x-auto rounded-lg border border-zinc-800 bg-zinc-900/50 p-4">
            <h2 className="mb-3 text-sm font-semibold text-zinc-300">
              Rows in <span className="text-emerald-400">{activeTable}</span> ({rowsData?.total ?? 0})
            </h2>
            <pre className="text-xs text-zinc-300">{JSON.stringify(rowsData?.data ?? [], null, 2)}</pre>
          </div>

          <div className="rounded-lg border border-zinc-800 bg-zinc-900/50 p-4 space-y-3">
            <h2 className="text-sm font-semibold text-zinc-300">RLS Policies ({policies.length})</h2>
            <ul className="space-y-1 text-xs text-zinc-300">
              {policies.map((p) => (
                <li key={p.policyname} className="rounded bg-zinc-950 px-3 py-2">
                  <span className="font-semibold text-emerald-400">{p.policyname}</span> ({p.cmd}) —{" "}
                  <code>{p.qual ?? p.with_check}</code>
                </li>
              ))}
            </ul>
            <form onSubmit={handleCreatePolicy} className="flex flex-wrap gap-2">
              <input
                type="text"
                required
                placeholder="policy_name"
                value={policyName}
                onChange={(e) => setPolicyName(e.target.value)}
                className="rounded border border-zinc-700 bg-zinc-950 px-2.5 py-1.5 text-xs"
              />
              <input
                type="text"
                required
                placeholder="USING expression"
                value={usingExpr}
                onChange={(e) => setUsingExpr(e.target.value)}
                className="flex-1 rounded border border-zinc-700 bg-zinc-950 px-2.5 py-1.5 text-xs"
              />
              <button
                type="submit"
                className="rounded bg-emerald-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-emerald-500"
              >
                Add Policy
              </button>
            </form>
          </div>
        </>
      )}
    </div>
  );
}
