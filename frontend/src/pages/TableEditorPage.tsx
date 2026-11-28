import { useState, type FormEvent } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, RefreshCw, Search, Table2, X } from "lucide-react";
import { useAuth } from "../hooks/useAuth";
import { apiFetch } from "../lib/api";
import { ErrorBanner } from "../components/ErrorBanner";
import type { RestListResponse, TableMetadata } from "../types/api";

export function TableEditorPage() {
  const { activeProject } = useAuth();
  const projectId = activeProject?.id;
  const queryClient = useQueryClient();

  const [selectedTable, setSelectedTable] = useState("");
  const [filter, setFilter] = useState("");
  const [insertOpen, setInsertOpen] = useState(false);
  const [rowJson, setRowJson] = useState("{}");
  const [selectedRow, setSelectedRow] = useState<Record<string, unknown> | null>(null);
  const [error, setError] = useState<unknown>(null);

  const { data: tables = [] } = useQuery({
    queryKey: ["tables", projectId],
    queryFn: () => apiFetch<TableMetadata[]>(`/api/v1/projects/${projectId}/tables`),
    enabled: Boolean(projectId),
  });

  const activeMeta = tables.find((t) => t.name === selectedTable) ?? tables[0];
  const activeTable = activeMeta?.name ?? "";

  const {
    data: rowsData,
    isFetching,
    refetch,
  } = useQuery({
    queryKey: ["rest-rows", projectId, activeTable],
    queryFn: () =>
      apiFetch<RestListResponse>(`/api/v1/projects/${projectId}/rest/${activeTable}?limit=100`),
    enabled: Boolean(projectId && activeTable),
  });

  async function handleInsertRow(e: FormEvent): Promise<void> {
    e.preventDefault();
    if (!projectId || !activeTable) return;
    setError(null);
    try {
      const payload = JSON.parse(rowJson) as Record<string, unknown>;
      await apiFetch(`/api/v1/projects/${projectId}/rest/${activeTable}`, {
        method: "POST",
        body: JSON.stringify(payload),
      });
      setInsertOpen(false);
      setRowJson("{}");
      await queryClient.invalidateQueries({ queryKey: ["rest-rows", projectId, activeTable] });
    } catch (err) {
      setError(err);
    }
  }

  if (!projectId) {
    return (
      <div className="sb-card p-6 text-sm text-sb-muted">
        Select or create a project in the top bar to open Table Editor.
      </div>
    );
  }

  const allRows = rowsData?.data ?? [];
  const columns =
    activeMeta?.columns.map((c) => c) ??
    (allRows[0]
      ? Object.keys(allRows[0]).map((name) => ({ name, data_type: "text", is_nullable: true }))
      : []);

  const filteredRows = filter.trim()
    ? allRows.filter((row) =>
        JSON.stringify(row).toLowerCase().includes(filter.trim().toLowerCase())
      )
    : allRows;

  return (
    <div className="flex h-full flex-col gap-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-lg font-semibold text-sb-text">Table Editor</h1>
          <p className="text-xs text-sb-muted">
            Inspect and insert rows across your project&apos;s Postgres tables.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <div className="relative">
            <Search className="pointer-events-none absolute left-2.5 top-2 h-3.5 w-3.5 text-sb-muted" />
            <input
              type="text"
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
              placeholder="Filter rows..."
              className="sb-input pl-8 text-xs"
            />
          </div>
          <button
            type="button"
            onClick={() => void refetch()}
            className="sb-btn-secondary py-1.5 text-xs"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${isFetching ? "animate-spin" : ""}`} />
            Refresh
          </button>
          <button
            type="button"
            disabled={!activeTable}
            onClick={() => setInsertOpen(true)}
            className="sb-btn-primary py-1.5 text-xs"
          >
            <Plus className="h-3.5 w-3.5" />
            Insert row
          </button>
        </div>
      </div>

      <ErrorBanner error={error} />

      <div className="grid flex-1 gap-4 lg:grid-cols-12">
        {/* Table Picker */}
        <div className="sb-card p-3 lg:col-span-3">
          <div className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-sb-muted">
            Tables ({tables.length})
          </div>
          <div className="space-y-1">
            {tables.map((t) => (
              <button
                key={t.name}
                type="button"
                onClick={() => {
                  setSelectedTable(t.name);
                  setSelectedRow(null);
                }}
                className={`flex w-full items-center justify-between rounded-md px-2.5 py-2 text-left text-xs transition ${
                  activeTable === t.name
                    ? "bg-sb-surface-2 font-medium text-sb-text"
                    : "text-sb-muted hover:bg-sb-surface-2/50 hover:text-sb-text"
                }`}
              >
                <span className="flex items-center gap-2 truncate">
                  <Table2 className="h-3.5 w-3.5 text-sb-brand" />
                  {t.name}
                </span>
                <span className="font-mono text-[10px] text-sb-muted">{t.columns.length}</span>
              </button>
            ))}
            {tables.length === 0 && (
              <p className="px-2 py-4 text-xs text-sb-muted">
                No tables yet. Create one in SQL Editor.
              </p>
            )}
          </div>
        </div>

        {/* Spreadsheet Grid */}
        <div className="sb-card flex flex-col overflow-hidden lg:col-span-9">
          {activeTable ? (
            <>
              <div className="flex items-center justify-between border-b border-sb-border bg-sb-surface-2/50 px-4 py-2 text-xs">
                <span className="font-mono font-medium text-sb-text">
                  {activeProject.schema_name}.{activeTable}
                </span>
                <span className="text-sb-muted">
                  {filteredRows.length} of {rowsData?.total ?? filteredRows.length} rows
                </span>
              </div>

              <div className="flex-1 overflow-auto">
                <table className="w-full border-collapse text-left font-mono text-xs">
                  <thead className="sticky top-0 border-b border-sb-border bg-sb-surface text-sb-muted">
                    <tr>
                      {columns.map((col) => (
                        <th
                          key={col.name}
                          className="whitespace-nowrap border-r border-sb-border px-3 py-2 font-medium last:border-r-0"
                        >
                          <span className="text-sb-text">{col.name}</span>
                          <span className="ml-1.5 rounded bg-sb-bg px-1 py-0.5 text-[10px] text-sb-muted">
                            {col.data_type}
                          </span>
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-sb-border">
                    {filteredRows.map((row, idx) => (
                      <tr
                        key={idx}
                        onClick={() => setSelectedRow(row)}
                        className="cursor-pointer hover:bg-sb-surface-2/60"
                      >
                        {columns.map((col) => {
                          const val = row[col.name];
                          return (
                            <td
                              key={col.name}
                              className="max-w-[260px] truncate border-r border-sb-border px-3 py-2 text-sb-text last:border-r-0"
                            >
                              {val === null || val === undefined ? (
                                <span className="text-sb-muted">NULL</span>
                              ) : typeof val === "object" ? (
                                JSON.stringify(val)
                              ) : (
                                String(val)
                              )}
                            </td>
                          );
                        })}
                      </tr>
                    ))}
                    {filteredRows.length === 0 && (
                      <tr>
                        <td
                          colSpan={Math.max(columns.length, 1)}
                          className="px-4 py-8 text-center font-sans text-xs text-sb-muted"
                        >
                          No rows in {activeTable}.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </>
          ) : (
            <div className="flex flex-1 items-center justify-center p-8 text-xs text-sb-muted">
              Select a table to inspect its rows.
            </div>
          )}
        </div>
      </div>

      {/* Insert Row Drawer */}
      {insertOpen && (
        <div className="fixed inset-0 z-50 flex justify-end bg-black/60">
          <div className="flex h-full w-full max-w-md flex-col border-l border-sb-border bg-sb-surface p-5 shadow-2xl">
            <div className="flex items-center justify-between border-b border-sb-border pb-3">
              <h2 className="text-sm font-semibold text-sb-text">
                Insert row into <span className="font-mono text-sb-brand">{activeTable}</span>
              </h2>
              <button
                type="button"
                onClick={() => setInsertOpen(false)}
                className="text-sb-muted hover:text-sb-text"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <form onSubmit={handleInsertRow} className="mt-4 flex flex-1 flex-col gap-3">
              <label className="text-xs text-sb-muted">Row JSON payload</label>
              <textarea
                rows={10}
                value={rowJson}
                onChange={(e) => setRowJson(e.target.value)}
                className="sb-input flex-1 font-mono text-xs"
                placeholder='{"title": "New item", "done": false}'
              />
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setInsertOpen(false)}
                  className="sb-btn-secondary text-xs"
                >
                  Cancel
                </button>
                <button type="submit" className="sb-btn-primary text-xs">
                  Save row
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Row Inspector Drawer */}
      {selectedRow && (
        <div className="fixed inset-0 z-50 flex justify-end bg-black/60">
          <div className="flex h-full w-full max-w-md flex-col border-l border-sb-border bg-sb-surface p-5 shadow-2xl">
            <div className="flex items-center justify-between border-b border-sb-border pb-3">
              <h2 className="text-sm font-semibold text-sb-text">Row Inspector</h2>
              <button
                type="button"
                onClick={() => setSelectedRow(null)}
                className="text-sb-muted hover:text-sb-text"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <pre className="mt-4 flex-1 overflow-auto rounded-md border border-sb-border bg-sb-bg p-3 font-mono text-xs text-sb-text">
              {JSON.stringify(selectedRow, null, 2)}
            </pre>
          </div>
        </div>
      )}
    </div>
  );
}
