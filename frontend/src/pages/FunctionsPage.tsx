import { useState, type FormEvent } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Code2, Play, UploadCloud } from "lucide-react";
import { useAuth } from "../hooks/useAuth";
import { apiFetch } from "../lib/api";
import { ErrorBanner } from "../components/ErrorBanner";
import type { FunctionInvokeResponse, FunctionResponse } from "../types/api";

export function FunctionsPage() {
  const { activeProject } = useAuth();
  const projectId = activeProject?.id;
  const queryClient = useQueryClient();
  const [name, setName] = useState("hello");
  const [code, setCode] = useState(
    'def handler(event, env):\n    return {"greeting": f"Hello {event.get(\'name\', \'world\')}"}'
  );
  const [invokeResult, setInvokeResult] = useState<FunctionInvokeResponse | null>(null);
  const [error, setError] = useState<unknown>(null);

  const { data: functions = [] } = useQuery({
    queryKey: ["functions", projectId],
    queryFn: () => apiFetch<FunctionResponse[]>(`/api/v1/projects/${projectId}/functions`),
    enabled: Boolean(projectId),
  });

  async function handleDeploy(e: FormEvent): Promise<void> {
    e.preventDefault();
    if (!projectId) return;
    setError(null);
    try {
      await apiFetch(`/api/v1/projects/${projectId}/functions`, {
        method: "POST",
        body: JSON.stringify({ name, code }),
      });
      await queryClient.invalidateQueries({ queryKey: ["functions", projectId] });
    } catch (err) {
      setError(err);
    }
  }

  async function handleInvoke(fnName: string): Promise<void> {
    if (!projectId) return;
    setError(null);
    try {
      const res = await apiFetch<FunctionInvokeResponse>(
        `/api/v1/projects/${projectId}/functions/${fnName}/invoke`,
        { method: "POST", body: JSON.stringify({ name: "GrepBase" }) }
      );
      setInvokeResult(res);
    } catch (err) {
      setError(err);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-lg font-semibold text-sb-text">Edge Functions</h1>
        <p className="text-xs text-sb-muted">
          Deploy and invoke sandboxed Python serverless handlers.
        </p>
      </div>

      <ErrorBanner error={error} />

      <div className="grid gap-6 lg:grid-cols-12">
        <form onSubmit={handleDeploy} className="sb-card space-y-3 p-4 lg:col-span-7">
          <input
            type="text"
            required
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="function-name"
            className="sb-input w-full font-mono text-xs"
          />
          <textarea
            rows={7}
            value={code}
            onChange={(e) => setCode(e.target.value)}
            className="sb-input w-full font-mono text-xs"
          />
          <button type="submit" disabled={!projectId} className="sb-btn-primary py-1.5 text-xs">
            <UploadCloud className="h-3.5 w-3.5" />
            Deploy Function
          </button>
        </form>

        <div className="space-y-4 lg:col-span-5">
          <div className="sb-card overflow-hidden">
            <div className="flex items-center gap-2 border-b border-sb-border bg-sb-surface-2/50 px-4 py-2.5 text-xs font-semibold text-sb-text">
              <Code2 className="h-3.5 w-3.5 text-sb-brand" />
              Deployed Functions ({functions.length})
            </div>
            <div className="divide-y divide-sb-border">
              {functions.map((fn) => (
                <div key={fn.id} className="flex items-center justify-between px-4 py-2.5 text-xs">
                  <span className="font-mono text-sb-brand">{fn.name}</span>
                  <button
                    type="button"
                    onClick={() => handleInvoke(fn.name)}
                    className="sb-btn-secondary py-1 text-xs"
                  >
                    <Play className="h-3 w-3" />
                    Invoke
                  </button>
                </div>
              ))}
              {functions.length === 0 && (
                <p className="px-4 py-6 text-center text-xs text-sb-muted">
                  No functions deployed yet.
                </p>
              )}
            </div>
          </div>

          {invokeResult && (
            <div className="sb-card p-4">
              <div className="mb-1.5 text-xs font-semibold text-sb-brand">
                Invocation Result ({invokeResult.duration_ms} ms)
              </div>
              <pre className="overflow-x-auto font-mono text-xs text-sb-text">
                {JSON.stringify(invokeResult.result, null, 2)}
              </pre>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
