import { useState, type FormEvent } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { FolderArchive, Plus } from "lucide-react";
import { useAuth } from "../hooks/useAuth";
import { apiFetch } from "../lib/api";
import { ErrorBanner } from "../components/ErrorBanner";
import type { BucketResponse, ObjectInfo } from "../types/api";

export function StoragePage() {
  const { activeProject } = useAuth();
  const projectId = activeProject?.id;
  const queryClient = useQueryClient();
  const [bucketName, setBucketName] = useState("");
  const [isPublic, setIsPublic] = useState(false);
  const [selectedBucket, setSelectedBucket] = useState("");
  const [error, setError] = useState<unknown>(null);

  const { data: buckets = [] } = useQuery({
    queryKey: ["buckets", projectId],
    queryFn: () => apiFetch<BucketResponse[]>(`/api/v1/projects/${projectId}/storage/buckets`),
    enabled: Boolean(projectId),
  });

  const activeBucket = selectedBucket || buckets[0]?.name || "";

  const { data: objects = [] } = useQuery({
    queryKey: ["objects", projectId, activeBucket],
    queryFn: () =>
      apiFetch<ObjectInfo[]>(`/api/v1/projects/${projectId}/storage/buckets/${activeBucket}/objects`),
    enabled: Boolean(projectId && activeBucket),
  });

  async function handleCreateBucket(e: FormEvent): Promise<void> {
    e.preventDefault();
    if (!projectId) return;
    setError(null);
    try {
      await apiFetch(`/api/v1/projects/${projectId}/storage/buckets`, {
        method: "POST",
        body: JSON.stringify({ name: bucketName, is_public: isPublic }),
      });
      setBucketName("");
      await queryClient.invalidateQueries({ queryKey: ["buckets", projectId] });
    } catch (err) {
      setError(err);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-lg font-semibold text-sb-text">Storage</h1>
        <p className="text-xs text-sb-muted">
          Manage S3-compatible RustFS buckets and inspect stored objects.
        </p>
      </div>

      <ErrorBanner error={error} />

      <form onSubmit={handleCreateBucket} className="sb-card flex flex-wrap items-center gap-3 p-4">
        <input
          type="text"
          required
          placeholder="bucket-name"
          value={bucketName}
          onChange={(e) => setBucketName(e.target.value)}
          className="sb-input text-xs"
        />
        <label className="flex items-center gap-1.5 text-xs text-sb-muted">
          <input
            type="checkbox"
            checked={isPublic}
            onChange={(e) => setIsPublic(e.target.checked)}
          />
          Public bucket
        </label>
        <button type="submit" disabled={!projectId} className="sb-btn-primary py-1.5 text-xs">
          <Plus className="h-3.5 w-3.5" />
          Create Bucket
        </button>
      </form>

      <div className="grid gap-4 lg:grid-cols-12">
        <div className="sb-card p-3 lg:col-span-4">
          <div className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-sb-muted">
            Buckets ({buckets.length})
          </div>
          <div className="space-y-1">
            {buckets.map((b) => (
              <button
                key={b.id}
                type="button"
                onClick={() => setSelectedBucket(b.name)}
                className={`flex w-full items-center justify-between rounded-md px-2.5 py-2 text-xs transition ${
                  activeBucket === b.name
                    ? "bg-sb-surface-2 font-medium text-sb-text"
                    : "text-sb-muted hover:bg-sb-surface-2/50 hover:text-sb-text"
                }`}
              >
                <span className="flex items-center gap-2">
                  <FolderArchive className="h-3.5 w-3.5 text-sb-brand" />
                  {b.name}
                </span>
                <span className="rounded bg-sb-bg px-1.5 py-0.5 font-mono text-[10px]">
                  {b.is_public ? "public" : "private"}
                </span>
              </button>
            ))}
          </div>
        </div>

        <div className="sb-card overflow-hidden lg:col-span-8">
          <div className="border-b border-sb-border bg-sb-surface-2/50 px-4 py-2.5 text-xs font-semibold text-sb-text">
            {activeBucket ? `Objects in ${activeBucket}` : "Select a bucket"}
          </div>
          <table className="w-full text-left font-mono text-xs">
            <thead className="border-b border-sb-border text-sb-muted">
              <tr>
                <th className="px-4 py-2 font-medium">Key</th>
                <th className="px-4 py-2 font-medium">Size</th>
                <th className="px-4 py-2 font-medium">Modified</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-sb-border">
              {objects.map((obj) => (
                <tr key={obj.key} className="hover:bg-sb-surface-2/40">
                  <td className="px-4 py-2 text-sb-text">{obj.key}</td>
                  <td className="px-4 py-2 text-sb-muted">{obj.size} B</td>
                  <td className="px-4 py-2 text-sb-muted">{obj.last_modified ?? "—"}</td>
                </tr>
              ))}
              {objects.length === 0 && (
                <tr>
                  <td colSpan={3} className="px-4 py-6 text-center font-sans text-sb-muted">
                    No objects in this bucket.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
