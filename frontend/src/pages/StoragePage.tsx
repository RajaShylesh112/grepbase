import { useState, type FormEvent } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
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
      <h1 className="text-xl font-bold">Storage Buckets</h1>
      <ErrorBanner error={error} />

      <form onSubmit={handleCreateBucket} className="flex flex-wrap items-center gap-2">
        <input
          type="text"
          required
          placeholder="bucket-name"
          value={bucketName}
          onChange={(e) => setBucketName(e.target.value)}
          className="rounded border border-zinc-700 bg-zinc-900 px-3 py-1.5 text-sm"
        />
        <label className="flex items-center gap-1.5 text-xs text-zinc-300">
          <input
            type="checkbox"
            checked={isPublic}
            onChange={(e) => setIsPublic(e.target.checked)}
          />
          Public
        </label>
        <button
          type="submit"
          disabled={!projectId}
          className="rounded bg-emerald-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-emerald-500"
        >
          Create Bucket
        </button>
      </form>

      <div className="flex flex-wrap gap-2">
        {buckets.map((b) => (
          <button
            key={b.id}
            type="button"
            onClick={() => setSelectedBucket(b.name)}
            className={`rounded border px-3 py-1.5 text-sm ${
              activeBucket === b.name
                ? "border-emerald-500 bg-emerald-500/15 text-emerald-300"
                : "border-zinc-800 bg-zinc-900 text-zinc-300"
            }`}
          >
            {b.name} ({b.is_public ? "public" : "private"})
          </button>
        ))}
      </div>

      {activeBucket && (
        <div className="rounded-lg border border-zinc-800 bg-zinc-900/50 p-4 text-xs">
          <h2 className="mb-2 font-semibold text-zinc-300">Objects in {activeBucket}</h2>
          <pre className="text-zinc-400">{JSON.stringify(objects, null, 2)}</pre>
        </div>
      )}
    </div>
  );
}
