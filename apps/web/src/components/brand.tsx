export function Brand() {
  return (
    <span className="inline-flex items-center gap-2.5 font-semibold tracking-tight">
      <svg aria-hidden viewBox="0 0 24 24" className="size-6">
        <path d="M7 3v18M17 3v18" stroke="var(--line-strong)" strokeWidth="1.5" />
        <rect x="4" y="10" width="6" height="8" rx="1" fill="var(--ink)" />
        <rect x="14" y="6" width="6" height="8" rx="1" fill="var(--accent)" />
      </svg>
      SmallCap Lab
    </span>
  );
}
