import { useState, type FormEvent } from "react";
import { useAuth } from "../hooks/useAuth";
import { apiFetch } from "../lib/api";
import { ErrorBanner } from "../components/ErrorBanner";
import type { SqlExecuteResponse } from "../types/api";

export function SqlEditorPage() {
  const { activeProject } = useAuth();
  const [sql, setSql] = useState(
    "CREATE TABLE IF NOT EXISTS todos (\n  id SERIAL PRIMARY KEY,\n  title TEXT NOT NULL,\n  done BOOLEAN DEFAULT FALSE\n);"
  );
  const [result, setResult] = useState<SqlExecuteResponse | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [running, setRunning] = useState(false);

  async function handleRun(e: FormEvent): Promise<void> {
    e.preventDefault();
    if (!activeProject) return;
    setError(null);
    setRunning(true);
    try {
      const res = await apiFetch<SqlExecuteResponse>(`/api/v1/projects/${activeProject.id}/sql`, {
        method: "POST",
        body: JSON.stringify({ sql }),
      });
      setResult(res);
    } catch (err) {
      setError(err);
    } finally {
      setRunning(false);
    }
  }

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-bold">SQL Editor</h1>
      <ErrorBanner error={error} />

      <form onSubmit={handleRun} className="space-y-3">
        <textarea
          rows={8}
          value={sql}
          onChange={(e) => setSql(e.target.value)}
          className="w-full rounded-lg border border-zinc-800 bg-zinc-900 p-3 font-mono text-sm text-zinc-100"
        />
        <button
          type="submit"
          disabled={running || !activeProject}
          className="rounded-md bg-emerald-600 px-4 py-2 text-sm font-medium text-white hover:bg-emerald-500 disabled:opacity-50"
        >
          {running ? "Running..." : "Run SQL"}
        </button>
      </form>

      {result && (
        <div className="rounded-lg border border-zinc-800 bg-zinc-900/60 p-4">
          <div className="mb-2 text-xs text-emerald-400">
            Command: {result.command} | Rows: {result.row_count}
          </div>
          <pre className="overflow-x-auto text-xs text-zinc-300">
            {JSON.stringify(result.rows, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
}
