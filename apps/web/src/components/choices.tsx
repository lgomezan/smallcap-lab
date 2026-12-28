import Link from "next/link";

/** Exclusive options that live in the address. */
export function Choices({
  label,
  options,
}: {
  label: string;
  options: { label: string; active: boolean; href: string }[];
}) {
  return (
    <nav aria-label={label}>
      <ul className="flex flex-wrap gap-1 rounded-lg border border-line p-1">
        {options.map((option) => (
          <li key={option.label}>
            <Link
              href={option.href}
              scroll={false}
              aria-current={option.active ? "true" : undefined}
              className={`flex min-h-9 items-center rounded-md px-3 text-sm font-medium ${
                option.active ? "bg-raised text-ink" : "text-muted hover:text-ink"
              }`}
            >
              {option.label}
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  );
}
