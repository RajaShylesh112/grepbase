import { useState, type FormEvent } from "react";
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
      <h1 className="text-xl font-bold">AI Schema Assistant</h1>
      <ErrorBanner error={error} />

      <form onSubmit={handleGenerate} className="space-y-3">
        <textarea
          rows={4}
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          placeholder="Describe your database schema in plain English..."
          className="w-full rounded-lg border border-zinc-800 bg-zinc-900 p-3 text-sm"
        />
        <div className="flex items-center gap-4">
          <label className="flex items-center gap-2 text-xs text-zinc-300">
            <input type="checkbox" checked={apply} onChange={(e) => setApply(e.target.checked)} />
            Apply validated SQL directly to project schema
          </label>
          <button
            type="submit"
            disabled={loading || !activeProject}
            className="rounded bg-emerald-600 px-4 py-1.5 text-sm font-medium text-white hover:bg-emerald-500 disabled:opacity-50"
          >
            {loading ? "Generating..." : "Generate Schema"}
          </button>
        </div>
      </form>

      {result && (
        <div className="rounded-lg border border-zinc-800 bg-zinc-900/60 p-4">
          <div className="mb-2 text-xs text-emerald-400">
            {result.applied ? "Applied to schema" : "Preview only (validated DDL)"}
          </div>
          <pre className="overflow-x-auto font-mono text-xs text-zinc-200">{result.sql}</pre>
        </div>
      )}
    </div>
  );
}
