import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { KeyRound, RefreshCw } from "lucide-react";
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
      <div>
        <h1 className="text-lg font-semibold text-sb-text">Authentication &amp; API Keys</h1>
        <p className="text-xs text-sb-muted">
          Manage your active session and rotate project `anon` / `service_role` keys.
        </p>
      </div>

      <ErrorBanner error={error} />

      <div className="sb-card p-4 text-xs">
        <div className="text-[11px] font-semibold uppercase tracking-wider text-sb-muted">
          Signed-in User
        </div>
        <div className="mt-1.5 text-sm font-medium text-sb-text">{user?.email}</div>
        <div className="mt-0.5 font-mono text-sb-muted">ID: {user?.id}</div>
      </div>

      {rotatedKey && (
        <div className="rounded-lg border border-sb-brand/40 bg-sb-brand/10 p-4 text-xs">
          <div className="font-semibold text-sb-brand">New Rotated Key (copy now):</div>
          <code className="mt-1 block break-all font-mono text-sb-text">{rotatedKey}</code>
        </div>
      )}

      <div className="sb-card overflow-hidden">
        <div className="flex items-center gap-2 border-b border-sb-border bg-sb-surface-2/50 px-4 py-2.5 text-xs font-semibold text-sb-text">
          <KeyRound className="h-3.5 w-3.5 text-sb-brand" />
          Project API Keys
        </div>
        <div className="divide-y divide-sb-border">
          {keys.map((k) => (
            <div key={k.id} className="flex items-center justify-between px-4 py-3 text-xs">
              <div>
                <div className="flex items-center gap-2 font-medium text-sb-text">
                  <span>{k.name}</span>
                  <span className="rounded bg-sb-brand/15 px-2 py-0.5 font-mono text-[10px] text-sb-brand">
                    {k.role}
                  </span>
                </div>
                <div className="mt-0.5 font-mono text-sb-muted">Prefix: {k.key_prefix}••••</div>
              </div>
              <button
                type="button"
                onClick={() => handleRotate(k.id)}
                className="sb-btn-secondary py-1 text-xs"
              >
                <RefreshCw className="h-3 w-3" />
                Rotate
              </button>
            </div>
          ))}
          {keys.length === 0 && (
            <p className="px-4 py-6 text-center text-xs text-sb-muted">
              Select a project to view API keys.
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
