import { useState, type FormEvent } from "react";
import { Sparkles } from "lucide-react";
import { useAuth } from "../hooks/useAuth";
import { apiFetch } from "../lib/api";
import { ErrorBanner } from "../components/ErrorBanner";
import type { AiSchemaResponse } from "../types/api";

export function AiAssistantPage() {
  const { activeProject } = useAuth();
  const [prompt, setPrompt] = useState("A blog with posts and comments");
  const [apply, setApply] = useState(false);
  const [result, setResult] = useState<AiSchemaResponse | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [loading, setLoading] = useState(false);

  async function handleGenerate(e: FormEvent): Promise<void> {
    e.preventDefault();
    if (!activeProject) return;
    setError(null);
    setLoading(true);
    try {
      const res = await apiFetch<AiSchemaResponse>(`/api/v1/projects/${activeProject.id}/ai/schema`, {
        method: "POST",
        body: JSON.stringify({ prompt, apply }),
      });
      setResult(res);
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-lg font-semibold text-sb-text">AI Schema Assistant</h1>
        <p className="text-xs text-sb-muted">
          Describe your data model in natural language to generate validated Postgres DDL.
        </p>
      </div>

      <ErrorBanner error={error} />

      <form onSubmit={handleGenerate} className="sb-card space-y-3 p-4">
        <textarea
          rows={4}
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          placeholder="Describe your database schema in plain English..."
          className="sb-input w-full text-xs"
        />
        <div className="flex flex-wrap items-center justify-between gap-3">
          <label className="flex items-center gap-2 text-xs text-sb-muted">
            <input type="checkbox" checked={apply} onChange={(e) => setApply(e.target.checked)} />
            Apply validated SQL directly to project schema
          </label>
          <button
            type="submit"
            disabled={loading || !activeProject}
            className="sb-btn-primary py-1.5 text-xs"
          >
            <Sparkles className="h-3.5 w-3.5" />
            {loading ? "Generating..." : "Generate Schema"}
          </button>
        </div>
      </form>

      {result && (
        <div className="sb-card overflow-hidden">
          <div className="border-b border-sb-border bg-sb-surface-2/50 px-4 py-2 text-xs font-medium text-sb-brand">
            {result.applied ? "Applied to schema" : "Preview only (validated DDL)"}
          </div>
          <pre className="overflow-x-auto p-4 font-mono text-xs text-sb-text">{result.sql}</pre>
        </div>
      )}
    </div>
  );
}
