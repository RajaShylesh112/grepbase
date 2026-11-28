import { useState, type FormEvent } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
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
      <h1 className="text-xl font-bold">Serverless Python Functions</h1>
      <ErrorBanner error={error} />

      <form onSubmit={handleDeploy} className="space-y-3">
        <input
          type="text"
          required
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="function-name"
          className="rounded border border-zinc-700 bg-zinc-900 px-3 py-1.5 text-sm"
        />
        <textarea
          rows={5}
          value={code}
          onChange={(e) => setCode(e.target.value)}
          className="w-full rounded-lg border border-zinc-800 bg-zinc-900 p-3 font-mono text-xs"
        />
        <button
          type="submit"
          disabled={!projectId}
          className="rounded bg-emerald-600 px-4 py-1.5 text-sm font-medium text-white hover:bg-emerald-500"
        >
          Deploy Function
        </button>
      </form>

      <div className="space-y-2">
        {functions.map((fn) => (
          <div
            key={fn.id}
            className="flex items-center justify-between rounded-lg border border-zinc-800 bg-zinc-900/50 px-4 py-2.5 text-sm"
          >
            <span className="font-mono text-emerald-400">{fn.name}</span>
            <button
              type="button"
              onClick={() => handleInvoke(fn.name)}
              className="rounded border border-zinc-700 px-3 py-1 text-xs hover:bg-zinc-800"
            >
              Invoke
            </button>
          </div>
        ))}
      </div>

      {invokeResult && (
        <pre className="rounded-lg border border-zinc-800 bg-zinc-900/60 p-4 text-xs text-zinc-300">
          {JSON.stringify(invokeResult, null, 2)}
        </pre>
      )}
    </div>
  );
}
