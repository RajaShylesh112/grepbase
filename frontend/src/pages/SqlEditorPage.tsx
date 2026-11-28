import { useState, type FormEvent, type KeyboardEvent } from "react";
import { useQuery } from "@tanstack/react-query";
import { Play, Sparkles, Table2, Terminal } from "lucide-react";
import { useAuth } from "../hooks/useAuth";
import { apiFetch } from "../lib/api";
import { ErrorBanner } from "../components/ErrorBanner";
import type {
  AiOptimizeResponse,
  AiSchemaResponse,
  SqlExecuteResponse,
  TableMetadata,
} from "../types/api";

const SNIPPETS = [
  {
    name: "Create todos table",
    sql: "CREATE TABLE IF NOT EXISTS todos (\n  id SERIAL PRIMARY KEY,\n  title TEXT NOT NULL,\n  done BOOLEAN DEFAULT FALSE\n);",
  },
  {
    name: "Select recent todos",
    sql: "SELECT id, title, done FROM todos ORDER BY id DESC LIMIT 25;",
  },
  {
    name: "List project tables",
    sql: "SELECT table_name FROM information_schema.tables WHERE table_schema = current_schema();",
  },
];

export function SqlEditorPage() {
  const { activeProject } = useAuth();
  const projectId = activeProject?.id;

  const [sql, setSql] = useState(SNIPPETS[0].sql);
  const [aiPrompt, setAiPrompt] = useState("");
  const [result, setResult] = useState<SqlExecuteResponse | null>(null);
  const [aiAdvice, setAiAdvice] = useState<string | null>(null);
  const [resultTab, setResultTab] = useState<"table" | "json">("table");
  const [error, setError] = useState<unknown>(null);
  const [running, setRunning] = useState(false);

  const { data: tables = [] } = useQuery({
    queryKey: ["tables", projectId],
    queryFn: () => apiFetch<TableMetadata[]>(`/api/v1/projects/${projectId}/tables`),
    enabled: Boolean(projectId),
  });

  async function executeSql(): Promise<void> {
    if (!projectId) return;
    setError(null);
    setRunning(true);
    try {
      const res = await apiFetch<SqlExecuteResponse>(`/api/v1/projects/${projectId}/sql`, {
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

  function handleSubmit(e: FormEvent): void {
    e.preventDefault();
    void executeSql();
  }

  function handleKeyDown(e: KeyboardEvent<HTMLTextAreaElement>): void {
    if ((e.metaKey || e.ctrlKey) && e.key === "Enter") {
      e.preventDefault();
      void executeSql();
    }
  }

  async function handleAiGenerate(e: FormEvent): Promise<void> {
    e.preventDefault();
    if (!projectId || !aiPrompt.trim()) return;
    setError(null);
    try {
      const res = await apiFetch<AiSchemaResponse>(`/api/v1/projects/${projectId}/ai/schema`, {
        method: "POST",
        body: JSON.stringify({ prompt: aiPrompt.trim(), apply: false }),
      });
      setSql(res.sql);
      setAiPrompt("");
    } catch (err) {
      setError(err);
    }
  }

  async function handleExplain(): Promise<void> {
    if (!projectId || !sql.trim()) return;
    setError(null);
    try {
      const res = await apiFetch<AiOptimizeResponse>(`/api/v1/projects/${projectId}/ai/optimize`, {
        method: "POST",
        body: JSON.stringify({ sql }),
      });
      setAiAdvice(res.recommendations);
    } catch (err) {
      setError(err);
    }
  }

  const columns = result?.rows[0] ? Object.keys(result.rows[0]) : [];

  return (
    <div className="flex h-full flex-col gap-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-lg font-semibold text-sb-text">SQL Editor</h1>
          <p className="text-xs text-sb-muted">
            Run queries directly against your project schema. Press{" "}
            <kbd className="rounded border border-sb-border px-1 font-mono text-[10px]">
              Ctrl/Cmd+Enter
            </kbd>{" "}
            to execute.
          </p>
        </div>
      </div>

      <ErrorBanner error={error} />

      <div className="grid flex-1 gap-4 lg:grid-cols-12">
        {/* Snippets & Schema Explorer */}
        <div className="sb-card space-y-4 p-3 lg:col-span-3">
          <div>
            <div className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-sb-muted">
              Saved Snippets
            </div>
            <div className="space-y-1">
              {SNIPPETS.map((snippet) => (
                <button
                  key={snippet.name}
                  type="button"
                  onClick={() => setSql(snippet.sql)}
                  className="flex w-full items-center gap-2 rounded-md px-2 py-1.5 text-left text-xs text-sb-muted hover:bg-sb-surface-2 hover:text-sb-text"
                >
                  <Terminal className="h-3.5 w-3.5 shrink-0 text-sb-brand" />
                  <span className="truncate">{snippet.name}</span>
                </button>
              ))}
            </div>
          </div>

          <div className="border-t border-sb-border pt-3">
            <div className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-sb-muted">
              Schema Tables ({tables.length})
            </div>
            <div className="space-y-1">
              {tables.map((t) => (
                <button
                  key={t.name}
                  type="button"
                  onClick={() => setSql(`SELECT * FROM ${t.name} LIMIT 50;`)}
                  className="flex w-full items-center justify-between rounded-md px-2 py-1.5 text-left text-xs text-sb-muted hover:bg-sb-surface-2 hover:text-sb-text"
                >
                  <span className="flex items-center gap-2 truncate">
                    <Table2 className="h-3.5 w-3.5 text-sb-muted" />
                    {t.name}
                  </span>
                  <span className="font-mono text-[10px]">{t.columns.length}</span>
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Editor & Results */}
        <div className="flex flex-col gap-4 lg:col-span-9">
          {/* AI Prompt Bar */}
          <form onSubmit={handleAiGenerate} className="flex gap-2">
            <div className="relative flex-1">
              <Sparkles className="pointer-events-none absolute left-3 top-2.5 h-3.5 w-3.5 text-sb-brand" />
              <input
                type="text"
                value={aiPrompt}
                onChange={(e) => setAiPrompt(e.target.value)}
                placeholder="Ask AI to draft SQL (e.g. create orders table with user_id FK)..."
                className="sb-input w-full pl-9 text-xs"
              />
            </div>
            <button type="submit" disabled={!projectId} className="sb-btn-secondary py-1.5 text-xs">
              Generate SQL
            </button>
          </form>

          <form onSubmit={handleSubmit} className="sb-card overflow-hidden">
            <textarea
              rows={9}
              value={sql}
              onChange={(e) => setSql(e.target.value)}
              onKeyDown={handleKeyDown}
              className="w-full resize-y bg-sb-bg p-4 font-mono text-xs leading-relaxed text-sb-text focus:outline-none"
            />
            <div className="flex items-center justify-between border-t border-sb-border bg-sb-surface px-4 py-2">
              <button
                type="button"
                disabled={!projectId}
                onClick={() => void handleExplain()}
                className="sb-btn-secondary py-1.5 text-xs"
              >
                <Sparkles className="h-3.5 w-3.5 text-sb-brand" />
                Explain &amp; Optimize
              </button>
              <button
                type="submit"
                disabled={running || !projectId}
                className="sb-btn-primary py-1.5 text-xs"
              >
                <Play className="h-3.5 w-3.5" />
                {running ? "Running..." : "Run"}
              </button>
            </div>
          </form>

          {aiAdvice && (
            <div className="sb-card p-4 text-xs text-sb-text">
              <div className="mb-1 font-semibold text-sb-brand">AI Optimization Advice</div>
              <p className="whitespace-pre-wrap text-sb-muted">{aiAdvice}</p>
            </div>
          )}

          {result && (
            <div className="sb-card overflow-hidden">
              <div className="flex items-center justify-between border-b border-sb-border bg-sb-surface-2/50 px-4 py-2 text-xs">
                <span className="font-mono text-sb-brand">
                  {result.command ?? "OK"} · {result.row_count} rows
                </span>
                <div className="inline-flex rounded-md border border-sb-border bg-sb-bg p-0.5">
                  <button
                    type="button"
                    onClick={() => setResultTab("table")}
                    className={`rounded px-2.5 py-0.5 text-[11px] ${
                      resultTab === "table"
                        ? "bg-sb-surface-2 text-sb-text"
                        : "text-sb-muted hover:text-sb-text"
                    }`}
                  >
                    Table
                  </button>
                  <button
                    type="button"
                    onClick={() => setResultTab("json")}
                    className={`rounded px-2.5 py-0.5 text-[11px] ${
                      resultTab === "json"
                        ? "bg-sb-surface-2 text-sb-text"
                        : "text-sb-muted hover:text-sb-text"
                    }`}
                  >
                    JSON
                  </button>
                </div>
              </div>

              {resultTab === "table" && columns.length > 0 ? (
                <div className="max-h-72 overflow-auto">
                  <table className="w-full text-left font-mono text-xs">
                    <thead className="border-b border-sb-border bg-sb-surface text-sb-muted">
                      <tr>
                        {columns.map((c) => (
                          <th key={c} className="px-3 py-2 font-medium text-sb-text">
                            {c}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-sb-border">
                      {result.rows.map((row, idx) => (
                        <tr key={idx} className="hover:bg-sb-surface-2/40">
                          {columns.map((c) => (
                            <td key={c} className="px-3 py-2 text-sb-text">
                              {row[c] === null || row[c] === undefined
                                ? "NULL"
                                : typeof row[c] === "object"
                                  ? JSON.stringify(row[c])
                                  : String(row[c])}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <pre className="max-h-72 overflow-auto p-4 font-mono text-xs text-sb-text">
                  {JSON.stringify(result.rows, null, 2)}
                </pre>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
