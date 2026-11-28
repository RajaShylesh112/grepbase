import { useState } from "react";
import { useAuth } from "../hooks/useAuth";
import { apiFetch } from "../lib/api";
import { ErrorBanner } from "../components/ErrorBanner";

export function SettingsPage() {
  const { activeProject, refreshProjects } = useAuth();
  const [error, setError] = useState<unknown>(null);
  const [deleting, setDeleting] = useState(false);

  if (!activeProject) return <p className="text-sm text-zinc-400">No active project.</p>;

  async function handleDelete(): Promise<void> {
    if (!activeProject) return;
    setError(null);
    setDeleting(true);
    try {
      await apiFetch(`/api/v1/projects/${activeProject.id}`, { method: "DELETE" });
      await refreshProjects();
    } catch (err) {
      setError(err);
    } finally {
      setDeleting(false);
    }
  }

  return (
    <div className="space-y-6">
      <h1 className="text-xl font-bold">Project Settings</h1>
      <ErrorBanner error={error} />

      <div className="rounded-lg border border-zinc-800 bg-zinc-900/60 p-4 text-sm space-y-2">
        <div>
          <span className="text-zinc-400">Project ID:</span> <code>{activeProject.id}</code>
        </div>
        <div>
          <span className="text-zinc-400">PostgreSQL Schema:</span>{" "}
          <code className="text-emerald-400">{activeProject.schema_name}</code>
        </div>
      </div>

      <div className="rounded-lg border border-red-900/60 bg-red-950/20 p-4">
        <h2 className="text-sm font-semibold text-red-300">Danger Zone</h2>
        <p className="mt-1 text-xs text-zinc-400">
          Deleting this project drops its PostgreSQL schema and all tables permanently.
        </p>
        <button
          type="button"
          disabled={deleting}
          onClick={handleDelete}
          className="mt-3 rounded bg-red-700 px-3 py-1.5 text-xs font-medium text-white hover:bg-red-600 disabled:opacity-50"
        >
          {deleting ? "Deleting..." : "Delete Project"}
        </button>
      </div>
    </div>
  );
}
