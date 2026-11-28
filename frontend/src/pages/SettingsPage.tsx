import { useState } from "react";
import { useAuth } from "../hooks/useAuth";
import { apiFetch } from "../lib/api";
import { ErrorBanner } from "../components/ErrorBanner";

export function SettingsPage() {
  const { activeProject, refreshProjects } = useAuth();
  const [error, setError] = useState<unknown>(null);
  const [deleting, setDeleting] = useState(false);

  if (!activeProject) {
    return (
      <div className="sb-card p-6 text-sm text-sb-muted">
        Select or create a project to view settings.
      </div>
    );
  }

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
      <div>
        <h1 className="text-lg font-semibold text-sb-text">Project Settings</h1>
        <p className="text-xs text-sb-muted">
          Inspect project metadata or permanently delete this project&apos;s Postgres schema.
        </p>
      </div>

      <ErrorBanner error={error} />

      <div className="sb-card space-y-2 p-4 text-xs">
        <div>
          <span className="text-sb-muted">Project ID:</span>{" "}
          <code className="font-mono text-sb-text">{activeProject.id}</code>
        </div>
        <div>
          <span className="text-sb-muted">PostgreSQL Schema:</span>{" "}
          <code className="font-mono text-sb-brand">{activeProject.schema_name}</code>
        </div>
      </div>

      <div className="rounded-lg border border-red-900/60 bg-red-950/20 p-4">
        <h2 className="text-xs font-semibold text-red-300">Danger Zone</h2>
        <p className="mt-1 text-xs text-sb-muted">
          Deleting this project drops its PostgreSQL schema and all tables permanently.
        </p>
        <button
          type="button"
          disabled={deleting}
          onClick={handleDelete}
          className="mt-3 rounded-md bg-red-700 px-3 py-1.5 text-xs font-medium text-white hover:bg-red-600 disabled:opacity-50"
        >
          {deleting ? "Deleting..." : "Delete Project"}
        </button>
      </div>
    </div>
  );
}
