"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const TABS = [
  { href: "/academy", label: "Módulos" },
  { href: "/academy/resources", label: "Recursos y referentes" },
];

export function AcademyTabs() {
  const pathname = usePathname();
  return (
    <nav aria-label="Secciones de Academy" className="mb-8 border-b border-line">
      <ul className="flex gap-6">
        {TABS.map(({ href, label }) => {
          const active = pathname === href;
          return (
            <li key={href}>
              <Link
                href={href}
                aria-current={active ? "page" : undefined}
                className={`-mb-px flex min-h-11 items-center border-b-2 text-sm font-medium ${
                  active ? "border-accent text-ink" : "border-transparent text-muted hover:text-ink"
                }`}
              >
                {label}
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
