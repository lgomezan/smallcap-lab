import { ChevronRight } from "lucide-react";
import Link from "next/link";

export function Breadcrumbs({ items }: { items: { href: string; label: string }[] }) {
  return (
    <nav aria-label="Ruta" className="mb-6 text-sm">
      <ol className="flex flex-wrap items-center gap-x-1.5">
        {items.map(({ href, label }, index) => (
          <li key={href} className="flex items-center gap-1.5">
            {index > 0 && <ChevronRight aria-hidden className="size-4 text-muted" />}
            <Link
              href={href}
              className="inline-flex min-h-8 items-center text-muted underline-offset-4 hover:text-ink hover:underline"
            >
              {label}
            </Link>
          </li>
        ))}
      </ol>
    </nav>
  );
}
