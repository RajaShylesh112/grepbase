export function ErrorBanner({ error }: { error: unknown }) {
  if (!error) return null;
  const message = error instanceof Error ? error.message : String(error);
  return (
    <div
      role="alert"
      className="rounded-lg border border-red-800/70 bg-red-950/60 px-4 py-3 text-sm text-red-200"
    >
      {message}
    </div>
  );
}
