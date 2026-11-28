import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useAuth } from "../hooks/useAuth";
import { apiFetch } from "../lib/api";
import { ErrorBanner } from "../components/ErrorBanner";
import type { ApiKeyResponse } from "../types/api";

export function AuthenticationPage() {
  const { user, activeProject } = useAuth();
  const projectId = activeProject?.id;
  const queryClient = useQueryClient();
  const [rotatedKey, setRotatedKey] = useState<string | null>(null);
  const [error, setError] = useState<unknown>(null);

  const { data: keys = [] } = useQuery({
    queryKey: ["api-keys", projectId],
    queryFn: () => apiFetch<ApiKeyResponse[]>(`/api/v1/projects/${projectId}/keys`),
    enabled: Boolean(projectId),
  });

  async function handleRotate(keyId: string): Promise<void> {
    if (!projectId) return;
    setError(null);
    try {
      const res = await apiFetch<ApiKeyResponse>(
        `/api/v1/projects/${projectId}/keys/${keyId}/rotate`,
        { method: "POST" }
      );
      setRotatedKey(res.plaintext_key ?? null);
      await queryClient.invalidateQueries({ queryKey: ["api-keys", projectId] });
    } catch (err) {
      setError(err);
    }
  }

  return (
    <div className="space-y-6">
      <h1 className="text-xl font-bold">Authentication & API Keys</h1>
      <ErrorBanner error={error} />

      <div className="rounded-lg border border-zinc-800 bg-zinc-900/60 p-4 text-sm">
        <div className="text-xs uppercase text-zinc-500">Signed-in User</div>
        <div className="mt-1 font-medium">{user?.email}</div>
        <div className="text-xs text-zinc-400">ID: {user?.id}</div>
      </div>

      {rotatedKey && (
        <div className="rounded-lg border border-emerald-700 bg-emerald-950/50 p-4 text-xs">
          <div className="font-semibold text-emerald-300">New Rotated Key (copy now):</div>
          <code className="mt-1 block break-all text-emerald-200">{rotatedKey}</code>
        </div>
      )}

      <div className="space-y-2">
        <h2 className="text-sm font-semibold text-zinc-300">Project API Keys</h2>
        {keys.map((k) => (
          <div
            key={k.id}
            className="flex items-center justify-between rounded-lg border border-zinc-800 bg-zinc-900/50 px-4 py-3 text-sm"
          >
            <div>
              <div className="font-medium">
                {k.name}{" "}
                <span className="ml-2 rounded bg-zinc-800 px-2 py-0.5 text-xs text-emerald-400">
                  {k.role}
                </span>
              </div>
              <div className="text-xs text-zinc-500">Prefix: {k.key_prefix}...</div>
            </div>
            <button
              type="button"
              onClick={() => handleRotate(k.id)}
              className="rounded border border-zinc-700 px-3 py-1 text-xs hover:bg-zinc-800"
            >
              Rotate
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
