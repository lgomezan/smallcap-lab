export default function Loading() {
  return (
    <div role="status">
      <span className="sr-only">Cargando…</span>
      <div aria-hidden className="animate-pulse space-y-4">
        <div className="h-10 w-64 rounded-lg bg-raised" />
        <div className="h-40 rounded-xl bg-surface" />
        <div className="h-40 rounded-xl bg-surface" />
      </div>
    </div>
  );
}
