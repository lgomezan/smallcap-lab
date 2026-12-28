/** The number is always written next to the bar, so the bar itself is decorative. */
export function ProgressBar({ done, total }: { done: number; total: number }) {
  return (
    <div aria-hidden className="h-2 overflow-hidden rounded-full bg-raised">
      <div
        className="h-full rounded-full bg-accent"
        style={{ width: `${total ? (done / total) * 100 : 0}%` }}
      />
    </div>
  );
}
